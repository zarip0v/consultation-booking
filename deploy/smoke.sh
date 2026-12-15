#!/usr/bin/env bash
set -euo pipefail

project=${1:?provide a Compose project name}
case "$project" in
  consultation-test-*) ;;
  *) echo 'Use a dedicated consultation-test-* project' >&2; exit 2 ;;
esac
compose=(docker compose --env-file .env.example -f deploy/compose.yaml -p "$project")
"${compose[@]}" up -d --wait --no-build
python3 scripts/demo.py
