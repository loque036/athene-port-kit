# local (216): the flashlight strength slider (and other SystemUI sliders) buzzed at every step.
# SystemUI plays a "drag texture" while a slider moves: short waveforms at 4 to 20 % amplitude,
# meant to be barely felt. athene's vibrator has no amplitude control (capabilities = []), so
# every one of them runs at full strength. SystemUI now skips the drag texture on vibrators
# without amplitude control; the single tick at each end of the slider stays.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "216"
SUI = "frameworks/base/packages/SystemUI/src/com/android/systemui"
edit(TAG, SUI + "/statusbar/VibratorHelper.java",
     """    public boolean hasVibrator() {
        return mVibrator != null && mVibrator.hasVibrator();
    }
""",
     """    public boolean hasVibrator() {
        return mVibrator != null && mVibrator.hasVibrator();
    }

    /** local (216): whether the vibrator can play reduced amplitudes */
    public boolean hasAmplitudeControl() {
        return mVibrator != null && mVibrator.hasAmplitudeControl();
    }
""", mark="local (216)")
edit(TAG, SUI + "/haptics/slider/SliderHapticFeedbackProvider.kt",
     """        // Check if it is time to vibrate
        val currentTime = clock.elapsedRealtime()
""",
     """        // local (216): the texture is meant to be faint; without amplitude control every step
        // would be a full-strength buzz
        if (!vibratorHelper.hasAmplitudeControl()) return

        // Check if it is time to vibrate
        val currentTime = clock.elapsedRealtime()
""", mark="local (216)")
