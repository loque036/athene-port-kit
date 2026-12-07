# local (201): SIM greyed out in Settings, no signal icon, phone number / SIM status "not available"
# (run 41). The SIM card is detected (CARDSTATE_PRESENT, 2 apps) but no app is ever activated
# (gsm_id=-1), so it stays NOT_READY.
# Cause: init_athene.cpp sets the per-model properties with android::base::SetProperty(), which goes
# through the property service socket; vendor_load_properties() runs before that service accepts
# requests, so all of those calls silently fail on LineageOS 24. On this dual-SIM XT1622
# (ro.boot.dualsim=true) persist.radio.multisim.config=dsds was therefore never set: telephony runs one
# phone while the Qualcomm RIL runs two instances, and the SIM is never activated. ro.hw.radio,
# ro.hw.dualsim, ro.radio.imei.sv and the other model props were missing too.
# Fix: use the file's own property_override() (direct write, works this early) in
# vendor_load_properties() and num_sims(). target_ram() (dalvik heap) is left alone on purpose: the
# heap already comes from the build props, and memory tuning is out of scope here.
# Run from /src. Idempotent.

TAG = "201"
p = "device/motorola/athene/init/init_athene.cpp"
MARK = "local (201)"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

s = open(p).read()
if MARK in s:
    print("(%s): already" % TAG)
    raise SystemExit(0)

start = s.find("void vendor_load_properties()")
ram = s.find("/* Target-Specific Dalvik Heap")
sims = s.find("static void num_sims(void) {")
if min(start, ram, sims) < 0 or not (start < ram < sims):
    fail("init_athene.cpp layout changed")

head, vlp, tram, nsims = s[:start], s[start:ram], s[ram:sims], s[sims:]
n = vlp.count("SetProperty(") + nsims.count("SetProperty(")
if n == 0:
    fail("no SetProperty calls found")
vlp = vlp.replace("SetProperty(", "property_override(")
nsims = nsims.replace("SetProperty(", "property_override(")
note = ("// local (201): property_override() instead of SetProperty(): the property service does not\n"
        "// accept requests yet when vendor_load_properties() runs, so SetProperty() silently failed.\n")
open(p, "w").write(head + note + vlp + tram + nsims)
print("(%s): %d model/SIM properties now set with property_override" % (TAG, n))
