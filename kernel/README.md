# Kernel

Base: `Moto-G4-Plus-CAF/android_kernel_motorola_athene` (branch `main`, Linux 3.10.108).

On top of it the build uses about 1,680 backported commits (ffs AIO, binder security context,
eBPF/cgroup/kernfs/cpuset/memcg series), mostly from acroreiser's `lineage-21.0` kernel branch.
They are listed in `BACKPORTS.txt` (hash, author, subject) and are not ours to redistribute here as
patches; a kernel fork repository will carry them.

`local-patches/` are our own commits, in order, on top of those backports.
Kernel config fragments live in `overlay/athene_bpf.config` (and `athene_debug.config`, debug only).
