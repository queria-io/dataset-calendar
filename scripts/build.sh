#!/usr/bin/env bash
set -euo pipefail
export FDL_DBT_PREPARE=1
exec "$(dirname "$0")/../shared/scripts/build-fdl.sh" "$@"
