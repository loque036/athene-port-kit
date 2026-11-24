#!/bin/bash
# Host-side: wait for the 21.0 fix-72 rebuild, then (only if it succeeded) start the 22.2 switch+sync+build.
L=/build/jobs/logs-athene-chain-22.log
exec >>"$L" 2>&1
echo "[$(date '+%F %T')] waiting for athene-build-21"
docker wait athene-build-21
last=$(docker logs athene-build-21 2>&1 | tail -1)
echo "[$(date '+%F %T')] athene-build-21 finished: $last"
if [[ $last != EXIT=0 ]]; then echo "21.0 rebuild failed -> NOT starting 22.2"; exit 1; fi
docker logs athene-build-21 > /build/jobs/logs-athene-21-run5-fix72.log 2>&1
docker rm athene-build-22 2>/dev/null
docker run -d --name athene-build-22 -v /build/athene:/src -v /hdd:/hdd -v /storage:/storage -v /build/ccache:/ccache -v /build/out-zips:/out-zips -v /build/jobs:/jobs:ro rom-build:athene bash -c "bash /jobs/athene-22.2.sh && bash /jobs/athene-22.2-rebuild.sh; echo EXIT=\$?"
echo "[$(date '+%F %T')] started athene-build-22"
