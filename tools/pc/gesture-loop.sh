#!/system/bin/sh
# runs on the phone: recents swipe-and-hold, then back edge swipe, repeated
sleep 20
am start -a android.settings.SETTINGS >/dev/null; sleep 3
i=0
while [ $i -lt 6 ]; do
  # swipe up from nav bar and hold -> recents
  input motionevent DOWN 540 1910
  y=1880; while [ $y -gt 1250 ]; do input motionevent MOVE 540 $y; y=$((y-60)); done
  sleep 0.6
  input motionevent UP 540 1250
  sleep 2
  # tap the settings card to go back into it
  input tap 540 900
  sleep 2
  # back gesture from left edge
  input motionevent DOWN 2 1000
  x=40; while [ $x -lt 600 ]; do input motionevent MOVE $x 1000; x=$((x+60)); done
  input motionevent UP 600 1000
  sleep 2
  am start -a android.settings.SETTINGS >/dev/null; sleep 2
  i=$((i+1))
done
