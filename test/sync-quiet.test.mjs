// node --test   (no dependencies)
// The sync workflow runs in this public repo, whose Actions logs anyone can read, and the
// repo list is private. Quiet mode must print no repo name. `gh` is stubbed, so nothing
// leaves the machine: a fake clone is a fresh local git repo.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { copyFingerprint } from "../lib/sync-status.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const NAMES = ["hidden-owner/hidden-client-repo", "other-owner/codename-x"];

function stubbedGh() {
  const bin = fs.mkdtempSync(path.join(os.tmpdir(), "ccs-gh-"));
  fs.writeFileSync(
    path.join(bin, "gh"),
    `#!/usr/bin/env bash
case "$1 $2" in
  "repo view") echo main ;;
  "repo clone") git init -q -b main "$4" && git -C "$4" commit -q --allow-empty -m init ;;
  "label list") echo skip-e2e ;;
  *) echo "unexpected gh call: $*" >&2; exit 1 ;;
esac
`,
    { mode: 0o755 },
  );
  return bin;
}

function run(env) {
  const bin = stubbedGh();
  return spawnSync("bash", [path.join(ROOT, "sync-to-repos.sh")], {
    encoding: "utf8",
    env: {
      ...process.env,
      PATH: `${bin}:${process.env.PATH}`,
      DRY_RUN: "1",
      SYNC_REPOS: `${NAMES[0]} nextjs\n# a comment\n\n${NAMES[1]}\n`,
      GIT_AUTHOR_NAME: "t", GIT_AUTHOR_EMAIL: "t@example.com",
      GIT_COMMITTER_NAME: "t", GIT_COMMITTER_EMAIL: "t@example.com",
      ...env,
    },
  });
}

test("quiet mode reads the list from SYNC_REPOS and prints no repo name", () => {
  const r = run({ SYNC_QUIET: "1" });
  assert.equal(r.status, 0, r.stderr);
  const all = r.stdout + r.stderr;
  for (const name of NAMES) {
    assert.ok(!all.includes(name), "a repo name reached the output");
    assert.ok(!all.includes(name.split("/")[1]), "a repo's short name reached the output");
  }
  assert.match(r.stdout, /== repo 1 of 2/);
  assert.match(r.stdout, /== repo 2 of 2/);
  assert.match(r.stdout, /^2 repos: /m);
});

test("a failed repo prints the script line it stopped at and no name", () => {
  const bin = fs.mkdtempSync(path.join(os.tmpdir(), "ccs-gh-fail-"));
  fs.writeFileSync(path.join(bin, "gh"), `#!/usr/bin/env bash
echo "boom for ${NAMES[0]}" >&2
exit 1
`, { mode: 0o755 });
  const r = spawnSync("bash", [path.join(ROOT, "sync-to-repos.sh")], {
    encoding: "utf8",
    env: { ...process.env, PATH: `${bin}:${process.env.PATH}`, DRY_RUN: "1", SYNC_QUIET: "1", SYNC_REPOS: `${NAMES[0]}\n` },
  });
  assert.notEqual(r.status, 0);
  const all = r.stdout + r.stderr;
  assert.match(r.stdout, /^   failed-at line \d+$/m);
  for (const name of NAMES) assert.ok(!all.includes(name.split("/")[1]), "a repo name reached the output");
});

test("without quiet mode the names do print, so the test above can fail", () => {
  const r = run({});
  assert.equal(r.status, 0, r.stderr);
  assert.ok(r.stdout.includes(NAMES[0]));
});

