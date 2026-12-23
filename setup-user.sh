#!/usr/bin/env bash
# Install local, reviewed Agentic Workflow skills and agents at user scope.
set -euo pipefail

if (($# != 0)); then
  printf 'Usage: %s\n' "$0" >&2
  exit 2
fi
if [[ -z "${BASH_SOURCE[0]:-}" || ! -f "${BASH_SOURCE[0]}" ]]; then
  printf 'Run this installer from a reviewed local checkout; remote bootstrap is disabled.\n' >&2
  exit 1
fi

CONFIG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
if [[ ! -f "$SRC/user/plugins.txt" || -L "$SRC/user/plugins.txt" ]]; then
  printf 'Local reviewed source is required; no network fallback.\n' >&2
  exit 1
fi
if grep -Eq '^[[:space:]]*[^#[:space:]]' "$SRC/user/plugins.txt"; then
  printf 'External plugin installations are not supported.\n' >&2
  exit 1
fi
# Local Node helper verifies ownership, path safety and stages all changes before writing.
if [[ ! -f "$SRC/scripts/install-user.mjs" || -L "$SRC/scripts/install-user.mjs" ]]; then
  printf 'Missing reviewed local installer helper; no network fallback.\n' >&2
  exit 1
fi
node "$SRC/scripts/install-user.mjs" "$CONFIG"

# Configure only this reviewed checkout after installation succeeds.
if git -C "$SRC" rev-parse --git-dir >/dev/null 2>&1 && [[ -d "$SRC/.githooks" ]]; then
  git -C "$SRC" config core.hooksPath .githooks
fi
