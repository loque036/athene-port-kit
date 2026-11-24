#!/bin/bash
# wait for run5 to exit, save its log, start run6 with fixes 77-80
while [ "$(docker inspect -f {{.State.Running}} athene-build-22)" = true ]; do sleep 60; done
docker logs athene-build-22 > /build/jobs/logs-athene-22-run5b.log 2>&1
docker rm athene-build-22
docker run -d --name athene-build-22 -v /build/athene:/src -v /hdd:/hdd -v /storage:/storage -v /build/ccache:/ccache -v /build/out-zips:/out-zips -v /build/jobs:/jobs:ro rom-build:athene bash -c "bash /jobs/athene-22.2-rebuild.sh; echo EXIT=\$?"
