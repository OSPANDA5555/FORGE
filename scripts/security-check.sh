#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
command -v python3 >/dev/null || { echo "Missing python3" >&2; exit 2; }
exec python3 security/ci/checks.py "${@:-all}"
