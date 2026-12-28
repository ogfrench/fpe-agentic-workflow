#!/usr/bin/env bash
# Push this repo's shared setup into every repo in repos.local.txt, one PR per repo.
# That list stays out of git: this repo is public, and a repo's name can name a client.
#
# Selected existing root instruction files receive a bounded standing-instructions block;
# existing repo instructions remain intact and only the marked block is updated.
# Why copies at all: cloud sessions (claude.ai/code) never install plugins from
# a repo's settings, but they do load its committed .claude/skills/, its hooks
# and its .mcp.json. Local sessions also get the plugins through the marketplace.
#
# Usage: bash sync-to-repos.sh                 # open PRs
#        MERGE=1 bash sync-to-repos.sh         # open (or find) them, mark them ready and squash-merge
#        DRY_RUN=1 bash sync-to-repos.sh       # commit in a temp clone, push nothing
#        KEEP=<dir> DRY_RUN=1 ...              # also keep each prepared clone in <dir>
#        bash sync-to-repos.sh owner/name      # only these repos, not the list
#        DRAFT=1 ...                           # open the PRs as drafts
#        SYNC_LABELS=skip-e2e ...              # add these labels where the repo has them
#
# The sync workflow (.github/workflows/sync.yml) runs it with the list in SYNC_REPOS
# (a secret, same format as the file) and SYNC_QUIET=1. This repo is public and so are
# its Actions logs: quiet mode prints list positions and counts, never a repo's name,
# a PR link or a command's error text. A failure also prints the script line it stopped at.
#
# repos.local.txt: one repo per line, optionally followed by the stacks it uses, which
# decide the practices it gets (see kb/_vocab.json). No stacks means the general ones only:
#   owner/name nextjs,postgres,shadcn
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
BRANCH="chore/fpe-agentic-workflow-sync"
SUBJECT="Sync FPE Agentic Workflow"

merge_pr() {
  local url="$1" expected="$2" base="$3" repo="$4" pr observed try
  [[ "$expected" =~ ^[0-9a-f]{40}$ && "$url" == "https://github.com/$repo/pull/"* ]] || return 1
  pr="${url##*/}"
  [[ "$pr" =~ ^[1-9][0-9]*$ ]] || return 1
  observed="$(gh pr view "$url" --json state,headRefOid,baseRefName,isCrossRepository,autoMergeRequest \
    -q 'if .state == "OPEN" and .isCrossRepository == false and .autoMergeRequest == null then [.headRefOid,.baseRefName] | join(" ") else "blocked" end')"
  if [[ "$observed" != "$expected $base" ]]; then
    echo "   ready, not merged: sync PR head, target or auto-merge state requires review"
    return 0
  fi
  gh pr ready "$url" >/dev/null 2>&1 || true
  for try in 1 2 3 4 5 6; do
    observed="$(gh pr view "$url" --json state,headRefOid,baseRefName,isCrossRepository \
      -q 'if .state == "OPEN" and .isCrossRepository == false then [.headRefOid,.baseRefName] | join(" ") else "blocked" end')"
    if [[ "$observed" != "$expected $base" ]]; then
      echo "   ready, not merged: sync PR head or target changed"
      return 0
    fi
    if gh api --method PUT "repos/$repo/pulls/$pr/merge" -f sha="$expected" -f merge_method=squash \
      -q 'if .merged then "merged" else "blocked" end' 2>/dev/null | grep -qx merged; then
      echo "   merged"
      return 0
    fi
    ((try == 6)) || sleep "${SYNC_MERGE_WAIT:-10}"
  done
  echo "   ready, not merged: exact-head merge refused; required checks or branch rules may be pending"
}

