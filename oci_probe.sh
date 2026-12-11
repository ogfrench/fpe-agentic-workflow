#!/usr/bin/env bash
# Offline preflight. Existing, approved local image only; never pulls or calls a model.
set -euo pipefail
if [ "$#" -ne 3 ]; then
  echo 'usage: oci_probe.sh sha256:<local-image-id> /path/to/codex-linux-x64-binary /path/to/test-strategy-skill-dir' >&2
  exit 2
fi
[[ "$1" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo 'Use a pinned local image ID, not a mutable tag.' >&2; exit 2; }
image=$(docker image inspect --format '{{.Id}}' "$1")
[[ "$image" == "$1" ]]
bin=$(realpath "$2"); src=$(realpath "$3"); dir=$(cd "$(dirname "$0")" && pwd)
test -x "$bin"; test -f "$src/SKILL.md"
if find "$src" ! -type d ! -type f | grep -q .; then echo 'Rejecting links or special files in skill distribution.' >&2; exit 2; fi
trap 'rm -rf -- "$tmp"' EXIT
tmp=$(mktemp -d)
mkdir -p "$tmp/common" "$tmp/treatment/.agents/skills"
cp "$dir/profile_worker.py" "$tmp/common/"
printf 'Offline native preflight; no account or external actions.\n' > "$tmp/common/AGENTS.md"
cp -R "$src" "$tmp/treatment/.agents/skills/test-strategy"
canary=$(python3 -c 'from secrets import token_hex; print(token_hex(24))')
marker="$tmp/treatment/.agents/skills/isolation-marker"
mkdir "$marker"
printf '%s\n' '---' 'name: isolation-marker' "description: Harmless benchmark canary $canary" '---' 'No actions.' > "$marker/SKILL.md"
printf 'Image: %s\n' "$image"
sha256sum "$tmp/common/AGENTS.md" "$bin" "$tmp/treatment/.agents/skills/test-strategy/SKILL.md"
for arm in control treatment; do
  extra=()
  scratch="$tmp/scratch-$arm"
  mkdir -m 700 "$scratch"
  [[ "$arm" != treatment ]] || extra=(--mount "type=bind,src=$tmp/treatment/.agents,dst=/work/.agents,readonly")
  hash=$(printf '%s' "$canary" | sha256sum | cut -d' ' -f1)
  [[ "$arm" == treatment ]] || hash=none
  # Only the approved binary, neutral fixture and (treatment only) skill mount are exposed.
  docker run --pull=never --rm --network=none --read-only --cap-drop=ALL \
    --security-opt no-new-privileges --pids-limit=64 --memory=1g --user "$(id -u):$(id -g)" \
    --mount "type=bind,src=$scratch,dst=/scratch" \
    --mount "type=bind,src=$bin,dst=/tool/codex,readonly" \
    --mount "type=bind,src=$tmp/common/profile_worker.py,dst=/tool/profile_worker.py,readonly" \
    --mount "type=bind,src=$tmp/common/AGENTS.md,dst=/work/AGENTS.md,readonly" \
    "${extra[@]}" --workdir /work --entrypoint python3 "$image" -B /tool/profile_worker.py "$arm" "$hash"
done
