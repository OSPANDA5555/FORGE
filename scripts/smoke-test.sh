#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec python3 -u scripts/release.py smoke-test
