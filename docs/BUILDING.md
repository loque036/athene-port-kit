# Building LineageOS 24 for athene

How the release build is made, from an empty machine to a signed, flashable zip. Everything runs
in Docker on a Linux x86-64 host. Installing the result: see [INSTALL.md](INSTALL.md).

## Host

- Linux x86-64 with Docker.
- **RAM:** the Android 17 Soong analysis (`soong_build`) peaks at about 14.5 GB. Our host has
  23 GB RAM and 44 GB swap, which works with `-j4` (about 3 hours for a full build, less with a
  warm ccache). Less than ~16 GB RAM needs a lot more swap and patience.
- **Disk:** about 350 GB for the tree and `out/`, plus 50 GB for ccache.

## 1. Build image

```
docker build -t rom-build:athene -f tools/server/Dockerfile.athene tools/server
```

Ubuntu 22.04 with the AOSP build dependencies, `repo`, Python 2 (old scripts) and the user
`builder` (uid 1000, so files in the tree stay owned by the host user).

## 2. Source

```
mkdir -p ~/athene/src && cd ~/athene/src
repo init -u https://github.com/LineageOS/android.git -b lineage-24.0 --git-lfs \
     --no-clone-bundle --depth=1 --groups=all,-darwin
mkdir -p .repo/local_manifests
cp <kit>/tools/server/athene-24.0-local-manifest.xml .repo/local_manifests/athene.xml
repo sync -c -j6 --force-sync --no-clone-bundle --no-tags --optimized-fetch
```

The local manifest adds the athene device, vendor (proprietary blobs) and kernel repositories of
[Moto-G4-Plus-CAF](https://github.com/Moto-G4-Plus-CAF) and the msm8952 HALs and legacy sepolicy
that LineageOS dropped after 18.1. The release was built from the LineageOS 24.0 tree synced on
2026-11-14 (shallow); a later sync may need the patches in `patches/24.0` refreshed.

## 3. Jobs directory

The build scripts expect the kit at `/jobs` inside the container, laid out like this:

```
mkdir -p ~/athene/jobs/tools
cp <kit>/scripts/* ~/athene/jobs/
cp -r <kit>/overlay <kit>/patches ~/athene/jobs/
cp <kit>/tools/server/make-release-keys.sh ~/athene/jobs/tools/
```

`athene-local.sh` applies every numbered fix (see [FIXES.md](FIXES.md)) to the tree. It is
idempotent and gated by version, so it can run before every build.

### Kernel

LineageOS 24 builds kernels with clang only, and the 3.10 kernel needs GCC 4.9, so the kernel is
built separately and used as a prebuilt (fix 113): `overlay/kernel-prebuilt/Image.gz` and
`overlay/kernel-prebuilt/dt.img`. Its source, with every commit, is
[loque036/android_kernel_motorola_athene](https://github.com/loque036/android_kernel_motorola_athene),
branch `lineage-24.0` (tag `los-24.0-release`): Moto-G4-Plus-CAF's athene kernel, the backports
listed in `kernel/BACKPORTS.txt` and the commits in `kernel/local-patches/`. To build it:

```
git clone -b los-24.0-release https://github.com/loque036/android_kernel_motorola_athene.git
cd android_kernel_motorola_athene
export ARCH=arm64 CROSS_COMPILE=<aarch64-linux-android-4.9>/bin/aarch64-linux-android-
mkdir -p ../kout && cp athene/los24-release.config ../kout/.config
make O=../kout oldconfig && make O=../kout -j8
```

`athene/los24-release.config` is the exact `.config` of the shipped kernel (also readable from
the kernel itself, which has `CONFIG_IKCONFIG`). It came from `athene_defconfig` plus the fragment
`athene_local.config` (eBPF, cgroup, kernfs, cpuset, memcg and the other options the Android 17
userspace needs). The GCC 4.9 toolchain is AOSP's `prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9`
(removed from current trees; take it from an Android 10/11 tree). Copy `arch/arm64/boot/Image.gz`
to `overlay/kernel-prebuilt/`; `dt.img` is made with `dtbToolCM` from the board's `.dtb` files
(or take both from the release's `boot.img` with any boot image unpacker). The shipped `Image.gz` names
a neutral build user in its version string (`athene@…`); a kernel you build names yours.

## 4. Release keys

A build signed with the public AOSP test keys lets anyone sign "system" apps for it. The release
is signed with private keys, made once:

```
docker run --rm -v ~/athene/src:/src -v ~/athene/keys:/keys -v ~/athene/jobs:/jobs:ro -w /src \
  rom-build:athene bash /jobs/tools/make-release-keys.sh /keys
```

The release script adds a key for every APEX on its first run. The keys have no password. Keep
them private, out of git, and backed up: a build signed with other keys cannot be installed over
this one without wiping data.

## 5. Build

Test build (`userdebug`, test keys, what runs 1–64 were):

```
docker run --rm -v ~/athene/src:/src -v ~/athene/ccache:/ccache -v ~/athene/out-zips:/out-zips \
  -v ~/athene/jobs:/jobs:ro rom-build:athene bash /jobs/athene-24.0-rebuild.sh
```

Release build (`user` variant: not debuggable, adb off by default, no debug packages or
baked-in adb key; every APK and APEX re-signed with the release keys):

```
docker run --rm -v ~/athene/src:/src -v ~/athene/ccache:/ccache -v ~/athene/out-zips:/out-zips \
  -v ~/athene/jobs:/jobs:ro -v ~/athene/keys:/keys rom-build:athene bash /jobs/athene-24.0-release.sh
```

`athene-24.0-release.sh` runs `athene-local.sh`, builds `target-files-package` and `otatools`
for `lineage_athene-<release>-user`, creates any missing APEX keys, and calls
`athene-24.0-sign.sh`, which runs `sign_target_files_apks` (APEX container and payload keys, and
module APKs that carry their own test certificate) and `ota_from_target_files` with the same
options as `m bacon`.

## 6. Output

`out-zips/athene/<date>-24.0-release/`:

| File | |
|---|---|
| `lineage-24.0-<date>-UNOFFICIAL-athene.zip` | flashable zip (system, oem/product, boot) |
| `athene-gapps-fix-<date>.zip` | GApps add-on (fixes 234 and 239), built by `overlay/fix234/make-gapps-fix.sh` |
| `boot.img`, `system.img`, `product.img` | the same images, for fastboot |
| `SHA256SUMS` | |

The sign script prints `ro.build.type`, `ro.build.tags` and the OTA certificate as a last check:
they must read `user`, `release-keys` and `releasekey.x509.pem`.

## TWRP

The recovery is built from its own device tree, see the TWRP repository's README.
