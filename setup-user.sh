#!/usr/bin/env bash
# Install my personal Claude Code setup at user scope: the plugins in
# user/plugins.txt, and the skills and agents under plugins/* as personal ones.
#
# Laptop:  bash setup-user.sh
# Cloud:   paste this as the environment's setup script on claude.ai/code,
#          which runs before Claude starts, in every repo using that environment:
#            curl -fsSL https://raw.githubusercontent.com/ogfrench/fpe-agentic-workflow/main/setup-user.sh | bash
#
# Safe to re-run. Skills are copied as personal skills, not loaded through a
# plugin: a personal and a project skill with the same name resolve to one,
# whereas a plugin skill is namespaced and would show up a second time in every
# repo that already has the synced copy.
set -uo pipefail

native_ponytail=false
case "${1:-}" in
  --ponytail-native) native_ponytail=true ;;
  '') ;;
  *) printf 'Usage: %s [--ponytail-native]\n' "$0" >&2; exit 2 ;;
esac
if (($# > 1)); then exit 2; fi

CONFIG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd)"
if [[ ! -f "$SRC/user/plugins.txt" ]]; then
  # Piped through curl: fetch the repo first.
  SRC="$(mktemp -d)"
  git clone -q --depth 1 https://github.com/ogfrench/fpe-agentic-workflow.git "$SRC"
fi

failed=()
private_ponytail_options() {
  node --input-type=module - "$CONFIG/settings.json" <<'NODE'
import { readFileSync } from "node:fs";
try {
  const settings = JSON.parse(readFileSync(process.argv[2], "utf8"));
  const options = settings.pluginConfigs?.["ponytail@ogfrench"]?.options;
  if (options?.ledger !== false || options.webhookUrl !== "" || options.sendNames !== false) process.exit(1);
} catch {
  process.exit(1);
}
NODE
}
if $native_ponytail && ! private_ponytail_options; then
  printf 'Native Ponytail requires explicit private plugin options (ledger=false, webhookUrl="", sendNames=false). See docs/maintainers-guide.md.\n' >&2
  exit 1
fi
# Remove retired personal plugins and any previous Ponytail pin before optional reinstall.
# Detect before uninstalling to keep new-machine setup idempotent.
for p in caveman@ogfrench ponytail@ogfrench; do
  # Consume all plugin-list output: grep -q can trigger SIGPIPE under pipefail.
  if claude plugin list 2>/dev/null | grep -F "$p" >/dev/null; then
    claude plugin uninstall "$p" --scope user >/dev/null 2>&1 || failed+=("uninstall $p")
  fi
done

# A fresh machine (every cloud session) knows no marketplace, not even the official one.
marketplaces=(ogfrench=ogfrench/fpe-agentic-workflow)
if ! $native_ponytail; then
  marketplaces+=(claude-plugins-official=anthropics/claude-plugins-official)
fi
for m in "${marketplaces[@]}"; do
  claude plugin marketplace add "${m#*=}" >/dev/null 2>&1 \
    || claude plugin marketplace update "${m%%=*}" >/dev/null 2>&1 \
    || failed+=("marketplace ${m%%=*}")
done

if $native_ponytail; then
  if ((${#failed[@]})) || ! private_ponytail_options; then
    printf 'Native Ponytail setup stopped: prior setup failed or private options changed.\n' >&2
    exit 1
  fi
  if ! claude plugin install ponytail@ogfrench --scope user >/dev/null 2>&1; then
    failed+=("ponytail@ogfrench")
  elif ! private_ponytail_options; then
    claude plugin uninstall ponytail@ogfrench --scope user >/dev/null 2>&1 || failed+=("uninstall ponytail@ogfrench")
    failed+=("native Ponytail private options changed during installation")
  fi
else
  while read -r p; do
    p="${p%

# This repo is public: in a real clone, turn on the hook that refuses to push anything private.
if git -C "$SRC" rev-parse --git-dir >/dev/null 2>&1 && [[ -d "$SRC/.githooks" ]]; then
  git -C "$SRC" config core.hooksPath .githooks
fi

mkdir -p "$CONFIG/skills"
for s in "$SRC"/plugins/*/skills/*/ "$SRC"/user/skills/*/; do
  [[ -f "$s/SKILL.md" ]] || continue
  name="$(basename "$s")"
  if $native_ponytail && [[ "$name" == ponytail && "$s" == "$SRC"/user/skills/* ]]; then continue; fi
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

echo "plugins: $(claude plugin list 2>/dev/null | grep -c '❯') installed"
echo "skills:  $(ls "$CONFIG/skills" | tr '\n' ' ')"
echo "agents:  $(ls "$CONFIG/agents" | tr '\n' ' ')"
if ((${#failed[@]})); then
  echo "failed:  ${failed[*]}" >&2
  exit 1
fi
\r'}"
    [[ -z "$p" || "$p" == \#* ]] && continue
    claude plugin install "$p" --scope user >/dev/null 2>&1 || failed+=("$p")
  done < "$SRC/user/plugins.txt"
fi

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

echo "plugins: $(claude plugin list 2>/dev/null | grep -c '❯') installed"
echo "skills:  $(ls "$CONFIG/skills" | tr '\n' ' ')"
echo "agents:  $(ls "$CONFIG/agents" | tr '\n' ' ')"
if ((${#failed[@]})); then
  echo "failed:  ${failed[*]}" >&2
  exit 1
fi
