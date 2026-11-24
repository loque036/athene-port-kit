# local (99): A16 libprocessgroup aborts CgroupSetup on the first failing controller. athene's 3.10 kernel has no
# CONFIG_BLK_CGROUP, blkio is set up first -> nothing (not even the backported cgroup2) gets mounted ->
# createProcessGroup fails -> "reboot,bootloader,bootstrap-apexd-failed" (ramoops after fix 98, 2026-11-18).
# Restores A15 behaviour: blkio optional, failures are warnings, cpuset mount retried without cpuset_v2_mode
# (needs 4.14+), and no cgroup v2 system/app isolation (A15 layout /sys/fs/cgroup/uid_X/pid_Y). Run from /src.

def patch(path, old, new, tag):
    s = open(path).read()
    if tag in s:
        print("(%s): already" % tag); return
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (%s) %s, matches=%d" % (tag, path, s.count(old))); return
    open(path, "w").write(s.replace(old, new, 1))
    print("(%s): ok" % tag)

j = "system/core/libprocessgroup/profiles/cgroups.json"
patch(j,
      '      "Controller": "blkio",\n      "Path": "/dev/blkio",\n      "Mode": "0775",\n      "UID": "system",\n      "GID": "system"\n',
      '      "Controller": "blkio",\n      "Path": "/dev/blkio",\n      "Mode": "0775",\n      "UID": "system",\n      "GID": "system",\n      "Optional": true\n',
      '"Optional": true\n    },\n    {\n      "Controller": "cpu"')

c = "system/core/libprocessgroup/setup/cgroup_map_write.cpp"
patch(c,
      "        if (!SetupCgroup(descriptor)) {\n            LOG(ERROR) << \"Failed to setup \" << name << \" cgroup\";\n            return false;\n        }\n",
      "        if (!SetupCgroup(descriptor)) {\n"
      "            // local (99b): issue a warning and proceed with the next cgroup (A15 behaviour)\n"
      "            LOG(WARNING) << \"Failed to setup \" << name << \" cgroup\";\n"
      "        }\n",
      "local (99b)")
patch(c,
      "    if (mount(\"none\", controller->path(), \"cgroup\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "              options.c_str())) {\n",
      "    int res = mount(\"none\", controller->path(), \"cgroup\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "                    options.c_str());\n"
      "    if (res && errno == EINVAL && !strcmp(controller->name(), \"cpuset\")) {\n"
      "        // local (99c): cpuset_v2_mode needs Linux 4.14+\n"
      "        res = mount(\"none\", controller->path(), \"cgroup\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "                    \"cpuset,noprefix\");\n"
      "    }\n"
      "    if (res) {\n",
      "local (99c)")

# e) 99c was not enough (cpuset still unmounted on device): last resort = the A15 way, legacy "cpuset" fs type
#    (attributes are unprefixed there, like noprefix).
patch(c,
      "        res = mount(\"none\", controller->path(), \"cgroup\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "                    \"cpuset,noprefix\");\n"
      "    }\n",
      "        res = mount(\"none\", controller->path(), \"cgroup\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "                    \"cpuset,noprefix\");\n"
      "    }\n"
      "    if (res && !strcmp(controller->name(), \"cpuset\")) {\n"
      "        PLOG(WARNING) << \"cgroup cpuset mount failed, trying legacy cpuset fs\";  // local (99e)\n"
      "        res = mount(\"none\", controller->path(), \"cpuset\", MS_NODEV | MS_NOEXEC | MS_NOSUID,\n"
      "                    nullptr);\n"
      "    }\n",
      "local (99e)")

d = "device/motorola/athene/device.mk"
s = open(d).read()
if "local (99d)" in s:
    print("(99d): already")
else:
    s += ("\n# local (99d): no cgroup v2 system/app isolation on the 3.10 cgroup2 backport (A15 process group layout)\n"
          "PRODUCT_CGROUP_V2_SYS_APP_ISOLATION_ENABLED := false\n")
    open(d, "w").write(s)
    print("(99d): ok")
