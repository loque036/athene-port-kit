/*
 * local (166): system shim for Motorola's JustShoot engine (/system/lib/libjustshoot.so, loaded
 * by the camera HAL in the system namespace, see fix 149). It needs
 *     std::string android::frameworks::sensorservice::V1_0::toString(Result)
 * which the Android 17 sensorservice HIDL library no longer exports. Only used for log text.
 * (The old libshims_camera had this as a void function, which leaves the caller's string
 * uninitialized.) fix166.py adds this library as NEEDED to libjustshoot.so.
 */
#include <cstdint>
#include <string>

namespace android::frameworks::sensorservice::V1_0 {
enum class Result : int32_t;
__attribute__((visibility("default"))) std::string toString(Result) {
    return "";
}
}  // namespace android::frameworks::sensorservice::V1_0