test("preserving an existing sync PR fast-forwards and refuses conflict or local edits", () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "workflow-sync-"));
  const origin = path.join(temp, "origin.git");
  const work = path.join(temp, "seed");
  const bin = path.join(temp, "bin");
  const branch = "chore/fpe-agentic-workflow-sync";
  const env = {
    ...process.env,
    PATH: bin + ":" + process.env.PATH,
    ORIGIN: origin,
    SYNC_PRESERVE_EXISTING: "1",
    MERGE: "0",
    DRY_RUN: "0",
    GIT_AUTHOR_NAME: "fixture",
    GIT_COMMITTER_NAME: "fixture",
    GIT_AUTHOR_EMAIL: "fixture@example.com",
    GIT_COMMITTER_EMAIL: "fixture@example.com",
  };
  const git = (...args) => {
    const r = spawnSync("git", args, { env, encoding: "utf8" });
    assert.equal(r.status, 0, r.stderr);
    return r.stdout.trim();
  };
  const tip = () => git("--git-dir=" + origin, "rev-parse", branch);
  const run = (extra = {}, args = ["--one", "fixture/consumer", ""]) => spawnSync("bash", [path.join(ROOT, "sync-to-repos.sh"), ...args], { env: { ...env, ...extra }, encoding: "utf8" });
  try {
    fs.mkdirSync(bin);
    git("init", "--bare", "-q", "--initial-branch=main", origin);
    git("clone", "-q", origin, work);
    fs.writeFileSync(path.join(work, "AGENTS.md"), "# Local instructions\n");
    git("-C", work, "add", "AGENTS.md");
    git("-C", work, "commit", "-qm", "Start fixture");
    const seed = spawnSync(process.execPath, [path.join(ROOT, "lib/apply.mjs"), work], { env, encoding: "utf8" });
    assert.equal(seed.status, 0, seed.stderr);
    const manifest = path.join(work, ".claude/claude-code-setup.json");
    const previous = JSON.parse(fs.readFileSync(manifest, "utf8"));
    previous.source_revision = "0".repeat(40);
    fs.writeFileSync(manifest, JSON.stringify(previous, null, 2) + "\n");
    git("-C", work, "add", ".");
    git("-C", work, "commit", "-qm", "Seed managed fixture");
    git("-C", work, "push", "-q", "origin", "main");
    git("-C", work, "switch", "-qc", branch);
    fs.writeFileSync(path.join(work, "local.txt"), "Keep this branch-only edit.\n");
    git("-C", work, "add", ".");
    git("-C", work, "commit", "-qm", "Preserve an existing branch edit");
    git("-C", work, "push", "-q", "origin", branch);
    const original = tip();
    git("-C", work, "switch", "-q", "main");
    fs.writeFileSync(path.join(work, "base-only.txt"), "Keep this newer default commit.\n");
    git("-C", work, "add", "base-only.txt");
    git("-C", work, "commit", "-qm", "Advance the default independently");
    git("-C", work, "push", "-q", "origin", "main");
    git("-C", work, "switch", "-q", branch);
    fs.writeFileSync(path.join(bin, "gh"), [
      "#!/usr/bin/env bash",
      'case "$1 $2" in',
      '  "repo view") echo main ;;',
      '  "repo clone") git clone -q --depth 1 --branch main "file://$ORIGIN" "$4" ;;',
      '  "pr list") if [[ -n "$FIXTURE_PR_LOG" ]]; then printf "%s\\n" "$*" >> "$FIXTURE_PR_LOG"; fi',
      '    if [[ "$*" == *"--state closed"* ]]; then echo "$FIXTURE_CLOSED_HEAD"; exit 0; fi',
      '    args="$*"; while (($#)); do if [[ "$1" == --head ]]; then ref="$2"; break; fi; shift; done',
      '    if [[ "$args" == *autoMergeRequest* && "$args" != *baseRefOid* ]]; then',
      '      if [[ "$FIXTURE_PR_OK" == armed ]]; then echo blocked; elif [[ "$FIXTURE_PR_OK" == none ]]; then echo none; else printf "%s main\\n" "$(git --git-dir="$ORIGIN" rev-parse "$ref")"; fi; exit 0; fi',
      '    if [[ "$ref" == *-preserved && "$FIXTURE_ALT_OPEN" == 1 ]]; then echo blocked',
      '    elif [[ "$ref" == *-preserved || "$FIXTURE_PR_OK" == none ]]; then echo none',
      '    elif [[ "$FIXTURE_PR_OK" == 0 || "$FIXTURE_PR_OK" == armed ]]; then echo blocked',
      '    elif [[ "$FIXTURE_PR_OK" == other-base ]]; then printf "%s %s other-base\\n" "$(git --git-dir="$ORIGIN" rev-parse "$ref")" "$(git --git-dir="$ORIGIN" rev-parse main)"',
      '    else printf "%s %s main\\n" "$(git --git-dir="$ORIGIN" rev-parse "$ref")" "$(git --git-dir="$ORIGIN" rev-parse main)"; fi ;;',
      '  "pr create") if [[ "$FIXTURE_CREATE_COLLISION" == 1 ]]; then echo already exists; exit 1; fi; echo https://github.com/fixture/consumer/pull/1 ;;',
      '  "pr view") printf "%s %s\\n" "$(git --git-dir="$ORIGIN" rev-parse chore/fpe-agentic-workflow-sync-preserved)" "$(git --git-dir="$ORIGIN" rev-parse main)" ;;',
      '  *) exit 91 ;;',
      "esac",
      "",
    ].join("\n"), { mode: 0o755 });
    const pendingAutoMerge = run({ SYNC_PRESERVE_EXISTING: "0", FIXTURE_PR_OK: "armed" });
    assert.equal(pendingAutoMerge.status, 1);
    assert.match(pendingAutoMerge.stdout, /auto-merge state requires review/);
    assert.equal(tip(), original);
    const preservedAutoMerge = run({ FIXTURE_PR_OK: "armed" });
    assert.equal(preservedAutoMerge.status, 1);
    assert.match(preservedAutoMerge.stdout, /no single conflict-free/);
    assert.equal(tip(), original);
    const otherBase = run({ FIXTURE_PR_OK: "other-base" });
    assert.equal(otherBase.status, 1);
    assert.match(otherBase.stdout, /no single conflict-free/);
    assert.equal(tip(), original);
    const raced = run({ FIXTURE_PR_OK: "none", FIXTURE_CREATE_COLLISION: "1" });
    assert.equal(raced.status, 1);
    assert.match(raced.stdout, /replacement PR creation refused/);
    assert.equal(tip(), original);
    git("--git-dir=" + origin, "update-ref", "-d", "refs/heads/" + branch + "-preserved");
    const newPr = run({ FIXTURE_PR_OK: "none" });
    assert.equal(newPr.status, 0, newPr.stderr + newPr.stdout);
    assert.match(newPr.stdout, /opened a PR/);
    const freshTip = git("--git-dir=" + origin, "rev-parse", branch + "-preserved");
    assert.equal(git("--git-dir=" + origin, "rev-parse", freshTip + "^"), git("--git-dir=" + origin, "rev-parse", "main"));
    assert.equal(tip(), original);
    const collision = run({ FIXTURE_PR_OK: "none" });
    assert.equal(collision.status, 1);
    assert.match(collision.stdout, /replacement branch already exists/);
    assert.equal(git("--git-dir=" + origin, "rev-parse", branch + "-preserved"), freshTip);
    const scheduledDuplicate = run({ SYNC_PRESERVE_EXISTING: "0", FIXTURE_ALT_OPEN: "1" });
    assert.equal(scheduledDuplicate.status, 1);
    assert.match(scheduledDuplicate.stdout, /protected replacement PR is open/);
    assert.equal(tip(), original);
    const conflict = run({ FIXTURE_PR_OK: "0" });
    assert.equal(conflict.status, 1);
    assert.match(conflict.stdout, /no single conflict-free/);
    assert.equal(tip(), original);
    git("-C", work, "switch", "-q", "main");
    fs.writeFileSync(path.join(work, "local.txt"), "Incompatible content on default.\n");
    git("-C", work, "add", "local.txt");
    git("-C", work, "commit", "-qm", "Conflict with the protected branch");
    git("-C", work, "push", "-q", "origin", "main");
    const realConflict = run();
    assert.equal(realConflict.status, 1);
    assert.match(realConflict.stdout, /conflicts with its base/);
    assert.equal(tip(), original);
    git("-C", work, "rm", "local.txt");
    git("-C", work, "commit", "-qm", "Remove conflicting default file");
    git("-C", work, "push", "-q", "origin", "main");
    git("-C", work, "switch", "-q", branch);
    const compatible = run();
    assert.equal(compatible.status, 0, compatible.stderr + compatible.stdout);
    assert.match(compatible.stdout, /updated the open PR without rewriting history/);
    const updated = tip();
    assert.notEqual(updated, original);
    git("--git-dir=" + origin, "merge-base", "--is-ancestor", original, updated);
    assert.equal(git("--git-dir=" + origin, "show", updated + ":base-only.txt"), "Keep this newer default commit.");
    assert.equal(git("--git-dir=" + origin, "show", updated + ":local.txt"), "Keep this branch-only edit.");
    const rerun = run();
    assert.equal(rerun.status, 0, rerun.stderr + rerun.stdout);
    assert.equal(tip(), updated);
    const scheduled = run({ SYNC_PRESERVE_EXISTING: "0" });
    assert.equal(scheduled.status, 1);
    assert.match(scheduled.stderr, /not overwriting/);
    assert.equal(tip(), updated);
    git("-C", work, "pull", "-q", "--ff-only", "origin", branch);
    fs.appendFileSync(manifest, " ");
    git("-C", work, "commit", "-qam", "Edit a managed copy");
    git("-C", work, "push", "-q", "origin", branch);
    const edited = tip();
    const refusal = run();
    assert.equal(refusal.status, 1);
    assert.match(refusal.stdout, /managed files cannot be verified or have local edits/);
    assert.equal(tip(), edited);
    git("-C", work, "switch", "-q", "main");
    const knowledge = path.join(work, ".claude/knowledge", "branch-only.md");
    fs.writeFileSync(knowledge, "Keep this target knowledge.\n");
    git("-C", work, "add", knowledge);
    git("-C", work, "commit", "-qm", "Add target knowledge");
    git("-C", work, "push", "-q", "origin", "main");
    const protectedKnowledge = run();
    assert.equal(protectedKnowledge.status, 1);
    assert.match(protectedKnowledge.stdout, /outside the verified copy set/);
    assert.equal(tip(), edited);
    git("-C", work, "rm", knowledge);
    const retired = ".claude/skills/retired-fixture/SKILL.md";
    fs.mkdirSync(path.dirname(path.join(work, retired)), { recursive: true });
    fs.writeFileSync(path.join(work, retired), "# Retired fixture skill\n");
    const old = JSON.parse(fs.readFileSync(manifest, "utf8"));
    old.copied.push(path.posix.dirname(retired));
    old.snapshot_sha256 = copyFingerprint(work, old.copied);
    fs.writeFileSync(manifest, JSON.stringify(old, null, 2) + "\n");
    git("-C", work, "add", "-f", retired, manifest);
    git("-C", work, "commit", "-qm", "Record a formerly managed skill");
    git("-C", work, "push", "-q", "origin", "main");
    const refs = () => git("--git-dir=" + origin, "show-ref");
    const beforeMigration = refs();
    const prLog = path.join(temp, "pr-lookups");
    const migration = run({ FIXTURE_PR_OK: "none", FIXTURE_PR_LOG: prLog });
    assert.equal(migration.status, 1);
    assert.match(migration.stdout, /migration required/);
    assert.ok(!fs.existsSync(prLog), "a stale replacement branch must not mask a migration");
    assert.equal(refs(), beforeMigration);
    const preview = run({ DRY_RUN: "1", SYNC_QUIET: "1", SYNC_REPOS: NAMES[0], FIXTURE_PR_OK: "none", FIXTURE_PR_LOG: prLog }, []);
    assert.equal(preview.status, 1);
    assert.match(preview.stdout, /migration required/);
    assert.ok(!fs.existsSync(prLog));
    assert.ok(!((preview.stdout + preview.stderr).includes(NAMES[0])));
    assert.ok(!((preview.stdout + preview.stderr).includes(retired)));
    assert.equal(refs(), beforeMigration);
    assert.equal(run({ MERGE: "1" }).status, 1);

    const shared = ".claude/skills/delivery-loop/SKILL.md";
    fs.appendFileSync(path.join(work, shared), "\nOld installed version.\n");
    const oldInstall = JSON.parse(fs.readFileSync(manifest, "utf8"));
    oldInstall.snapshot_sha256 = copyFingerprint(work, oldInstall.copied);
    fs.writeFileSync(manifest, JSON.stringify(oldInstall, null, 2) + "\n");
    git("-C", work, "commit", "-qam", "Record stale installed content");
    git("-C", work, "push", "-q", "origin", "main");
    git("-C", work, "switch", "-qC", branch, "main");
    fs.appendFileSync(path.join(work, shared), "\nPrior generated version.\n");
    git("-C", work, "commit", "-qam", "Sync FPE Agentic Workflow");
    git("-C", work, "push", "-q", "--force", "origin", branch);
    const priorGenerated = tip();
    const refreshed = run({ SYNC_PRESERVE_EXISTING: "0" });
    assert.equal(refreshed.status, 0, refreshed.stderr + refreshed.stdout);
    assert.notEqual(tip(), priorGenerated);
    assert.equal(git("--git-dir=" + origin, "rev-parse", tip() + "^"), git("--git-dir=" + origin, "rev-parse", "main"));
    assert.doesNotMatch(git("--git-dir=" + origin, "show", tip() + ":" + shared), /Prior generated version/);

    fs.writeFileSync(path.join(work, "unrelated.txt"), "A second writer's content.\n");
    git("-C", work, "add", "unrelated.txt");
    git("-C", work, "commit", "-q", "--amend", "--no-edit");
    git("-C", work, "push", "-q", "--force", "origin", branch);
    const unrelated = tip();
    const unsafe = run({ SYNC_PRESERVE_EXISTING: "0" });
    assert.equal(unsafe.status, 1);
    assert.match(unsafe.stdout, /changes outside the generated update/);
    assert.equal(tip(), unrelated);

    git("-C", work, "switch", "-qC", branch, "main");
    fs.appendFileSync(path.join(work, shared), "\nGenerated before the default moved.\n");
    git("-C", work, "commit", "-qam", "Sync FPE Agentic Workflow");
    git("-C", work, "push", "-q", "--force", "origin", branch);
    const leftover = tip();
    git("-C", work, "switch", "-q", "main");
    fs.writeFileSync(path.join(work, "after-close.txt"), "The default moved on.\n");
    git("-C", work, "add", "after-close.txt");
    git("-C", work, "commit", "-qm", "Advance the default after the sync PR closed");
    git("-C", work, "push", "-q", "origin", "main");
    for (const closedHead of ["", "f".repeat(40)]) {
      const kept = run({ SYNC_PRESERVE_EXISTING: "0", FIXTURE_PR_OK: "none", FIXTURE_CLOSED_HEAD: closedHead });
      assert.equal(kept.status, 1);
      assert.match(kept.stdout, /changes outside the generated update/);
      assert.equal(tip(), leftover);
    }
    const replaced = run({ SYNC_PRESERVE_EXISTING: "0", FIXTURE_PR_OK: "none", FIXTURE_CLOSED_HEAD: leftover });
    assert.equal(replaced.status, 0, replaced.stderr + replaced.stdout);
    assert.match(replaced.stdout, /opened a PR/);
    assert.equal(git("--git-dir=" + origin, "rev-parse", tip() + "^"), git("--git-dir=" + origin, "rev-parse", "main"));
  } finally {
    fs.rmSync(temp, { recursive: true, force: true });
  }
});

