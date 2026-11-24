#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "== swap: 4G -> 20G"
sudo swapoff /swap.img
sudo rm -f /swap.img
sudo fallocate -l 20G /swap.img
sudo chmod 600 /swap.img
sudo mkswap /swap.img >/dev/null
sudo swapon /swap.img
grep -q '^/swap.img' /etc/fstab || echo '/swap.img none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
echo 'vm.swappiness=10' | sudo tee /etc/sysctl.d/99-build.conf >/dev/null
sudo sysctl -q --system
swapon --show

echo "== docker"
sudo apt-get install -y -qq docker.io docker-buildx nfs-common >/dev/null
sudo usermod -aG docker builder
sudo systemctl enable --now docker >/dev/null
docker --version

echo "== build folders"
sudo mkdir -p /build/athene /build/ccache /build/dockerfiles
sudo chown -R builder:builder /build
ls -ld /build /build/*
