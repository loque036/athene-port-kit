#!/bin/bash
# quick check inside container: local patches + lunch (+ optional make targets in $@)
cd /src; export PATH=/opt/py2:$PATH
bash /jobs/athene-local.sh 2>&1 | grep -E "PATCH FAILED|applied|rror" | tail -5
set +u; source build/envsetup.sh >/dev/null
lunch lineage_athene-userdebug > /tmp/lunch.log 2>&1; grep -E "error|PLATFORM_VERSION=" /tmp/lunch.log
[[ $# -gt 0 ]] && m -k -j6 "$@" 2>&1 | grep -E "error|FAILED|failed" | grep -v "^FAILED: ninja" | sort -u | head -60
echo LUNCHTEST_END