test("guarded sync merge does not queue, remove or merge a changed head", (t) => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "workflow-merge-"));
  t.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const log = path.join(temp, "commands");
  const expected = "a".repeat(40);
  const source = fs.readFileSync(path.join(ROOT, "sync-to-repos.sh"), "utf8");
  const task = source.match(/^merge_pr\(\) \{\n[\s\S]*?^\}/m)[0];
  const run = (mode) => {
    fs.writeFileSync(log, "");
    const script = [
      "set -euo pipefail",
      'gh() {',
      '  printf "%s\\n" "$*" >> "$CALLS"',
      '  case "$1 $2" in',
      '    "pr view") if [[ "$MODE" == existing-auto ]]; then echo blocked; elif [[ "$MODE" == stale ]]; then echo "other main"; else echo "$EXPECTED main"; fi ;;',
      '    "pr ready") return 0 ;;',
      '    "api --method") [[ "$*" == *"sha=$EXPECTED"* ]] || return 96',
      '      [[ "$MODE" == good ]] && echo merged || return 1 ;;',
      '    *) return 97 ;;',
      '  esac',
      '}',
      task,
      'merge_pr https://github.com/fixture/consumer/pull/42 "$EXPECTED" main fixture/consumer',
    ].join("\n");
    const result = spawnSync("bash", ["-c", script], {
      encoding: "utf8",
      env: { ...process.env, CALLS: log, EXPECTED: expected, MODE: mode, SYNC_MERGE_WAIT: "0" },
    });
    assert.equal(result.status, 0, result.stderr);
    return { stdout: result.stdout, calls: fs.readFileSync(log, "utf8") };
  };
  const good = run("good");
  assert.match(good.stdout, /^   merged$/m);
  assert.match(good.calls, new RegExp(`api --method PUT repos/fixture/consumer/pulls/42/merge -f sha=${expected} -f merge_method=squash`));
  for (const mode of ["stale", "existing-auto"]) {
    const result = run(mode);
    assert.match(result.stdout, /not merged/);
    assert.doesNotMatch(result.calls, /pr ready|api --method/);
  }
  const rejected = run("server-rejected");
  assert.match(rejected.stdout, /exact-head merge refused/);
  assert.equal(rejected.calls.match(new RegExp(`sha=${expected}`, "g")).length, 6);
  assert.doesNotMatch(rejected.calls, /--auto|--delete-branch|pr merge/);
});

