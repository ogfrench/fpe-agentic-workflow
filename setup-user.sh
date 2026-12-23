#!/usr/bin/env bash
# Install local, reviewed Agentic Workflow skills and agents at user scope.
set -uo pipefail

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
failed=()

# This repo is public: in a real clone, turn on the hook that refuses to push anything private.
if git -C "$SRC" rev-parse --git-dir >/dev/null 2>&1 && [[ -d "$SRC/.githooks" ]]; then
  git -C "$SRC" config core.hooksPath .githooks
fi

mkdir -p "$CONFIG/skills"
for s in "$SRC"/plugins/*/skills/*/ "$SRC"/user/skills/*/; do
  [[ -f "$s/SKILL.md" ]] || continue
  name="$(basename "$s")"
  rm -rf "${CONFIG:?}/skills/$name"
  cp -r "$s" "$CONFIG/skills/$name"
done

# User-level rules load across projects; install only the known shared rule.
# Never follow a symlink or overwrite a rule not owned by this setup.
rule="$CONFIG/rules/pr-progress.md"
source_rule="$SRC/user/rules/pr-progress.md"
if [[ -L "$CONFIG/rules" ]]; then
  failed+=("rules folder $CONFIG/rules is a symlink; refusing to write")
elif [[ -f "$source_rule" ]]; then
  if ! mkdir -p "$CONFIG/rules"; then
    failed+=("cannot create rules folder $CONFIG/rules")
  elif [[ -L "$rule" ]]; then
    failed+=("rule $rule is a symlink; refusing to overwrite")
  elif [[ ! -e "$rule" ]] || grep -Fxq "<!-- managed: fpe-agentic-workflow/pr-progress -->" "$rule"; then
    cp "$source_rule" "$rule" || failed+=("could not install $rule")
  else
    failed+=("rule $rule exists and is not managed by this setup")
  fi
fi

# Subagents too: they reach a project through the sync, but not a bare laptop or cloud session.
mkdir -p "$CONFIG/agents"
for a in "$SRC"/plugins/*/agents/*.md; do
  [[ -f "$a" ]] && cp "$a" "$CONFIG/agents/$(basename "$a")"
done

echo "skills:  $(ls "$CONFIG/skills" | tr '\n' ' ')"
echo "agents:  $(ls "$CONFIG/agents" | tr '\n' ' ')"
if ((${#failed[@]})); then
  echo "failed:  ${failed[*]}" >&2
  exit 1
fi
