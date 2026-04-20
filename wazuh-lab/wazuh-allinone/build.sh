#!/usr/bin/env bash
# Build the all-in-one Wazuh lab image.
# Run once: cd wazuh-allinone && ./build.sh
# Expected build time: 10-15 min (downloads ~1.5GB of packages)
set -e
cd "$(dirname "$0")"

IMAGE="wazuh-lab-allinone:4.14.4"
echo "==> Building $IMAGE ..."
docker build -t "$IMAGE" .
echo ""
echo "Done! Image: $IMAGE"
echo "Size: $(docker image inspect $IMAGE --format='{{.Size}}' | numfmt --to=iec)"