test("ordinal planner and same-job selector keep the private list out of public outputs", (t) => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "workflow-targets-"));
  t.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const script = path.join(ROOT, "scripts/sync-targets.mjs");
  const owner = "fixture-owner";
  const alpha = owner + "/private-alpha";
  const beta = owner + "/PRIVATE-beta";
  const list = beta + " python\r\n # ignored\r\n\r\n" + alpha + "\tnextjs,postgres # fixture comment\r\n";
  const run = (mode, raw = list, more = {}) => {
    const output = path.join(temp, "out");
    fs.writeFileSync(output, "");
    const r = spawnSync(process.execPath, [script, mode], {
      encoding: "utf8",
      env: { ...process.env, SYNC_OWNER: owner, SYNC_REPOS: raw, GITHUB_OUTPUT: output, ...more },
    });
    return { ...r, output: fs.readFileSync(output, "utf8") };
  };
  const plan = run("plan");
  assert.equal(plan.status, 0, plan.stderr);
  assert.equal(plan.output, "ordinals=[1,2]\ncount=2\n");
  assert.equal(plan.stdout + plan.stderr, "");
  const selected = run("select", list, { SYNC_ORDINAL: "1", SYNC_EXPECTED_COUNT: "2" });
  assert.equal(selected.status, 0, selected.stderr);
  assert.equal(selected.output, "repository=private-alpha\nfull_name=" + alpha + "\nline=" + alpha + " nextjs,postgres\n");
  assert.deepEqual(selected.stdout.trim().split("\n"), [
    "::add-mask::private-alpha", "::add-mask::" + alpha, "::add-mask::" + alpha + " nextjs,postgres",
  ]);
  assert.equal(selected.stderr, "");
  assert.doesNotMatch(selected.stdout + selected.output, /PRIVATE-beta/i);
  const second = run("select", list, { SYNC_ORDINAL: "2", SYNC_EXPECTED_COUNT: "2" });
  assert.equal(second.status, 0, second.stderr);
  assert.match(second.output, /repository=PRIVATE-beta\n/);
  const bad = [
    "", "# comment only", "foreign-owner/private-alpha", alpha + "\n" + alpha.toUpperCase(),
    owner + "/..", owner + "/repo,another", alpha + " nextjs,,postgres", alpha + " nextjs extra",
    alpha + "\u000b", alpha + "\u001b[0m", alpha + "\n::set-output name=repository::bad",
    Array.from({ length: 33 }, (_, i) => owner + "/repo-" + i).join("\n"),
  ];
  for (const raw of bad) {
    const result = run("plan", raw);
    assert.notEqual(result.status, 0);
    assert.equal(result.output + result.stdout, "");
    assert.equal(result.stderr, "Invalid sync target list, selection or output\n");
  }
  for (const [ordinal, count] of [["0", "2"], ["3", "2"], ["1", "3"], ["1\nrepo=evil", "2"], ["", "2"]]) {
    const result = run("select", list, { SYNC_ORDINAL: ordinal, SYNC_EXPECTED_COUNT: count });
    assert.notEqual(result.status, 0);
    assert.equal(result.output + result.stdout, "");
    assert.equal(result.stderr, "Invalid sync target list, selection or output\n");
  }
});

