// local (155): athene health HAL = AOSP example service with one change: the Qualcomm fuel
// gauge (qpnp-fg, 3.10 kernel) reports battery current positive while discharging and
// negative while charging. Android expects the opposite (negative = discharging), so battery
// apps showed wrong numbers. Flip the sign of both current values.
#include <android-base/logging.h>
#include <android/binder_interface_utils.h>
#include <health-impl/ChargerUtils.h>
#include <health-impl/Health.h>
#include <health/utils.h>

using aidl::android::hardware::health::HalHealthLoop;
using aidl::android::hardware::health::Health;
using aidl::android::hardware::health::HealthInfo;
using aidl::android::hardware::health::charger::ChargerCallback;
using aidl::android::hardware::health::charger::ChargerModeMain;

static constexpr const char* gInstanceName = "default";
static constexpr std::string_view gChargerArg{"--charger"};

class AtheneHealth : public Health {
  public:
    using Health::Health;

    // BatteryManager.getIntProperty(CURRENT_NOW / CURRENT_AVERAGE) comes through these.
    ndk::ScopedAStatus getCurrentNowMicroamps(int32_t* out) override {
        auto res = Health::getCurrentNowMicroamps(out);
        if (res.isOk()) *out = -*out;
        return res;
    }
    ndk::ScopedAStatus getCurrentAverageMicroamps(int32_t* out) override {
        auto res = Health::getCurrentAverageMicroamps(out);
        if (res.isOk()) *out = -*out;
        return res;
    }

  protected:
    void UpdateHealthInfo(HealthInfo* info) override {
        info->batteryCurrentMicroamps = -info->batteryCurrentMicroamps;
        info->batteryCurrentAverageMicroamps = -info->batteryCurrentAverageMicroamps;
    }
};

int main(int argc, char** argv) {
    auto config = std::make_unique<healthd_config>();
    ::android::hardware::health::InitHealthdConfig(config.get());
    auto binder = ndk::SharedRefBase::make<AtheneHealth>(gInstanceName, std::move(config));
    if (argc >= 2 && argv[1] == gChargerArg) {
        return ChargerModeMain(binder, std::make_shared<ChargerCallback>(binder));
    }
    LOG(INFO) << "Starting athene health HAL.";
    auto hal_health_loop = std::make_shared<HalHealthLoop>(binder, binder);
    return hal_health_loop->StartLoop();
}
