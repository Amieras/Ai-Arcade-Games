#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo 'Run ./scripts/setup.sh first.'; exit 1; }
docker compose up --build
