# local (222): Moto Camera manual mode changed nothing (focus and white balance; exposure
# compensation did work).
#  - Focus: the app uses Qualcomm's Camera1 manual focus: focus-mode "manual" with
#    manual-focus-pos-type 2 (ratio) and manual-focus-position between min-focus-pos-ratio and
#    max-focus-pos-ratio. Camera2Client knows none of it: "Requested focus mode "manual" is not
#    supported", and a rejected setParameters() drops every other setting of the same call too.
#    Camera2Client now offers "manual" (lenses that can focus only) with a ratio of 0 (closest,
#    the macro end of the app's dial) to 100 (infinity), sent to the HAL as AF mode OFF with
#    lens.focusDistance = minimumFocusDistance * (100 - ratio) / 100 diopters.
#  - White balance: with face detection on (Moto Camera's default) Camera2Client sends
#    control.mode USE_SCENE_MODE + scene FACE_PRIORITY. This HAL applies its scene mode overrides
#    for face priority too (AE on-auto-flash, AWB auto, AF auto in android.control.sceneModeOverrides),
#    so a white balance preset (and manual focus) never reached the sensor: incandescent gave the
#    same preview colours as auto on run 59. When only face detection asks for the scene mode and
#    a white balance preset or manual focus is set, the request now stays in control.mode AUTO;
#    face detection itself (statistics.faceDetectMode) is unchanged.
# Run from /src. Idempotent.
import sys

B = "frameworks/av/services/camera/libcameraservice/api1/"
ok = True


def patch(path, edits, tag="local (222)"):
    global ok
    s = open(path).read()
    if tag in s:
        print("(222): already %s" % path)
        return
    for old, new in edits:
        if s.count(old) != 1:
            print("!!! PATCH FAILED: (222) %s: %s" % (path, old.strip().splitlines()[0]))
            ok = False
            return
        s = s.replace(old, new)
    open(path, "w").write(s)
    print("(222): %s" % path)


patch(B + "client2/Parameters.h", [
    ("""        FOCUS_MODE_FIXED,
        FOCUS_MODE_INVALID = -1
    } focusMode;
""", """        FOCUS_MODE_FIXED,
        FOCUS_MODE_MANUAL, // local (222): Qualcomm "manual", position in manualFocusDistance
        FOCUS_MODE_INVALID = -1
    } focusMode;
    float manualFocusDistance = 0; // local (222): diopters, for FOCUS_MODE_MANUAL
"""),
])

