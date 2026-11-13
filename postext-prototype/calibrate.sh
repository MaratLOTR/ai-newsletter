#!/usr/bin/env bash
set -euo pipefail
prototype_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$prototype_dir/output"
# Use only the existing image; never build, install dependencies, or pull.
docker run --rm --pull=never --network=none --read-only \
  --cap-drop=ALL --security-opt=no-new-privileges \
  --memory=768m --cpus=1 --pids-limit=64 --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  -v "$prototype_dir/calibrated.mjs:/app/calibrated.mjs:ro" \
  -v "$prototype_dir/layout-fixtures.json:/app/layout-fixtures.json:ro" \
  -v "$prototype_dir/output:/output" \
  newsletter-postext:1.73.0 node calibrated.mjs
