/* Android 4.4 has no HIDL services. The camera libraries of Android 8.1 would
 * wait for them forever; tell them at once that there are none.
 * Every function returns an empty sp<>, which the caller passes by address. */
#define NONE(name) __attribute__((visibility("default"))) void *name(void **ret) { *ret = 0; return ret; }
NONE(_ZN7android10frameworks13sensorservice4V1_014ISensorManager10getServiceERKNSt3__112basic_stringIcNS4_11char_traitsIcEENS4_9allocatorIcEEEEb)
NONE(_ZN7android8hardware21defaultServiceManagerEv)
__attribute__((visibility("default")))
void _ZN7android8hardware7details16waitForHwServiceERKNSt3__112basic_stringIcNS2_11char_traitsIcEENS2_9allocatorIcEEEESA_(void) {}

/* The camera service sometimes waits for threads that have already ended.
 * For programs made for Android 8 the C library then stops the program; for
 * older ones it returns an error, which the service handles. */
extern void android_set_application_target_sdk_version(unsigned int) __attribute__((weak));
__attribute__((constructor)) static void be_lenient(void)
{
    if (android_set_application_target_sdk_version) android_set_application_target_sdk_version(25);
}
