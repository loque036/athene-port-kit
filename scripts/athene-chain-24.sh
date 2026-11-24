#!/bin/bash
# Host-side: wait for 23.2 run 15, then (only if the ROM built) start the 24.0 switch+sync+build.
L=/build/jobs/logs-athene-chain-24.log
exec >>"$L" 2>&1
echo "[$(date '+%F %T')] waiting for athene-build-23"
docker wait athene-build-23
docker logs athene-build-23 2>&1 | tail -n +44434 > /build/jobs/logs-athene-23-run15-only.log
if ! grep -q "build completed successfully" /build/jobs/logs-athene-23-run15-only.log; then echo "23.2 run 15 failed -> NOT starting 24.0"; exit 1; fi
if grep -q "FAILED:" /build/jobs/logs-athene-23-run15-only.log; then echo "23.2 run 15 has FAILED lines -> NOT starting 24.0"; exit 1; fi
echo "[$(date '+%F %T')] run 15 OK"
docker rm athene-build-24 2>/dev/null
docker run -d --name athene-build-24 -v /build/athene:/src -v /hdd:/hdd -v /storage:/storage -v /fast/athene/ccache:/ccache -v /storage/athene/out-zips:/out-zips -v /build/jobs:/jobs:ro rom-build:athene bash -c "bash /jobs/athene-24.0.sh && bash /jobs/athene-24.0-rebuild.sh; echo EXIT=\$?"
echo "[$(date '+%F %T')] started athene-build-24"
nohup sh -c "docker logs -f athene-build-24 > /build/jobs/logs-athene-24-run1.log 2>&1" >/dev/null 2>&1 &
