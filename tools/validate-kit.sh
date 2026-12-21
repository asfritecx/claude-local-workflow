#!/usr/bin/env bash
# Hermetic validation of the kit: the base layer's inbox and glossary chains, and the optional browser layer.
# Usage: bash tools/validate-kit.sh [--e2e] [--no-guard] [--no-mutations] [--only CHECK ...]
# Needs python3 (and jq for the install-command and guard checks). Reads the kit; never writes to it.
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "FAIL validate-kit: python3 is required" >&2
  exit 2
fi
if ! command -v jq >/dev/null 2>&1; then
  echo "skip: jq is missing, so the install-command and guard checks are skipped" >&2
fi

exec python3 "$here/validate-kit.py" "$@"
