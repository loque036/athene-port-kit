#!/system/bin/sh
# waits until the user has unlocked the phone, then traces display/GPU/fence events during gestures
T=/sys/kernel/debug/tracing
n=0
while [ $n -lt 600 ]; do
  w=$(dumpsys power | grep -c "mWakefulness=Awake")
  k=$(dumpsys window | grep -c "mDreamingLockscreen=false")
  ks=$(dumpsys window | grep -E "isKeyguardShowing=|mShowingLockscreen=" | grep -c true)
  if [ "$w" -ge 1 ] && [ "$ks" -eq 0 ]; then break; fi
  sleep 1; n=$((n+1))
done
sleep 2
echo 0 > $T/tracing_on; echo > $T/trace; echo 8192 > $T/buffer_size_kb
for e in mdss/mdp_commit mdss/mdp_cmd_kickoff mdss/mdp_cmd_pingpong_done kgsl/adreno_cmdbatch_retired kgsl/adreno_cmdbatch_submitted sync/sync_wait sync/sync_timeline; do echo 1 > $T/events/$e/enable; done
sh /data/local/tmp/g2.sh >/dev/null 2>&1 &
sleep 3
echo 1 > $T/tracing_on; sleep 6; echo 0 > $T/tracing_on
cat $T/trace > /data/local/tmp/trace2.txt
for e in mdss kgsl sync; do echo 0 > $T/events/$e/enable; done
echo DONE > /data/local/tmp/trace2.done
