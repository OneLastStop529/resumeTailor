#!/usr/bin/env bash
# Compatibility launcher; all arguments use the new resume-tailor subcommands.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${VIRTUAL_ENV:-$ROOT/.venv}/bin/python"
if [ ! -x "$PYTHON" ]; then PYTHON=python3; fi
exec "$PYTHON" -m resume_tailor.cli "$@"
