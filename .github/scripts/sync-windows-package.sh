#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
exec uv run --project site --locked python tools/sync_release.py "$@"