patch(B + "client2/Parameters.cpp", [
    # initialize(): offer "manual" and the ratio range on lenses that can focus
    ("""        params.set(CameraParameters::KEY_SUPPORTED_FOCUS_MODES,
                supportedFocusModes);
    }
    focusState = ANDROID_CONTROL_AF_STATE_INACTIVE;
""", """        // local (222): Qualcomm manual focus, position as a ratio: 0 = closest, 100 = infinity
        if (addComma) supportedFocusModes += ",";
        supportedFocusModes += "manual";
        params.set("min-focus-pos-ratio", "0");
        params.set("max-focus-pos-ratio", "100");
        params.set(CameraParameters::KEY_SUPPORTED_FOCUS_MODES,
                supportedFocusModes);
    }
    focusState = ANDROID_CONTROL_AF_STATE_INACTIVE;
"""),
    # set(): "manual" needs no AF mode of its own
    ("""            } else if (validatedParams.focusMode !=
                    Parameters::FOCUS_MODE_INFINITY) {
""", """            } else if (validatedParams.focusMode !=
                    Parameters::FOCUS_MODE_INFINITY &&
                    validatedParams.focusMode !=
                    Parameters::FOCUS_MODE_MANUAL) { // local (222)
"""),
    # set(): read the manual focus position
    ("""    // FOCUS_AREAS
    res = parseAreas(newParams.get(CameraParameters::KEY_FOCUS_AREAS),
""", """    // local (222): manual focus position, ratio 0 (closest) .. 100 (infinity)
    if (validatedParams.focusMode == FOCUS_MODE_MANUAL) {
        int ratio = newParams.getInt("manual-focus-position");
        if (ratio < 0) ratio = 0;
        if (ratio > 100) ratio = 100;
        camera_metadata_ro_entry_t minFocusDistance =
            staticInfo(ANDROID_LENS_INFO_MINIMUM_FOCUS_DISTANCE, 0, 0, false);
        float closest = minFocusDistance.count ? minFocusDistance.data.f[0] : 0;
        validatedParams.manualFocusDistance = closest * (100 - ratio) / 100.0f;
    }

    // FOCUS_AREAS
    res = parseAreas(newParams.get(CameraParameters::KEY_FOCUS_AREAS),
"""),
    # updateRequest(): stay in AUTO control mode when face priority would override the user's
    # white balance or manual focus
    ("""    if (enableFaceDetect || sceneModeActive) {
        reqControlMode = ANDROID_CONTROL_MODE_USE_SCENE_MODE;
    }
""", """    // local (222): this HAL applies the FACE_PRIORITY scene overrides (AWB auto, AF auto), so
    // with only face detection asking for the scene mode, keep AUTO for a white balance preset
    // or manual focus
    if (sceneModeActive || (enableFaceDetect &&
            wbMode == ANDROID_CONTROL_AWB_MODE_AUTO &&
            focusMode != Parameters::FOCUS_MODE_MANUAL)) {
        reqControlMode = ANDROID_CONTROL_MODE_USE_SCENE_MODE;
    }
"""),
    # updateRequest(): AF off at the chosen distance
    ("""        case Parameters::FOCUS_MODE_INFINITY:
        case Parameters::FOCUS_MODE_FIXED:
            reqFocusMode = ANDROID_CONTROL_AF_MODE_OFF;
            break;
""", """        case Parameters::FOCUS_MODE_INFINITY:
        case Parameters::FOCUS_MODE_FIXED:
            reqFocusMode = ANDROID_CONTROL_AF_MODE_OFF;
            break;
        case Parameters::FOCUS_MODE_MANUAL: // local (222)
            reqFocusMode = ANDROID_CONTROL_AF_MODE_OFF;
            reqFocusDistance = manualFocusDistance;
            break;
"""),
    # string <-> enum
    ("""        !strcmp(focusMode, CameraParameters::FOCUS_MODE_CONTINUOUS_PICTURE) ?
            Parameters::FOCUS_MODE_CONTINUOUS_PICTURE :
        Parameters::FOCUS_MODE_INVALID;
""", """        !strcmp(focusMode, CameraParameters::FOCUS_MODE_CONTINUOUS_PICTURE) ?
            Parameters::FOCUS_MODE_CONTINUOUS_PICTURE :
        !strcmp(focusMode, "manual") ? // local (222)
            Parameters::FOCUS_MODE_MANUAL :
        Parameters::FOCUS_MODE_INVALID;
"""),
    ("""        case FOCUS_MODE_FIXED:
            return CameraParameters::FOCUS_MODE_FIXED;
""", """        case FOCUS_MODE_FIXED:
            return CameraParameters::FOCUS_MODE_FIXED;
        case FOCUS_MODE_MANUAL: // local (222)
            return "manual";
"""),
])

patch(B + "Camera2Client.cpp", [
    # autoFocus(): nothing to do in manual focus, report success at once (like INFINITY)
    ("""        if (l.mParameters.focusMode == Parameters::FOCUS_MODE_FIXED ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_INFINITY) {
            notifyImmediately = true;
""", """        if (l.mParameters.focusMode == Parameters::FOCUS_MODE_FIXED ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_INFINITY ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_MANUAL) { // local (222)
            notifyImmediately = true;
"""),
    # cancelAutoFocus(): same
    ("""        // Canceling does nothing in FIXED or INFINITY modes
        if (l.mParameters.focusMode == Parameters::FOCUS_MODE_FIXED ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_INFINITY) {
""", """        // Canceling does nothing in FIXED or INFINITY modes
        if (l.mParameters.focusMode == Parameters::FOCUS_MODE_FIXED ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_INFINITY ||
                l.mParameters.focusMode == Parameters::FOCUS_MODE_MANUAL) { // local (222)
"""),
    # dumpsys
    ("""        CASE_APPEND_ENUM(Parameters::FOCUS_MODE_FIXED)
""", """        CASE_APPEND_ENUM(Parameters::FOCUS_MODE_FIXED)
        CASE_APPEND_ENUM(Parameters::FOCUS_MODE_MANUAL) // local (222)
"""),
])

if not ok:
    sys.exit(1)