test("scoped sync workflow verifies one installation repository before any write", () => {
  const workflow = fs.readFileSync(path.join(ROOT, ".github/workflows/sync.yml"), "utf8");
  assert.match(workflow, /ordinals: \$\{\{ steps\.targets\.outputs\.ordinals \}\}/);
  assert.match(workflow, /count: \$\{\{ steps\.targets\.outputs\.count \}\}/);
  assert.match(workflow, /max-parallel: 2/);
  assert.match(workflow, /fail-fast: false/);
  assert.match(workflow, /repository != ''/);
  assert.match(workflow, /repositories: \$\{\{ steps\.target\.outputs\.repository \}\}/);
  assert.doesNotMatch(workflow, /skip-token-revoke|skip_token_revoke/);
  assert.match(workflow, /SYNC_REPOS: \$\{\{ steps\.target\.outputs\.line \}\}/);
  assert.match(workflow, /GATE_GH_TOKEN: \$\{\{ github\.token \}\}/);
  assert.match(workflow, /bash sync-to-repos\.sh \| tee/);
  assert.doesNotMatch(workflow, /bash sync-to-repos\.sh --one/);
  const block = workflow.split("name: Verify the token can access exactly the selected repository")[1]
    .split("      - name: Commit as the App's bot")[0].split("        run: |\n")[1]
    .trimEnd().split("\n").map(line => line.slice(10)).join("\n");
  const target = "fixture-owner/private-alpha";
  const fake = [
    'gh() {',
    '  [[ "$*" == "api --paginate /installation/repositories" ]] || return 96',
    '  printf "%s\\n" "$MOCK_RESPONSE"',
    '  return "$MOCK_STATUS"',
    '}',
  ].join("\n");
  const one = { total_count: 1, repositories: [{ full_name: target }] };
  const cases = [
    [one, "fictional", 0, true],
    [{ total_count: 1, repositories: [{ full_name: target.toUpperCase() }] }, "fictional", 0, true],
    [{ total_count: 2, repositories: [{ full_name: target }, { full_name: "fixture-owner/private-beta" }] }, "fictional", 0, false],
    [{ total_count: 1, repositories: [{ full_name: "fixture-owner/private-beta" }] }, "fictional", 0, false],
    [{ total_count: 0, repositories: [] }, "fictional", 0, false],
    [one, "", 0, false],
    [one, "fictional", 1, false],
  ];
  for (const [response, auth, status, expected] of cases) {
    const r = spawnSync("bash", ["--noprofile", "--norc", "-c", fake + "\n" + block], {
      encoding: "utf8",
      env: { PATH: process.env.PATH, GH_TOKEN: auth, TARGET_REPOSITORY: target,
        MOCK_RESPONSE: JSON.stringify(response), MOCK_STATUS: String(status) },
    });
    assert.equal(r.status === 0, expected, r.stderr);
    assert.doesNotMatch(r.stdout + r.stderr, /private-alpha|private-beta/);
  }
  const exactGate = fs.readFileSync(path.join(ROOT, "sync-to-repos.sh"), "utf8");
  assert.match(exactGate, /head.*rev-parse origin\/main/);
  assert.match(exactGate, /GATE_GH_TOKEN:-/);
  assert.match(exactGate, /--workflow check\.yml --commit "\$head"/);
});
