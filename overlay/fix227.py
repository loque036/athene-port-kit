# local (227): Moto Camera white balance presets still did nothing after (222). Android's
# Camera2Client makes FACE_PRIORITY the default scene when the HAL lists it, so Camera1
# scene-mode "auto" is stored as sceneMode FACE_PRIORITY and counts as an active scene. The
# (222) condition "sceneModeActive || (face detection && white balance auto && focus not
# manual)" was therefore always true: on run 61 the request carried awbMode INCANDESCENT with
# control.mode USE_SCENE_MODE + FACE_PRIORITY, and this HAL applies that scene's overrides
# (AWB auto). A scene now counts as chosen only when it is not the default one; the default
# face-priority scene (like face detection) is used only while white balance is auto and
# focus is not manual. Scenes the user picks (night, sports...) keep USE_SCENE_MODE.
# Run from /src, after fix222.py. Idempotent.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "227"
P = "frameworks/av/services/camera/libcameraservice/api1/client2/Parameters.cpp"

edit(TAG, P,
     "    if (sceneModeActive || (enableFaceDetect &&\n"
     "            wbMode == ANDROID_CONTROL_AWB_MODE_AUTO &&\n"
     "            focusMode != Parameters::FOCUS_MODE_MANUAL)) {\n",
     "    // local (227): scene-mode \"auto\" is stored as the default scene (FACE_PRIORITY on this\n"
     "    // HAL), so only a scene other than the default one counts as chosen by the app\n"
     "    bool sceneModeChosen = sceneModeActive && sceneMode != mDefaultSceneMode;\n"
     "    if (sceneModeChosen || ((enableFaceDetect || sceneModeActive) &&\n"
     "            wbMode == ANDROID_CONTROL_AWB_MODE_AUTO &&\n"
     "            focusMode != Parameters::FOCUS_MODE_MANUAL)) {\n")
