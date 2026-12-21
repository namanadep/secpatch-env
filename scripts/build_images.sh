#!/usr/bin/env bash
# Build and push the agent and verifier images for every task.
# Usage: scripts/build_images.sh ghcr.io/<you> [--no-push]
# Then: python -m secpatch.generate --image-prefix ghcr.io/<you>
set -euo pipefail
PREFIX="${1:?registry prefix, e.g. ghcr.io/namanadep}"
PUSH="${2:-}"
VERSION="$(python3 -c 'from secpatch.generate import VERSION; print(VERSION)')"
for d in tasks/*/; do
  id="$(basename "$d")"
  docker build -t "$PREFIX/secpatch-$id-agent:$VERSION" "$d/environment"
  docker build -t "$PREFIX/secpatch-$id-verifier:$VERSION" "$d/tests"
  if [ "$PUSH" != "--no-push" ]; then
    docker push "$PREFIX/secpatch-$id-agent:$VERSION"
    docker push "$PREFIX/secpatch-$id-verifier:$VERSION"
  fi
done
