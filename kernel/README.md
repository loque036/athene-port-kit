# Kernel

Source: **[loque036/android_kernel_motorola_athene](https://github.com/loque036/android_kernel_motorola_athene)**,
branch `lineage-24.0`, every commit with its original author. Tag `los-24.0-release` is the
LineageOS 24 release kernel, tag `twrp-build5` the TWRP build 5 kernel; their exact configs are in
`athene/` there. Building it: [docs/BUILDING.md](../docs/BUILDING.md#kernel).

Base: `Moto-G4-Plus-CAF/android_kernel_motorola_athene` (branch `main`, Linux 3.10.108; the
repository above is a fork of it).

On top of it the build uses about 1,680 backported commits (ffs AIO, binder security context,
eBPF/cgroup/kernfs/cpuset/memcg series), mostly from acroreiser's `lineage-21.0` kernel branch.
They are listed in `BACKPORTS.txt` (hash, author, subject).

`local-patches/` are our own commits, in order, on top of those backports (the `local:` commits
in the kernel repository).
Kernel config fragments live in `overlay/athene_bpf.config` (and `athene_debug.config`, debug only).
