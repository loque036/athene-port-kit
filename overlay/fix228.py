# local (228): Moto Camera panorama ended with Android's VideoStop.ogg. The app plays its own
# VideoRecord.ogg for both the start and the end of a video, but panorama goes through
# android.media.MediaActionSound (START_VIDEO_RECORDING at the start, STOP_VIDEO_RECORDING at
# the end), which uses VideoStop.ogg for the end since Android 8 (Android 7 played
# VideoRecord.ogg for both). MediaActionSound now loads VideoRecord.ogg for STOP_VIDEO_RECORDING
# in com.motorola.cameraone only, so the panorama ends with the same Motorola tone it starts
# with; every other app keeps VideoStop.ogg.
# Run from /src. Idempotent.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "228"
P = "frameworks/base/media/java/android/media/MediaActionSound.java"

edit(TAG, P,
     "    private int loadSound(SoundState sound) {\n"
     "        final String soundFileName = SOUND_FILES[sound.name];\n",
     "    private int loadSound(SoundState sound) {\n"
     "        String soundFileName = SOUND_FILES[sound.name];\n"
     "        // local (228): Moto Camera uses its start tone for the end too, as on Android 7\n"
     "        if (sound.name == STOP_VIDEO_RECORDING && \"com.motorola.cameraone\".equals(\n"
     "                android.app.ActivityThread.currentPackageName())) {\n"
     "            soundFileName = SOUND_FILES[START_VIDEO_RECORDING];\n"
     "        }\n")