sync_open_pr() {
  local base="$2"
  gh pr list --repo "$1" --head "${3:-$BRANCH}" --state open \
    --json headRefOid,baseRefOid,baseRefName,isCrossRepository,mergeable,autoMergeRequest \
    -q 'if length == 0 then "none" elif length == 1 and (.[0] | .isCrossRepository == false and .mergeable == "MERGEABLE" and .autoMergeRequest == null) then .[0] | [.headRefOid, .baseRefOid, .baseRefName] | join(" ") else "blocked" end' \
    | awk -v base="$base" 'NF == 3 && $3 == base {print $1, $2; next} $0 == "none" {print; next} {print "blocked"}'
}

sync_status() {
  node --input-type=module -e '
    const { pathToFileURL } = await import("node:url");
    const { checkSync } = await import(pathToFileURL(process.argv[1]).href);
    console.log(checkSync(process.argv[2]).status);
  ' "$HERE/lib/sync-status.mjs" "$1" 2>/dev/null || echo unknown
}

# One repo, in its own process, so a failure aborts that repo and nothing else.
sync_one() {
  local repo="$1" stacks="${2:-}" base dir renamed="" odd managed rel out url remote_sha
  local original_branch="$BRANCH" BRANCH="$BRANCH" fresh=0 alternate alternate_state protected_tip
  local work; work="$(mktemp -d)"; trap 'rm -rf "$work"' RETURN
  base="$(gh repo view "$repo" --json defaultBranchRef -q .defaultBranchRef.name)"
  dir="$work/${repo##*/}"
  gh repo clone "$repo" "$dir" -- --quiet --depth 1 --branch "$base" 2>/dev/null
  local preserve="${SYNC_PRESERVE_EXISTING:-0}" expected="" expected_base="" base_sha="" pr_state generated common integrated mode
  base_sha="$(git -C "$dir" rev-parse HEAD)"
  # What the repo held before this sync: a hand-edited copy is about to be overwritten.
  local before
  before="$(sync_status "$dir")"
  if [[ "$preserve" == 1 && "$before" != current && "$before" != outdated ]]; then
    echo "   stopped: managed files cannot be verified or have local edits"
    return 1
  fi

  # `.CLAUDE` works on Windows and macOS but Claude on Linux (cloud sessions)
  # only reads `.claude`. Rename through git, in two steps, or a case-insensitive
  # filesystem treats it as a no-op.
  odd="$(git -C "$dir" ls-files | sed -n 's#^\([^/]*\)/.*#\1#p' | sort -u | grep -ix '\.claude' || true)"
  if [[ -n "$odd" && "$odd" != ".claude" ]]; then
    if [[ "$(wc -l <<<"$odd")" -gt 1 ]]; then
      echo "   both of these are tracked, merge them by hand first: $(tr '\n' ' ' <<<"$odd")" >&2
      return 1
    fi
    git -C "$dir" mv "$odd" .claude-case-fix && git -C "$dir" mv .claude-case-fix .claude
    renamed="Renamed \`$odd/\` to \`.claude/\`: Claude on Linux, which cloud sessions run on, only reads the lowercase name."
  fi

  # A tracked symlink here would make the copy write outside the clone.
  local link
  for link in .claude .claude/skills .claude/agents .claude/commands .claude/route .claude/knowledge CHANGELOG.md; do
    if [[ -L "$dir/$link" ]]; then echo "   $link is a symlink, not syncing this repo" >&2; return 1; fi
  done

  # Run apply outside a process substitution so its failure stops this repo.
  managed="$(node "$HERE/lib/apply.mjs" "$dir" "$stacks")"
  # -f because some repos gitignore .claude/; only the paths apply.mjs manages are forced in.
  while read -r rel; do
    [[ -z "$rel" ]] && continue
    if [[ -e "$dir/$rel" ]]; then git -C "$dir" add -f -- "$rel"
    else git -C "$dir" rm -r -q --cached --ignore-unmatch -- "$rel"; fi
  done <<<"$managed"

  if [[ "$preserve" != 1 ]] && git -C "$dir" diff --cached --quiet; then
    echo "   already in sync"
    return 0
  fi
  # The copies and the knowledge folder are unchanged and only the recorded central commit
  # would move, and the repo is within SYNC_BUFFER commits of it (checkSync says current):
  # no PR for that alone. Past the buffer, it is refreshed.
  local moved
  moved="$(git -C "$dir" diff --cached -U0 -- .claude/claude-code-setup.json | grep -E '^[+-]' \
           | grep -vE '^(\+\+\+|---) ' | grep -v '"source_revision"' || true)"
  if [[ "$preserve" != 1 && "$before" == current && -z "$moved" \
        && "$(git -C "$dir" diff --cached --name-only)" == ".claude/claude-code-setup.json" ]]; then
    echo "   in sync within the buffer: only the recorded commit would move"
    return 0
  fi
  if ! git -C "$dir" diff --cached --quiet && [[ -f "$dir/CHANGELOG.md" ]] && grep -q '^## Unreleased' "$dir/CHANGELOG.md" \
     && ! grep -Eq 'ogfrench/(claude-code-setup|agentic-coding-setup|fpe-agentic-workflow)|<!-- agentic-workflow:sync-changelog -->' "$dir/CHANGELOG.md"; then
    node -e '
      const fs = require("fs"), f = process.argv[1];
      const day = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short" });
      const entry = `### Claude Code setup, ${day}\n\n<!-- agentic-workflow:sync-changelog -->\n\n- Added the shared Claude Code skills under \`.claude/skills/\` and pointed \`.claude/settings.json\` at the ogfrench/fpe-agentic-workflow plugin marketplace, synced from that repo.\n\n`;
      fs.writeFileSync(f, fs.readFileSync(f, "utf8").replace(/^## Unreleased\r?\n\r?\n/m, (m) => m + entry));
    ' "$dir/CHANGELOG.md"
    git -C "$dir" add CHANGELOG.md
  fi

  [[ "$before" == modified ]] && echo "   a managed copy had been edited in the repo; this sync overwrites it"

  local candidate paths=()
  if [[ "$preserve" == 1 ]]; then
    candidate="$(git -C "$dir" write-tree)"
    git -C "$dir" diff --no-renames --name-only -z "$base_sha" "$candidate" > "$work/changed-paths"
    mapfile -d '' -t paths < "$work/changed-paths"
    for rel in "${paths[@]}"; do
      mode="$(git -C "$dir" --literal-pathspecs ls-tree "$candidate" -- "$rel" | cut -d' ' -f1)"
      if [[ "$mode" != 100644 ||
            ( "$rel" != ".claude/claude-code-setup.json" &&
              ! "$rel" =~ ^\.claude/(skills|agents|commands|route)/ ) ]]; then
        echo "   stopped: migration required; update touches files outside the verified copy set"
        return 1
      fi
    done

    pr_state="$(sync_open_pr "$repo" "$base")"
    alternate="${BRANCH}-preserved"
    alternate_state="$(sync_open_pr "$repo" "$base" "$alternate")"
    if [[ "$pr_state" != none && "$alternate_state" != none ]]; then
      echo "   stopped: more than one sync PR candidate"
      return 1
    fi
    if [[ "$pr_state" == none ]]; then
      BRANCH="$alternate"
      pr_state="$alternate_state"
      if [[ "$pr_state" == none ]]; then
        if [[ "$before" == current ]]; then
          echo "   already in sync"
          return 0
        fi
        protected_tip="$(git -C "$dir" ls-remote origin "refs/heads/$original_branch" | cut -f1)"
        if [[ ! "$protected_tip" =~ ^[0-9a-f]{40}$ ]]; then
          echo "   stopped: no existing protected branch to replace"
          return 1
        fi
        if [[ -n "$(git -C "$dir" ls-remote origin "refs/heads/$BRANCH")" ]]; then
          echo "   stopped: replacement branch already exists without an open PR"
          return 1
        fi
        fresh=1
      fi
    fi
    read -r expected expected_base <<<"$pr_state"
    if [[ "$fresh" == 0 && ( ! "$expected" =~ ^[0-9a-f]{40}$ || "$expected_base" != "$base_sha" ) ]]; then
      echo "   stopped: no single conflict-free same-repository sync PR"
      return 1
    fi
    if [[ "$fresh" == 0 ]]; then
      local depth=()
      [[ "$(git -C "$dir" rev-parse --is-shallow-repository)" == true ]] && depth=(--unshallow)
      git -C "$dir" fetch -q "${depth[@]}" origin \
        "refs/heads/$base:refs/remotes/origin/$base" \
        "refs/heads/$BRANCH:refs/remotes/origin/$BRANCH"
      if [[ "$(git -C "$dir" rev-parse "origin/$BRANCH")" != "$expected" ||
            "$(git -C "$dir" rev-parse "origin/$base")" != "$base_sha" ]]; then
        echo "   stopped: sync branch or base moved"
        return 1
      fi
    fi
  fi
  git -C "$dir" checkout -q -b "$BRANCH"

  if [[ "$preserve" == 1 ]] && git -C "$dir" diff --cached --quiet; then
    if [[ "$fresh" == 0 ]] && ! git -C "$dir" diff --quiet "$base_sha" "$expected" -- \
      .claude/skills .claude/agents .claude/commands .claude/route .claude/claude-code-setup.json; then
      echo "   stopped: managed files cannot be verified or have local edits"
      return 1
    fi
    echo "   already in sync"
    return 0
  fi
  local commit_subject="$SUBJECT"
  [[ "$preserve" == 1 ]] && commit_subject="Refresh Agentic Workflow while preserving branch history"
  git -C "$dir" commit -q -m "$commit_subject

From ogfrench/fpe-agentic-workflow. Skills are committed under .claude/
because cloud sessions load those but never install plugins from
project settings.${renamed:+

$renamed}

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
  if [[ "$preserve" == 1 ]]; then
    generated="$(git -C "$dir" rev-parse HEAD)"
    if [[ "$(git -C "$dir" rev-parse "HEAD^{tree}")" != "$candidate" ]]; then
      echo "   stopped: committed tree differs from the verified copy set"
      return 1
    fi
  fi
  if [[ "${DRY_RUN:-0}" == 1 ]]; then
    [[ "${SYNC_QUIET:-0}" == 1 ]] || git -C "$dir" show --stat --format=%s HEAD | sed 's/^/   /'
    [[ -n "${KEEP:-}" ]] && cp -r "$dir" "$KEEP/"
    return 0
  fi

  if [[ "$preserve" == 1 ]]; then
    if [[ "$fresh" == 1 ]]; then
      if [[ "$(sync_open_pr "$repo" "$base" "$original_branch")" != none ||
            "$(sync_open_pr "$repo" "$base")" != none ||
            "$(git -C "$dir" ls-remote origin "refs/heads/$base" | cut -f1)" != "$base_sha" ||
            "$(git -C "$dir" ls-remote origin "refs/heads/$original_branch" | cut -f1)" != "$protected_tip" ||
            "$(sync_status "$dir")" != current ]]; then
        echo "   stopped: sync branch or base moved"
        return 1
      fi
      if ! git -C "$dir" push -q --force-with-lease="refs/heads/$BRANCH:" origin "HEAD:refs/heads/$BRANCH"; then
        echo "   stopped: replacement branch already exists without an open PR"
        return 1
      fi
    else
      if git -C "$dir" --literal-pathspecs diff --quiet "$generated" "$expected" -- "${paths[@]}"; then
        echo "   the open sync PR already has this"
        return 0
      fi
      common="$(git -C "$dir" merge-base "$base_sha" "$expected")"
      if ! git -C "$dir" --literal-pathspecs diff --quiet "$common" "$expected" -- "${paths[@]}"; then
        echo "   stopped: managed files cannot be verified or have local edits"
        return 1
      fi
      git -C "$dir" checkout -q --detach "$expected"
      if ! git -C "$dir" merge -q --no-edit "$base_sha"; then
        echo "   stopped: sync PR conflicts with its base"
        return 1
      fi
      if ! git -C "$dir" --literal-pathspecs diff --quiet "$base_sha" HEAD -- "${paths[@]}"; then
        echo "   stopped: managed files cannot be verified or have local edits"
        return 1
      fi
      integrated="$(git -C "$dir" rev-parse HEAD)"
      if ! git -C "$dir" cherry-pick "$generated" > /dev/null ||
         ! cmp -s <(git -C "$dir" diff --no-renames --name-only -z "$base_sha" "$generated") \
                  <(git -C "$dir" diff --no-renames --name-only -z "$integrated" HEAD) ||
         ! git -C "$dir" merge-base --is-ancestor "$expected" HEAD ||
         ! git -C "$dir" --literal-pathspecs diff --quiet "$generated" HEAD -- "${paths[@]}" ||
         [[ "$(sync_status "$dir")" != current ]]; then
        echo "   stopped: managed files cannot be verified or have local edits"
        return 1
      fi
      local other_branch="$alternate"
      [[ "$BRANCH" == "$alternate" ]] && other_branch="$original_branch"
      if [[ "$(sync_open_pr "$repo" "$base")" != "$pr_state" ||
            "$(sync_open_pr "$repo" "$base" "$other_branch")" != none ]]; then
        echo "   stopped: sync branch or base moved"
        return 1
      fi
      if ! git -C "$dir" push -q --force-with-lease="refs/heads/$BRANCH:$expected" origin "HEAD:refs/heads/$BRANCH"; then
        echo "   stopped: fast-forward push refused"
        return 1
      fi
      echo "   updated the open PR without rewriting history"
      return 0
    fi
  else
    if [[ "$(sync_open_pr "$repo" "$base" "${BRANCH}-preserved")" != none ]]; then
      echo "   stopped: a protected replacement PR is open"
      return 1
    fi

    # The branch is ours to overwrite only if its tip is one of our sync commits.
    remote_sha="$(git -C "$dir" ls-remote origin "refs/heads/$BRANCH" | cut -f1)"
    pr_state="$(gh pr list --repo "$repo" --head "$BRANCH" --state open \
      --json headRefOid,baseRefName,isCrossRepository,autoMergeRequest \
      -q 'if length == 0 then "none" elif length == 1 and (.[0] | .isCrossRepository == false and .autoMergeRequest == null) then .[0] | [.headRefOid,.baseRefName] | join(" ") else "blocked" end')"
    if [[ "$pr_state" != none && "$pr_state" != "$remote_sha $base" ]]; then
      echo "   stopped: existing sync PR head, target or auto-merge state requires review"
      return 1
    fi
    local retired=0 closed_heads=""
    if [[ -n "$remote_sha" && "$pr_state" == none ]]; then
      closed_heads="$(gh pr list --repo "$repo" --head "$BRANCH" --state closed --limit 100 \
        --json headRefOid,isCrossRepository -q '.[] | select(.isCrossRepository == false) | .headRefOid')"
      grep -qxF -- "$remote_sha" <<<"$closed_heads" && retired=1
    fi
    if [[ -n "$remote_sha" ]]; then
      git -C "$dir" fetch -q --depth 2 origin "$BRANCH"
      if [[ "$(git -C "$dir" rev-parse FETCH_HEAD)" != "$remote_sha" ||
            "$(git -C "$dir" log -1 --format=%s FETCH_HEAD)" != "$SUBJECT" ]]; then
        echo "   $BRANCH has someone else's commit on it, not overwriting" >&2
        return 1
      fi
      # Same files as the sync already pushed: pushing again would only re-run that repo's
      # CI. Only the managed paths count, so a moved base branch alone does not re-push.
      local paths=()
      mapfile -t paths < <(grep -v '^$' <<<"$managed"; [[ -f "$dir/CHANGELOG.md" ]] && echo CHANGELOG.md)
      if git -C "$dir" diff --quiet FETCH_HEAD HEAD -- "${paths[@]}"; then
        echo "   the open sync PR already has this"
        if [[ "${MERGE:-0}" == 1 ]]; then
          if [[ "$(git -C "$dir" rev-parse FETCH_HEAD)" != "$remote_sha" ]] ||
             ! git -C "$dir" diff --quiet FETCH_HEAD HEAD; then
            echo "   ready, not merged: existing PR tree differs from the generated tree"
            return 0
          fi
          url="$(gh pr list --repo "$repo" --head "$BRANCH" --base "$base" --state open --json url -q 'if length == 1 then .[0].url else "" end')"
          [[ -z "$url" ]] || merge_pr "$url" "$remote_sha" "$base" "$repo"
        fi
        return 0
      fi
      if [[ "$retired" == 0 ]]; then
        if [[ "$(git -C "$dir" rev-list --parents -n 1 FETCH_HEAD)" != "$remote_sha $base_sha" ]]; then
          echo "   stopped: existing sync branch has changes outside the generated update"
          return 1
        fi
        git -C "$dir" diff --no-renames --name-only -z "$base_sha" HEAD > "$work/generated-paths"
        git -C "$dir" diff --no-renames --name-only -z "$base_sha" FETCH_HEAD > "$work/existing-paths"
        local -A generated_paths=()
        while IFS= read -r -d '' rel; do generated_paths["$rel"]=1; done < "$work/generated-paths"
        while IFS= read -r -d '' rel; do
          if [[ "${generated_paths[$rel]:-0}" != 1 ]]; then
            echo "   stopped: existing sync branch has changes outside the generated update"
            return 1
          fi
        done < "$work/existing-paths"
      fi
    fi
    git -C "$dir" push -q --force-with-lease="$BRANCH:$remote_sha" origin "$BRANCH"
  fi

  local edited="" flags=() labels=() label have num
  [[ "$before" == modified ]] && edited="**A managed copy here had been edited by hand.** This sync overwrites it. If the edit should stay, make it in claude-code-setup and sync again."
  [[ "${DRAFT:-0}" == 1 ]] && flags+=(--draft)
  if [[ "$preserve" != 1 && -n "${SYNC_LABELS:-}" ]]; then
    have="$(gh label list --repo "$repo" --limit 1000 --json name -q '.[].name' 2>/dev/null || true)"
    IFS=, read -ra labels <<<"$SYNC_LABELS"
    for label in "${labels[@]}"; do
      if grep -qxF -- "$label" <<<"$have"; then flags+=(--label "$label"); fi
    done
  fi
  local body="Synced from [ogfrench/fpe-agentic-workflow](https://github.com/ogfrench/fpe-agentic-workflow) by \`sync-to-repos.sh\`.

- \`.claude/skills/\`: committed copies of the shared skills. Cloud sessions load these, but they never install plugins from project settings.
- \`.claude/settings.json\`: registers the \`ogfrench\` marketplace and merges shared hooks/settings. Existing project-owned plugin activations and permissions are retained; sync does not enable third-party plugins by default.
- \`.claude/knowledge/\`: the practices for this repo's stacks (\`bundle.md\`, one card per practice, a search index). A SessionStart hook prints \`must.md\` from it, a few lines.
- \`.claude/claude-code-setup.json\`: lists the synced copies, so a skill removed upstream is removed here too. Records the source commit and a fingerprint, so drift can be detected read-only.
- Selected root instruction files (\`AGENTS.md\` and/or \`CLAUDE.md\`): canonical standing instructions in a marked block. Existing instructions remain intact; the target decides which entrypoints are managed.${renamed:+
- $renamed}

Edit managed copies in fpe-agentic-workflow, not downstream: the next sync overwrites them.${edited:+

$edited}

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
  local ready=() f
  for f in ${flags[@]+"${flags[@]}"}; do [[ "$f" == --draft ]] || ready+=("$f"); done
  create() { gh pr create --repo "$repo" --base "$base" --head "$BRANCH" --title "$SUBJECT" --body "$body" "$@" 2>&1; }
  if [[ "$fresh" == 1 ]]; then
    if ! out="$(create ${flags[@]+"${flags[@]}"})"; then
      echo "   stopped: replacement PR creation refused; branch retained"
      return 1
    fi
    url="$(grep -o 'https://github.com/[^ ]*/pull/[0-9]*' <<<"$out" | tail -1 || true)"
    if [[ -z "$url" || "$(gh pr view "$url" --json state,headRefOid,baseRefOid,isCrossRepository \
      -q 'if .state == "OPEN" and .isCrossRepository == false then [.headRefOid,.baseRefOid] | join(" ") else "blocked" end')" != "$generated $base_sha" ]]; then
      echo "   stopped: replacement PR head or base was not verified"
      return 1
    fi
    echo "   opened a PR on the replacement branch"
    [[ "${SYNC_QUIET:-0}" == 1 ]] || echo "   $url"
    return 0
  fi
  if out="$(create ${flags[@]+"${flags[@]}"})"; then
    echo "   opened a PR"
  elif [[ "${DRAFT:-0}" == 1 ]] && grep -qi "draft" <<<"$out" \
       && out="$(create ${ready[@]+"${ready[@]}"})"; then
    # Draft PRs are not on every plan for a private repo: open it ready instead.
    echo "   opened a PR (drafts not available there)"
  elif grep -q "already exists" <<<"$out"; then
    # Dependabot's way: the open PR now carries this sync, so refresh its description too.
    # REST, which needs only Pull requests write; `gh pr edit` also reads project fields.
    num="$(gh pr list --repo "$repo" --head "$BRANCH" --state open --json number -q '.[0].number')"
    gh api -X PATCH "repos/$repo/pulls/$num" -f body="$body" >/dev/null
    out="https://github.com/$repo/pull/$num"
    echo "   updated the open PR"
  else
    echo "$out" >&2
    return 1
  fi
  url="$(grep -o 'https://github.com/[^ ]*/pull/[0-9]*' <<<"$out" | tail -1 || true)"
  [[ "${SYNC_QUIET:-0}" == 1 ]] || echo "   $url"
  if [[ "${MERGE:-0}" == 1 ]]; then
    merge_pr "$url" "$(git -C "$dir" rev-parse HEAD)" "$base" "$repo"
  fi
}

if [[ "${SYNC_PRESERVE_EXISTING:-0}" == 1 && "${MERGE:-0}" == 1 ]]; then
  echo "Preserving sync branches and auto-merging in the same run is not supported." >&2
  exit 1
fi

if [[ "${1:-}" == "--one" ]]; then
  set -o errtrace
  trap 'echo "   failed-at line ${LINENO}" >&2' ERR
  sync_one "$2" "${3:-}"
  exit
fi

# Only ship what CI tested: the checkout must be exactly origin/main, and the
# check workflow must have passed on that commit. A dry run skips the gate.
if [[ "${DRY_RUN:-0}" != 1 ]]; then
  git -C "$HERE" fetch -q origin main
  head="$(git -C "$HERE" rev-parse HEAD)"
  if [[ -n "$(git -C "$HERE" status --porcelain)" || "$head" != "$(git -C "$HERE" rev-parse origin/main)" ]]; then
    echo "Refusing: commit and push first, the checkout must equal origin/main." >&2
    exit 1
  fi
  # In the workflow, GH_TOKEN can only reach the target repos; this repo's own token reads CI.
  ci="$(GH_TOKEN="${GATE_GH_TOKEN:-${GH_TOKEN:-}}" gh run list -R ogfrench/fpe-agentic-workflow --workflow check.yml --commit "$head" --json conclusion -q '.[0].conclusion')"
  if [[ "$ci" != "success" ]]; then
    echo "Refusing: CI on ${head:0:7} is '${ci:-not run yet}', not success." >&2
    exit 1
  fi
fi

LIST="$HERE/repos.local.txt"
if ((! $#)) && [[ -z "${SYNC_REPOS:-}" && ! -f "$LIST" ]]; then
  # The list used to be tracked as repos.txt. Recover it once from this clone's history.
  for c in $(git -C "$HERE" reflog --format=%H 2>/dev/null) $(git -C "$HERE" rev-list --all 2>/dev/null); do
    if git -C "$HERE" cat-file -e "$c:repos.txt" 2>/dev/null; then
      git -C "$HERE" show "$c:repos.txt" > "$LIST"
      echo "Moved the repo list out of git, into repos.local.txt (from ${c:0:7})."
      break
    fi
  done
fi
if (($#)); then repos=("$@")
elif [[ -n "${SYNC_REPOS:-}" ]]; then mapfile -t repos < <(grep -v -e '^#' -e '^\s*$' <<<"$SYNC_REPOS")
elif [[ -f "$LIST" ]]; then mapfile -t repos < <(grep -v -e '^#' -e '^\s*$' "$LIST")
else
  echo "No repos.local.txt: list the repos to sync in it, one owner/name per line." >&2
  exit 1
fi
if ((! ${#repos[@]})); then
  echo "The repo list is empty." >&2
  exit 1
fi
quiet="${SYNC_QUIET:-0}"
failed=() n=0 changed=0 merged=0
errf="$(mktemp)"; trap 'rm -f "$errf"' EXIT
for line in "${repos[@]}"; do
  line="${line%$'\r'}"
  read -r repo stacks _ <<<"$line"
  n=$((n + 1))
  if [[ "$quiet" == 1 ]]; then
    # Position in the list only. A command's error text can name the repo, so it is dropped.
    echo "== repo $n of ${#repos[@]}"
    if out="$(bash "$HERE/sync-to-repos.sh" --one "$repo" "${stacks:-}" 2>"$errf")"; then
      grep -E '^   (already in sync|in sync within the buffer|the open sync PR already has this|opened a PR|updated the open PR|merged|ready, not merged|a managed copy)' <<<"$out" || true
      grep -qE '^   (opened|updated)' <<<"$out" && changed=$((changed + 1))
      grep -qx '   merged' <<<"$out" && merged=$((merged + 1))
    else
      if ! grep -xE '   stopped: (no single conflict-free same-repository sync PR|more than one sync PR candidate|replacement branch already exists without an open PR|no existing protected branch to replace|a protected replacement PR is open|replacement PR creation refused; branch retained|replacement PR head or base was not verified|sync branch or base moved|sync PR conflicts with its base|migration required; update touches files outside the verified copy set|committed tree differs from the verified copy set|managed files cannot be verified or have local edits|fast-forward push refused|existing sync PR head, target or auto-merge state requires review|existing sync branch has changes outside the generated update)' <<<"$out"; then
        echo "   failed (run it from a laptop to see why)"
        grep -m1 -E '^   failed-at line [0-9]+$' "$errf" || true
      fi
      failed+=("$n")
    fi
  else
    echo "== $repo${stacks:+ ($stacks)}"
    bash "$HERE/sync-to-repos.sh" --one "$repo" "${stacks:-}" || failed+=("$repo")
  fi
done
if [[ "$quiet" == 1 ]]; then
  echo "${#repos[@]} repos: $changed with a sync PR opened or updated, $merged merged, ${#failed[@]} failed."
fi
if ((${#failed[@]})); then
  echo "Failed: ${failed[*]}" >&2
  exit 1
fi
