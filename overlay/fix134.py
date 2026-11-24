# local (134): real-time budget for the cpu cgroups.
# The 3.10 kernel has CONFIG_RT_GROUP_SCHED=y: a task may only use SCHED_FIFO/RR if its cpu
# cgroup has cpu.rt_runtime_us > 0. Modern init only creates the groups (task_profiles), all with
# 0, so every sched_setscheduler(SCHED_FIFO) outside the root group fails with EPERM. The
# Bluetooth stack treats that as fatal:
#   main_thread_start_up: unable to enable real time scheduling -> abort
# (audio and other RT threads silently lost their priority too).
# Split the root budget (950000 of 1000000 us) over the groups; the sum must stay <= the root.
# Verified on device 2026-11-24 (BT turns on and scans).
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

BUDGET = [("foreground", 200000), ("top-app", 200000), ("system", 200000), ("rt", 100000),
          ("background", 50000), ("system-background", 50000), ("foreground_window", 50000),
          ("camera-daemon", 50000), ("nnapi-hal", 50000)]
assert sum(v for _, v in BUDGET) <= 950000
lines = "".join("    write /dev/cpuctl/%s/cpu.rt_runtime_us %d\n" % (g, v) for g, v in BUDGET)

edit("134", "device/motorola/athene/rootdir/etc/init.qcom.rc",
     "on boot\n",
     "on boot\n"
     "    # local (134): RT_GROUP_SCHED kernel: give the cpu cgroups an RT budget (BT needs FIFO)\n"
     + lines,
     mark="local (134)")
