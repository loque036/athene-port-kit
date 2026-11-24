# local (96): LOS 23 dropped BOARD_KERNEL_SEPARATED_DT (QCDT dt.img in the boot image header).
# Without it boot.img has no device tree and the athene bootloader falls back to fastboot
# ("Fall-through from bp-tools boot mode"). Restores the 22.2 behaviour for boot.img only:
# recovery.img + dt.img (16142336 + ~878592) would exceed the 16879616 B recovery partition.
# Run from /src.
import sys

def patch(path, old, new, tag, count=1):
    s = open(path).read()
    if tag in s:
        print("(%s): already" % tag); return
    if s.count(old) < 1 or (count == 1 and s.count(old) != 1):
        print("!!! PATCH FAILED: (%s) %s, matches=%d" % (tag, path, s.count(old))); return
    open(path, "w").write(s.replace(old, new, 1))
    print("(%s): ok" % tag)

# a) mkbootimg.py: --dt, dt size in the v0 header_version slot, dt appended after second.
m = "system/tools/mkbootimg/mkbootimg.py"
patch(m,
      "    args.output.write(pack('I', args.pagesize))\n    # version of boot image header\n    args.output.write(pack('I', args.header_version))\n",
      "    args.output.write(pack('I', args.pagesize))\n"
      "    # version of boot image header or dt size in bytes  # local (96a)\n"
      "    args.output.write(pack('I', max(args.header_version, filesize(args.dt))))\n",
      "local (96a)")
patch(m,
      "    update_sha(sha, args.second)\n\n    if args.header_version > 0:\n",
      "    update_sha(sha, args.second)\n    update_sha(sha, args.dt)  # local (96b)\n\n    if args.header_version > 0:\n",
      "local (96b)")
patch(m,
      "    parser.add_argument('-o', '--output', type=FileType('wb'),\n",
      "    parser.add_argument('--dt', help='path to the device tree image', type=FileType('rb'))  # local (96c)\n"
      "    parser.add_argument('-o', '--output', type=FileType('wb'),\n",
      "local (96c)")
patch(m,
      "    write_padded_file(args.output, args.second, pagesize)\n\n    if args.header_version > 0 and args.header_version < 3:\n",
      "    write_padded_file(args.output, args.second, pagesize)\n"
      "    write_padded_file(args.output, args.dt, pagesize)  # local (96d)\n\n"
      "    if args.header_version > 0 and args.header_version < 3:\n",
      "local (96d)")

# b) build/make/core/Makefile: boot.img gets --dt (also makes dt.img a dependency via INTERNAL_BOOTIMAGE_FILES).
mk = "build/make/core/Makefile"
patch(mk,
      "\nINTERNAL_BOOTIMAGE_FILES := $(filter-out --%,$(INTERNAL_BOOTIMAGE_ARGS))\n",
      "\n# local (96e): separated QCDT dt.img (boot only; recovery would not fit with it)\n"
      "ifeq ($(strip $(BOARD_KERNEL_SEPARATED_DT)),true)\n"
      "  INSTALLED_DTIMAGE_TARGET := $(PRODUCT_OUT)/dt.img\n"
      "  INTERNAL_BOOTIMAGE_ARGS += --dt $(INSTALLED_DTIMAGE_TARGET)\n"
      "endif\n"
      "\nINTERNAL_BOOTIMAGE_FILES := $(filter-out --%,$(INTERNAL_BOOTIMAGE_ARGS))\n",
      "local (96e)")
# c) target-files: BOOT/dt so releasetools rebuilds the OTA boot.img the same way.
patch(mk,
      "\techo \"$(BOARD_KERNEL_PAGESIZE)\" > $(zip_root)/BOOT/pagesize\nendif\n",
      "\techo \"$(BOARD_KERNEL_PAGESIZE)\" > $(zip_root)/BOOT/pagesize\nendif\n"
      "ifeq ($(strip $(BOARD_KERNEL_SEPARATED_DT)),true)  # local (96f)\n"
      "\tcp $(INSTALLED_DTIMAGE_TARGET) $(zip_root)/BOOT/dt\n"
      "endif\n",
      "local (96f)")

# d) releasetools common.py: pass --dt when <sourcedir>/dt exists (boot/recovery builder only).
c = "build/make/tools/releasetools/common.py"
patch(c,
      "    cmd.append(\"--pagesize\")\n    cmd.append(open(fn).read().rstrip(\"\\n\"))\n\n  if partition_name == \"recovery\":\n",
      "    cmd.append(\"--pagesize\")\n    cmd.append(open(fn).read().rstrip(\"\\n\"))\n\n"
      "  fn = os.path.join(sourcedir, \"dt\")  # local (96g)\n"
      "  if os.access(fn, os.F_OK):\n"
      "    cmd.append(\"--dt\")\n"
      "    cmd.append(fn)\n\n"
      "  if partition_name == \"recovery\":\n",
      "local (96g)")
