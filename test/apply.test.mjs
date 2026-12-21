// node --test   (no dependencies)
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { apply, deepMerge } from "../lib/apply.mjs";
import { BUDGET } from "../lib/kb.mjs";
import { ignoreRouteInKnip } from "../lib/preflight.mjs";
import { checkSync, commitsBehind, sourceRevision, SYNC_BUFFER } from "../lib/sync-status.mjs";
import { execFileSync } from "node:child_process";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), "ccs-test-"));
const read = (f) => JSON.parse(fs.readFileSync(f, "utf8"));
const write = (f, v) => {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, typeof v === "string" ? v : JSON.stringify(v));
};
const snapshot = (dir) =>
  fs.readdirSync(dir, { recursive: true }).sort().map((p) => {
    const f = path.join(dir, p);
    return fs.statSync(f).isFile() ? `${p}:${fs.readFileSync(f, "utf8")}` : p;
  });

test("deepMerge keeps what the target had and adds ours", () => {
  const target = {
    permissions: { allow: ["Bash(npm test)"], deny: ["Bash(git push -f:*)"] },
    hooks: { SessionStart: [{ hooks: [{ type: "command", command: "npm ci" }] }] },
    enabledPlugins: { "x@y": false },
  };
  const ours = {
    permissions: { allow: ["Bash(npm test)", "Bash(git status:*)"] },
    hooks: { SessionStart: [{ hooks: [{ type: "command", command: "echo hi" }] }] },
    enabledPlugins: { "a@b": true },
  };
  assert.deepEqual(deepMerge(target, ours), {
    permissions: { allow: ["Bash(npm test)", "Bash(git status:*)"], deny: ["Bash(git push -f:*)"] },
    hooks: {
      SessionStart: [
        { hooks: [{ type: "command", command: "npm ci" }] },
        { hooks: [{ type: "command", command: "echo hi" }] },
      ],
    },
    enabledPlugins: { "x@y": false, "a@b": true },
  });
});

test("apply on the real repo: copies skills, merges settings, is idempotent", () => {
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), { permissions: { allow: ["Bash(npm test)"] }, hooks: { PreCompact: [] } });
  write(path.join(t, ".claude/skills/mine/SKILL.md"), "user's own skill");

  const managed = apply(t);
  const settings = read(path.join(t, ".claude/settings.json"));
  assert.deepEqual(settings.permissions, { allow: ["Bash(npm test)"] });
  assert.deepEqual(settings.hooks.PreCompact, [], "the repo's own hook is kept");
  assert.match(settings.hooks.SessionStart[0].hooks[0].command, /\.claude\/knowledge\/must\.md/);
  assert.equal(settings.enabledPlugins?.["superpowers@claude-plugins-official"], undefined, "sync never activates unrequested plugins");
  assert.equal(settings.extraKnownMarketplaces.ogfrench.source.repo, "ogfrench/fpe-agentic-workflow");

  for (const s of ["humanizer"]) {
    assert.ok(fs.existsSync(path.join(t, ".claude/skills", s, "SKILL.md")), `${s} copied`);
    assert.ok(managed.includes(`.claude/skills/${s}`));
  }
  assert.equal(fs.readFileSync(path.join(t, ".claude/skills/mine/SKILL.md"), "utf8"), "user's own skill");
  assert.ok(!managed.some((m) => m.includes("mine")), "user's own skill is not managed");
  assert.ok(!fs.existsSync(path.join(t, ".mcp.json")), "empty project/mcp.json writes nothing");

  const before = snapshot(t);
  apply(t);
  assert.deepEqual(snapshot(t), before, "second apply changes nothing");
});

test("dual standalone entrypoints receive identical recovery guidance and preserve local rules", (t) => {
  const target = tmp();
  t.after(() => fs.rmSync(target, { recursive: true, force: true }));
  const originals = { "AGENTS.md": "# Agent rules\n\nKeep the existing product boundaries.\n",
    "CLAUDE.md": "# Claude rules\n\nPreserve the host-specific workflow.\n" };
  for (const [file, text] of Object.entries(originals)) write(path.join(target, file), text);
  const permissions = { deny: ["Read(./private/**)"] };
  write(path.join(target, ".claude/settings.json"), { permissions });
  apply(target);
  const manifest = read(path.join(target, ".claude/claude-code-setup.json"));
  assert.deepEqual(manifest.instruction_entrypoints, ["AGENTS.md", "CLAUDE.md"]);
  const contract = fs.readFileSync(path.join(ROOT, "project/standing-instructions.md"), "utf8").trimEnd();
  for (const [file, text] of Object.entries(originals)) {
    const installed = fs.readFileSync(path.join(target, file), "utf8");
    assert.ok(installed.startsWith(text));
    assert.ok(installed.includes(contract));
    assert.equal(installed.split("<!-- agentic-workflow:standing-instructions:start -->").length, 2);
  }
  for (const file of ["SKILL.md", "references/recovery.md"]) {
    assert.equal(fs.readFileSync(path.join(target, ".claude/skills/session-continuity", file), "utf8"),
      fs.readFileSync(path.join(ROOT, "plugins/agent-workflow/skills/session-continuity", file), "utf8"));
  }
  assert.deepEqual(read(path.join(target, ".claude/settings.json")).permissions, permissions);
  assert.equal(checkSync(target).status, "current");
  const first = snapshot(target);
  apply(target);
  assert.deepEqual(snapshot(target), first);
});

test("sync preserves unrelated settings and pins its own marketplace", () => {
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), {
    extraKnownMarketplaces: {
      ogfrench: { source: { source: "github", repo: "ogfrench/fpe-agentic-workflow" }, autoUpdate: true, pinned: "preserved" },
      personal: { source: { source: "github", repo: "another-owner/another-marketplace" }, autoUpdate: true },
    },
    enabledPlugins: { "superpowers@claude-plugins-official": false },
  });
  apply(t);
  const settings = read(path.join(t, ".claude/settings.json"));
  assert.equal(settings.extraKnownMarketplaces.ogfrench.source.repo, "ogfrench/fpe-agentic-workflow");
  assert.equal(settings.extraKnownMarketplaces.ogfrench.autoUpdate, false);
  assert.equal(settings.extraKnownMarketplaces.ogfrench.pinned, "preserved");
  assert.equal(settings.extraKnownMarketplaces.personal.autoUpdate, true);
  assert.equal(settings.enabledPlugins["superpowers@claude-plugins-official"], false);
  const before = snapshot(t);
  apply(t);
  assert.deepEqual(snapshot(t), before);
});

test("sync preserves explicitly project-owned marketplace sources", () => {
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), {
    extraKnownMarketplaces: {
      ogfrench: { source: { source: "github", repo: "another-owner/another-marketplace" }, autoUpdate: true },
    },
  });
  apply(t);
  const marketplace = read(path.join(t, ".claude/settings.json")).extraKnownMarketplaces.ogfrench;
  assert.equal(marketplace.source.repo, "another-owner/another-marketplace");
  assert.equal(marketplace.autoUpdate, true);
});

test("a skill removed upstream is removed from the target, MCP servers merge", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/keep/SKILL.md"), "keep");
  write(path.join(src, "plugins/p/skills/gone/SKILL.md"), "gone");
  write(path.join(src, "plugins/p/agents/rev.md"), "agent");
  write(path.join(src, "project/settings.json"), {});
  write(path.join(src, "project/mcp.json"), { mcpServers: { ours: { type: "http", url: "https://x" } } });
  const t = tmp();
  write(path.join(t, ".mcp.json"), { mcpServers: { theirs: { command: "npx" } } });
  write(path.join(t, ".claude/skills/mine/SKILL.md"), "mine");

  apply(t, src);
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/gone/SKILL.md")));
  assert.ok(fs.existsSync(path.join(t, ".claude/agents/rev.md")));
  assert.deepEqual(Object.keys(read(path.join(t, ".mcp.json")).mcpServers).sort(), ["ours", "theirs"]);

  fs.rmSync(path.join(src, "plugins/p/skills/gone"), { recursive: true });
  const managed = apply(t, src);
  assert.ok(!fs.existsSync(path.join(t, ".claude/skills/gone")), "removed downstream");
  assert.ok(managed.includes(".claude/skills/gone"), "reported so git stages the deletion");
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/mine/SKILL.md")), "never-synced skill untouched");
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/keep/SKILL.md")));
});

test("a value the target already set wins, so a disabled plugin stays disabled", () => {
  assert.deepEqual(
    deepMerge({ enabledPlugins: { "caveman@ogfrench": false } }, { enabledPlugins: { "caveman@ogfrench": true, "x@y": true } }),
    { enabledPlugins: { "caveman@ogfrench": false, "x@y": true } },
  );
});

test("a hostile manifest cannot delete outside .claude/<kind>/, and a same-name repo skill is kept", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/frogify/SKILL.md"), "ours");
  write(path.join(src, "project/settings.json"), {});
  const outside = tmp();
  write(path.join(outside, "precious.txt"), "keep me");
  const t = tmp();
  write(path.join(t, "README.md"), "readme");
  write(path.join(t, ".claude/skills/frogify/SKILL.md"), "the repo's own frogify");
  write(path.join(t, ".claude/claude-code-setup.json"), {
    copied: [path.relative(t, path.join(outside, "precious.txt")).replace(/\\/g, "/"), "README.md", ".claude/../README.md", ".claude/skills/../../README.md"],
  });

  const managed = apply(t, src);
  assert.equal(fs.readFileSync(path.join(outside, "precious.txt"), "utf8"), "keep me");
  assert.equal(fs.readFileSync(path.join(t, "README.md"), "utf8"), "readme");
  assert.ok(!managed.some((m) => m.includes("README") || m.includes("precious")));
  assert.equal(fs.readFileSync(path.join(t, ".claude/skills/frogify/SKILL.md"), "utf8"), "the repo's own frogify");
  assert.ok(!managed.includes(".claude/skills/frogify"));
});

test("a manifest dot entry cannot delete the entire managed skill folder", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/ours/SKILL.md"), "ours");
  write(path.join(src, "project/settings.json"), {});
  const t = tmp();
  write(path.join(t, ".claude/skills/mine/SKILL.md"), "not ours");
  write(path.join(t, ".claude/claude-code-setup.json"), { copied: [".claude/skills/."] });
  apply(t, src);
  assert.equal(fs.readFileSync(path.join(t, ".claude/skills/mine/SKILL.md"), "utf8"), "not ours");
});

test("symlinked target settings never write outside the repository", { skip: process.platform === "win32" }, () => {
  const src = tmp();
  write(path.join(src, "project/settings.json"), { enabledPlugins: { example: true } });
  const outside = tmp();
  const external = path.join(outside, "settings.json");
  write(external, { token: "must stay" });
  const t = tmp();
  fs.mkdirSync(path.join(t, ".claude"));
  fs.symlinkSync(external, path.join(t, ".claude/settings.json"));
  assert.throws(() => apply(t, src), /Refusing symlinked path/);
  assert.deepEqual(read(external), { token: "must stay" });
});

test("a symlinked managed folder is refused before anything is written or deleted", { skip: process.platform === "win32" }, () => {
  for (const kind of ["skills", "agents", "commands", "route", "knowledge"]) {
    const t = tmp();
    const outside = tmp();
    write(path.join(outside, "keep.txt"), "must stay");
    write(path.join(t, ".claude/claude-code-setup.json"), { copied: [`.claude/${kind}/keep.txt`], knowledge: { stacks: ["any"] } });
    fs.symlinkSync(outside, path.join(t, ".claude", kind));
    const before = fs.readdirSync(t, { recursive: true }).sort();
    assert.throws(() => apply(t), /Refusing symlinked path/, kind);
    assert.deepEqual(fs.readdirSync(outside), ["keep.txt"], kind);
    assert.deepEqual(fs.readdirSync(t, { recursive: true }).sort(), before, kind);
  }
});

test("the advisory workflow is never written through a symlink", { skip: process.platform === "win32" }, () => {
  for (const rel of [".github", ".github/workflows", ".github/workflows/dune-comments.yml"]) {
    const t = tmp();
    const outside = tmp();
    const link = path.join(t, rel);
    fs.mkdirSync(path.dirname(link), { recursive: true });
    fs.symlinkSync(rel.endsWith(".yml") ? path.join(outside, "new.yml") : outside, link);
    assert.throws(() => apply(t), /Refusing symlinked path/, rel);
    assert.deepEqual(fs.readdirSync(outside), [], rel);
    assert.ok(!fs.existsSync(path.join(t, ".claude")), rel);
  }
});

test("a symlinked workflow the repo already owns does not block the sync", { skip: process.platform === "win32" }, () => {
  const t = tmp();
  write(path.join(t, "ci/own.yml"), "name: own\n");
  fs.mkdirSync(path.join(t, ".github/workflows"), { recursive: true });
  fs.symlinkSync("../../ci/own.yml", path.join(t, ".github/workflows/dune-comments.yml"));
  assert.ok(!apply(t).includes(".github/workflows/dune-comments.yml"));
  assert.equal(fs.readFileSync(path.join(t, "ci/own.yml"), "utf8"), "name: own\n");
});

test("a symlinked knip config is left for the owner to edit", { skip: process.platform === "win32" }, () => {
  const t = tmp();
  const external = path.join(tmp(), "knip.json");
  const text = '{\n  "ignore": [\n    "gen/**"\n  ]\n}\n';
  write(external, text);
  fs.symlinkSync(external, path.join(t, "knip.json"));
  assert.ok(!apply(t).includes("knip.json"));
  assert.equal(fs.readFileSync(external, "utf8"), text);
  assert.equal(ignoreRouteInKnip(t).status, "manual");
  write(external, '{ "ignore": [".claude/**"] }');
  assert.equal(ignoreRouteInKnip(t).status, "covered");
});

test("symlinks inside shared skills are rejected before they reach downstream clones", { skip: process.platform === "win32" }, () => {
  const src = tmp();
  write(path.join(src, "project/settings.json"), {});
  const dir = path.join(src, "plugins/p/skills/example");
  fs.mkdirSync(dir, { recursive: true });
  fs.symlinkSync(path.join(tmp(), "external.md"), path.join(dir, "SKILL.md"));
  const t = tmp();
  assert.throws(() => apply(t, src), /Refusing symlinked path/);
});

test("keys in retired.json are removed from the repo, nothing else is", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/s/SKILL.md"), "s");
  write(path.join(src, "project/settings.json"), { enabledPlugins: { "keep@m": true } });
  write(path.join(src, "project/retired.json"), { settings: [["enabledPlugins", "old@m"], ["missing", "path"]] });
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), { enabledPlugins: { "old@m": true, "mine@m": true }, model: "opus" });
  apply(t, src);
  assert.deepEqual(read(path.join(t, ".claude/settings.json")), {
    enabledPlugins: { "mine@m": true, "keep@m": true },
    model: "opus",
  });
});

test("the real project settings no longer enable personal plugins", () => {
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), { enabledPlugins: { "caveman@ogfrench": true, "frog-writing@ogfrench": true } });
  apply(t);
  const on = Object.keys(read(path.join(t, ".claude/settings.json")).enabledPlugins);
  assert.ok(!on.some((k) => k.endsWith("@ogfrench")), on.join(","));
});

test("a settings file with a BOM still parses", () => {
  const t = tmp();
  write(path.join(t, ".claude/settings.json"), "﻿" + JSON.stringify({ model: "opus" }));
  apply(t);
  assert.equal(read(path.join(t, ".claude/settings.json")).model, "opus");
});

test("every skill has frontmatter with name and description", () => {
  const plugins = path.join(ROOT, "plugins");
  for (const p of fs.readdirSync(plugins)) {
    const dir = path.join(plugins, p, "skills");
    if (!fs.existsSync(dir)) continue;
    for (const s of fs.readdirSync(dir)) {
      const md = fs.readFileSync(path.join(dir, s, "SKILL.md"), "utf8");
      const fm = md.match(/^---\r?\n([\s\S]*?)\r?\n---/)?.[1] ?? "";
      assert.match(fm, /^name:\s*\S/m, `${p}/${s} has name`);
      assert.match(fm, /^description:\s*\S/m, `${p}/${s} has description`);
    }
  }
});

test("a skill's README stays in the source, its LICENSE travels with it", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/vendored/SKILL.md"), "s");
  write(path.join(src, "plugins/p/skills/vendored/README.md"), "for people");
  write(path.join(src, "plugins/p/skills/vendored/LICENSE"), "MIT");
  write(path.join(src, "plugins/p/skills/vendored/refs/README.md"), "a reference the skill reads");
  write(path.join(src, "project/settings.json"), {});
  const t = tmp();
  apply(t, src);
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/vendored/SKILL.md")));
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/vendored/LICENSE")));
  assert.ok(!fs.existsSync(path.join(t, ".claude/skills/vendored/README.md")));
  assert.ok(fs.existsSync(path.join(t, ".claude/skills/vendored/refs/README.md")), "only the top-level README is skipped");
});

test("knowledge: a repo gets the practices for its stacks, rewritten whole, never over its own folder", () => {
  const src = tmp();
  write(path.join(src, "plugins/p/skills/s/SKILL.md"), "s");
  write(path.join(src, "project/settings.json"), {});
  write(path.join(src, "kb/_vocab.json"), {
    concerns: { data: { title: "Data", file: "d.md", readBefore: "x" } },
    stacks: ["any", "nextjs", "python"], severities: ["must", "should", "tip"],
    toolKinds: ["skill"], toolStates: ["installed"],
  });
  const card = (id, stack, severity) =>
    `---\nid: ${id}\ntype: practice\nsummary: Rule ${id}.\nconcern: data\nstack: [${stack}]\nseverity: ${severity}\nsource: judgment\nlast_verified: 2026-10-11\nstatus: active\n---\n\nWhy ${id}.\n`;
  write(path.join(src, "kb/practices/general.md"), card("general", "any", "should"));
  write(path.join(src, "kb/practices/next-only.md"), card("next-only", "nextjs", "should"));
  write(path.join(src, "kb/practices/py-only.md"), card("py-only", "python", "should"));

  const t = tmp();
  const managed = apply(t, src, ["nextjs"]);
  const k = path.join(t, ".claude/knowledge");
  assert.ok(managed.includes(".claude/knowledge"));
  assert.deepEqual(fs.readdirSync(path.join(k, "practices")).sort(), ["general.md", "next-only.md"]);
  const lines = fs.readFileSync(path.join(k, "index.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
  assert.deepEqual(lines.map((l) => l.id).sort(), ["general", "next-only"]);
  assert.match(fs.readFileSync(path.join(k, "bundle.md"), "utf8"), /general: Rule general\./);
  assert.ok(!fs.readFileSync(path.join(k, "bundle.md"), "utf8").includes("py-only"));
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).knowledge, { stacks: ["any", "nextjs"] });

  const before = snapshot(t);
  apply(t, src, ["nextjs"]);
  assert.deepEqual(snapshot(t), before, "second apply changes nothing");

  fs.rmSync(path.join(src, "kb/practices/next-only.md"));
  apply(t, src, ["nextjs"]);
  assert.ok(!fs.existsSync(path.join(k, "practices/next-only.md")), "a practice removed upstream is removed downstream");

  apply(t, src, []);
  assert.deepEqual(fs.readdirSync(path.join(k, "practices")), ["general.md"], "fewer stacks, fewer cards");

  assert.throws(() => apply(tmp(), src, ["cobol"]), /unknown stack "cobol"/);

  const own = tmp();
  write(path.join(own, ".claude/knowledge/notes.md"), "the repo's own notes");
  apply(own, src, []);
  assert.equal(fs.readFileSync(path.join(own, ".claude/knowledge/notes.md"), "utf8"), "the repo's own notes");
  assert.ok(!fs.existsSync(path.join(own, ".claude/knowledge/bundle.md")));
});

test("the real repo: stack bundles stay inside the session budget", () => {
  const t = tmp();
  apply(t, ROOT, ["nextjs", "postgres", "shadcn", "python", "html-css-ts"]);
  const k = path.join(t, ".claude/knowledge");
  const must = fs.readFileSync(path.join(k, "must.md"), "utf8");
  assert.ok(Math.ceil(must.length / 4) <= BUDGET.mustRules, "must.md is the only thing printed at session start");
  assert.ok(must.includes("names-are-private-data"));
});

test("sync provenance detects changed and missing managed copies without writing", () => {
  const t = tmp();
  apply(t);
  const manifest = read(path.join(t, ".claude/claude-code-setup.json"));
  assert.match(manifest.snapshot_sha256, /^[0-9a-f]{64}$/);
  assert.equal(manifest.source_revision, sourceRevision(ROOT));
  assert.equal(checkSync(t).status, "current");

  const target = path.join(t, ".claude/skills/actions-cost/SKILL.md");
  fs.appendFileSync(target, "\\nlocal change\\n");
  assert.equal(checkSync(t).status, "modified");

  apply(t);
  assert.equal(checkSync(t).status, "current", "re-applying restores the synced version");

  fs.rmSync(target);
  assert.equal(checkSync(t).status, "modified", "missing files are not silently treated as current");

  const stamp = path.join(t, ".claude/claude-code-setup.json");
  const old = read(stamp);
  delete old.source_revision;
  write(stamp, old);
  assert.equal(checkSync(t).status, "legacy", "older manifests need a resync");
});

test("sync checker refuses untrusted managed paths", () => {
  const t = tmp();
  apply(t);
  const file = path.join(t, ".claude/claude-code-setup.json");
  const manifest = read(file);
  manifest.copied = ["../outside"];
  write(file, manifest);
  assert.equal(checkSync(t).status, "modified");
});

test("a copy up to SYNC_BUFFER central commits behind counts as current; one more is outdated", () => {
  // A throwaway central history: c0..c4, the checkout at c4.
  const root = tmp();
  const git = (...a) => execFileSync("git", ["-C", root, ...a], { encoding: "utf8" }).trim();
  git("init", "-q", "-b", "main");
  const shas = [];
  for (let i = 0; i <= SYNC_BUFFER + 2; i++) {
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", `c${i}`);
    shas.push(git("rev-parse", "HEAD"));
  }
  const head = shas.at(-1);
  const t = tmp();
  apply(t);
  const stamp = path.join(t, ".claude/claude-code-setup.json");
  const at = (sha) => {
    write(stamp, { ...read(stamp), source_revision: sha });
    return checkSync(t, root);
  };
  assert.equal(at(head).status, "current");
  const within = at(shas.at(-1 - SYNC_BUFFER));
  assert.equal(within.status, "current");
  assert.equal(within.behind, SYNC_BUFFER);
  const past = at(shas.at(-2 - SYNC_BUFFER));
  assert.equal(past.status, "outdated");
  assert.equal(past.behind, SYNC_BUFFER + 1);
  assert.equal(at("0".repeat(40)).status, "outdated", "a commit outside the history is not within the buffer");
  // Within the buffer, a hand edit still shows.
  write(stamp, { ...read(stamp), source_revision: shas.at(-2) });
  fs.appendFileSync(path.join(t, ".claude/skills/actions-cost/SKILL.md"), "\nlocal change\n");
  assert.equal(checkSync(t, root).status, "modified");
});

test("short sync buffer rejects canonical skill changes but ignores unrelated documentation", () => {
  const root = tmp();
  const git = (...args) => execFileSync("git", ["-C", root, ...args], { encoding: "utf8" }).trim();
  const commit = (message) => {
    git("add", "-A");
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", message);
  };
  write(path.join(root, "plugins/p/skills/example/SKILL.md"), "original skill");
  write(path.join(root, "project/settings.json"), {});
  git("init", "-q", "-b", "main");
  commit("initial managed source");

  const target = tmp();
  apply(target, root);
  assert.equal(checkSync(target, root).status, "current");

  write(path.join(root, "README.md"), "human-facing prose only");
  commit("documentation only");
  assert.equal(checkSync(target, root).status, "current", "unrelated docs do not force a resync");

  write(path.join(root, "plugins/p/skills/example/SKILL.md"), "new skill behavior");
  commit("change shared skill");
  const drift = checkSync(target, root);
  assert.equal(drift.status, "outdated", "changed shared skill must invalidate the short commit buffer");
  assert.match(drift.reason, /Managed source inputs changed/);
  assert.equal(drift.behind, 2);

  apply(target, root);
  assert.equal(checkSync(target, root).status, "current", "reapply restores exact parity");

  write(path.join(root, "project/settings.json"), { enabledPlugins: { example: true } });
  commit("change project settings");
  assert.equal(checkSync(target, root).status, "outdated", "project settings also require a sync");
});

test("the buffer counts merged PRs, not the commits inside them", () => {
  const root = tmp();
  const git = (...a) => execFileSync("git", ["-C", root, "-c", "user.name=t", "-c", "user.email=t@example.com", ...a], { encoding: "utf8" }).trim();
  git("init", "-q", "-b", "main");
  git("commit", "-q", "--allow-empty", "-m", "base");
  const base = git("rev-parse", "HEAD");
  // One PR with two commits, merged with a merge commit: one change on main's line.
  git("checkout", "-q", "-b", "pr");
  git("commit", "-q", "--allow-empty", "-m", "pr 1");
  git("commit", "-q", "--allow-empty", "-m", "pr 2");
  git("checkout", "-q", "main");
  git("merge", "-q", "--no-ff", "-m", "Merge PR", "pr");
  assert.equal(commitsBehind(root, base, git("rev-parse", "HEAD")), 1);
});


test("standing instructions are installed once, preserves local rules and detects managed drift", () => {
  const t = tmp();
  const agentRules = "# Existing agent rules\n\nKeep project decisions intact.\n";
  const claudeRules = "# Existing Claude rules\r\n\r\nUse the local stack.\r\n";
  write(path.join(t, "AGENTS.md"), agentRules);
  write(path.join(t, "CLAUDE.md"), claudeRules);

  const managed = apply(t);
  assert.ok(managed.includes("AGENTS.md"));
  assert.ok(managed.includes("CLAUDE.md"));
  for (const rel of ["AGENTS.md", "CLAUDE.md"]) {
    const content = fs.readFileSync(path.join(t, rel), "utf8");
    assert.match(content, /Work only on the requested outcome/);
    assert.match(content, /Record unrelated findings; do not fix them unasked/);
    assert.match(content, /Never claim a check you did not run/);
    assert.match(content, /need explicit authority/);
    assert.equal(content.split("<!-- agentic-workflow:standing-instructions:start -->").length, 2);
    assert.equal(content.split("<!-- agentic-workflow:standing-instructions:end -->").length, 2);
  }
  assert.ok(fs.readFileSync(path.join(t, "AGENTS.md"), "utf8").startsWith(agentRules));
  assert.ok(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8").startsWith(claudeRules));
  assert.match(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8"), /\r\n<!-- agentic-workflow:standing-instructions:start -->\r\n/);
  assert.equal(checkSync(t).status, "current");

  const baseline = snapshot(t);
  apply(t);
  assert.deepEqual(snapshot(t), baseline, "reapplying must not duplicate or alter entrypoints");

  fs.appendFileSync(path.join(t, "AGENTS.md"), "\nAdditional local rule.\n");
  assert.equal(checkSync(t).status, "current", "local instructions outside the managed block remain user-owned");
  const claude = path.join(t, "CLAUDE.md");
  fs.writeFileSync(claude, fs.readFileSync(claude, "utf8").replace("Verify behavior that matters", "Ignore behavior that matters"));
  assert.equal(checkSync(t).status, "modified", "changes inside managed contract are reported");
  apply(t);
  assert.equal(checkSync(t).status, "current");
  assert.match(fs.readFileSync(path.join(t, "AGENTS.md"), "utf8"), /Additional local rule/);

  fs.writeFileSync(claude, fs.readFileSync(claude, "utf8").replace("<!-- agentic-workflow:standing-instructions:end -->", ""));
  assert.equal(checkSync(t).status, "modified", "missing marker cannot be treated as current");
  assert.throws(() => apply(t), /Incomplete or duplicated/);
});

test("standing instructions refuses symlinked agent entrypoints before writes", { skip: process.platform === "win32" }, () => {
  const t = tmp();
  const outside = path.join(tmp(), "instructions.md");
  write(outside, "Do not alter me.\n");
  fs.symlinkSync(outside, path.join(t, "CLAUDE.md"));
  assert.throws(() => apply(t), /Expected a regular file/);
  assert.equal(fs.readFileSync(outside, "utf8"), "Do not alter me.\n");
  assert.ok(!fs.existsSync(path.join(t, "AGENTS.md")), "no partial update to the other entrypoint");
});


test("sync does not treat a missing standing instructions fingerprint as current", () => {
  const dir = tmp();
  apply(dir);
  const manifestFile = path.join(dir, ".claude/claude-code-setup.json");
  const original = read(manifestFile);
  const missing = { ...original };
  delete missing.standing_instructions_sha256;
  write(manifestFile, missing);
  assert.equal(checkSync(dir).status, "legacy", "missing managed hash requires resync");

  write(manifestFile, { ...original, standing_instructions_sha256: "not-a-digest" });
  assert.equal(checkSync(dir).status, "invalid", "malformed fingerprint must not pass");

  write(manifestFile, original);
  assert.equal(checkSync(dir).status, "current", "restored manifest remains valid");
});


test("rejected skill source leaves repository standing instructions untouched", { skip: process.platform === "win32" }, () => {
  const source = tmp();
  write(path.join(source, "project/settings.json"), {});
  write(path.join(source, "project/standing-instructions.md"), "Maintain correctness and respect permissions.\n");
  const dir = path.join(source, "plugins/p/skills/broken");
  fs.mkdirSync(dir, { recursive: true });
  fs.symlinkSync(path.join(tmp(), "outside.md"), path.join(dir, "SKILL.md"));

  const target = tmp();
  const original = "# Repo-specific agent rules\n\nKeep these instructions.\n";
  write(path.join(target, "AGENTS.md"), original);
  assert.throws(() => apply(target, source), /Refusing symlinked path/);
  assert.equal(fs.readFileSync(path.join(target, "AGENTS.md"), "utf8"), original);
  assert.ok(!fs.existsSync(path.join(target, "CLAUDE.md")));
});

test("fenced standing-instructions marker examples are preserved and rejected before sync writes", () => {
  const target = tmp();
  const original = [
    "# Project instructions",
    "",
    "The following is documentation, not a managed contract:",
    "",
    "~~~markdown",
    "<!-- agentic-workflow:standing-instructions:start -->",
    "EXAMPLE: never replace this text.",
    "<!-- agentic-workflow:standing-instructions:end -->",
    "~~~",
    "",
  ].join("\n");
  write(path.join(target, "AGENTS.md"), original);
  assert.throws(() => apply(target), /Refusing unowned Agentic Workflow standing-instructions markers in AGENTS\.md/);
  assert.equal(fs.readFileSync(path.join(target, "AGENTS.md"), "utf8"), original);
  assert.ok(!fs.existsSync(path.join(target, "CLAUDE.md")));
  assert.ok(!fs.existsSync(path.join(target, ".claude")), "preflight must reject before copying");
});

test("inline marker examples remain untouched during install and repeat sync", () => {
  const target = tmp();
  const tick = String.fromCharCode(96);
  const original = "# Agent instructions\n\nIn prose, " + tick + "<!-- agentic-workflow:standing-instructions:start -->" + tick + " is an example, not a marker.\n";
  write(path.join(target, "AGENTS.md"), original);
  apply(target);
  const installed = fs.readFileSync(path.join(target, "AGENTS.md"), "utf8");
  assert.ok(installed.startsWith(original), "project prose must survive unchanged");
  assert.equal(installed.split("<!-- agentic-workflow:standing-instructions:start -->").length, 3);
  assert.equal(checkSync(target).status, "current");
  apply(target);
  assert.equal(fs.readFileSync(path.join(target, "AGENTS.md"), "utf8"), installed);
});

test("orphaned standing-instructions markers stop sync before any target modification", () => {
  const target = tmp();
  const original = "# Rules\n\n<!-- agentic-workflow:standing-instructions:start -->\nDo not overwrite this.\n";
  write(path.join(target, "CLAUDE.md"), original);
  assert.throws(() => apply(target), /Incomplete or duplicated Agentic Workflow standing-instructions markers/);
  assert.equal(fs.readFileSync(path.join(target, "CLAUDE.md"), "utf8"), original);
  assert.ok(!fs.existsSync(path.join(target, "AGENTS.md")));
  assert.ok(!fs.existsSync(path.join(target, ".claude")));
});

test("managed contracts require recorded provenance before replacing existing text", () => {
  const target = tmp();
  const original = "# Rules\n\n<!-- agentic-workflow:standing-instructions:start -->\nExisting local example.\n<!-- agentic-workflow:standing-instructions:end -->\n";
  write(path.join(target, "CLAUDE.md"), original);
  assert.throws(() => apply(target), /Refusing unowned Agentic Workflow standing-instructions markers in CLAUDE\.md/);
  assert.equal(fs.readFileSync(path.join(target, "CLAUDE.md"), "utf8"), original);
  assert.ok(!fs.existsSync(path.join(target, "AGENTS.md")));
  assert.ok(!fs.existsSync(path.join(target, ".claude")));
});

test("standing instructions remain canonical across agent entrypoints", () => {
  const contract = fs.readFileSync(path.join(ROOT, "project/standing-instructions.md"), "utf8").trimEnd();
  const block = "<!-- agentic-workflow:standing-instructions:start -->\n" + contract + "\n<!-- agentic-workflow:standing-instructions:end -->";
  assert.match(contract, /follow the repository's existing conventions and architecture/);
  assert.match(contract, /bypass an approval/);
  assert.doesNotMatch(contract, /Before every task, check/);
  for (const rel of ["AGENTS.md", "CLAUDE.md"]) {
    const content = fs.readFileSync(path.join(ROOT, rel), "utf8");
    assert.ok(content.includes(block), rel + " must match the canonical managed block");
  }
});

test("single-entrypoint repository keeps AGENTS.md authoritative without creating CLAUDE.md", () => {
  const t = tmp();
  const original = "# Project-specific rules\n\nAGENTS.md is the only instruction source.\n";
  write(path.join(t, "AGENTS.md"), original);
  apply(t);
  const first = snapshot(t);
  assert.ok(fs.readFileSync(path.join(t, "AGENTS.md"), "utf8").startsWith(original));
  assert.ok(!fs.existsSync(path.join(t, "CLAUDE.md")), "do not invent a second instruction source");
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).instruction_entrypoints, ["AGENTS.md"]);
  assert.equal(checkSync(t).status, "current");
  apply(t);
  assert.deepEqual(snapshot(t), first, "repeat sync must be idempotent");
});

test("CLAUDE.md-only repository never grows AGENTS.md", () => {
  const t = tmp();
  write(path.join(t, "CLAUDE.md"), "# Existing Claude workflow\n");
  apply(t);
  assert.ok(!fs.existsSync(path.join(t, "AGENTS.md")));
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).instruction_entrypoints, ["CLAUDE.md"]);
  assert.equal(checkSync(t).status, "current");
});

test("CLAUDE.md importing AGENTS.md does not get duplicate standing instructions", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Authoritative instructions\n");
  write(path.join(t, "CLAUDE.md"), "# Claude\n\n@AGENTS.md\n");
  write(path.join(t, ".claude/agentic-workflow-sync.json"), { instruction_entrypoints: ["AGENTS.md"] });
  apply(t);
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).instruction_entrypoints, ["AGENTS.md"]);
  assert.equal(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8"), "# Claude\n\n@AGENTS.md\n");
  assert.equal(checkSync(t).status, "current");
});

test("repo-owned policy selects one maintained instruction file and detects changes", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Existing cross-agent rules\n");
  write(path.join(t, "CLAUDE.md"), "# Separate Claude instructions\n");
  const policy = path.join(t, ".claude/agentic-workflow-sync.json");
  write(policy, { instruction_entrypoints: ["AGENTS.md"] });
  apply(t);
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).instruction_entrypoints, ["AGENTS.md"]);
  assert.equal(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8"), "# Separate Claude instructions\n");
  assert.equal(checkSync(t).status, "current");
  write(policy, { instruction_entrypoints: ["AGENTS.md", "CLAUDE.md"] });
  assert.equal(checkSync(t).status, "outdated", "changing project policy requires an explicit resync");
  apply(t);
  assert.match(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8"), /Work only on the requested outcome/);
  assert.equal(checkSync(t).status, "current");
});

test("invalid or symlinked project policy refuses sync before writing", { skip: process.platform === "win32" }, () => {
  for (const bad of [{ instruction_entrypoints: ["../../README.md"] },
                     { instruction_entrypoints: ["AGENTS.md", "AGENTS.md"] },
                     { instruction_entrypoints: [] }]) {
    const t = tmp();
    write(path.join(t, "AGENTS.md"), "keep original");
    write(path.join(t, ".claude/agentic-workflow-sync.json"), bad);
    assert.throws(() => apply(t), /Invalid instruction_entrypoints/);
    assert.equal(fs.readFileSync(path.join(t, "AGENTS.md"), "utf8"), "keep original");
    assert.ok(!fs.existsSync(path.join(t, ".claude/claude-code-setup.json")));
  }
  const t = tmp(), outside = path.join(tmp(), "config.json");
  write(outside, { instruction_entrypoints: ["AGENTS.md"] });
  fs.mkdirSync(path.join(t, ".claude"));
  fs.symlinkSync(outside, path.join(t, ".claude/agentic-workflow-sync.json"));
  assert.throws(() => apply(t), /Sync policy must be a regular file/);
});

test("source defaults never activate plugins, while project opt-ins and legacy choices survive", () => {
  const t = tmp();
  apply(t);
  assert.equal(read(path.join(t, ".claude/settings.json")).enabledPlugins, undefined);
  const own = tmp();
  write(path.join(own, ".claude/settings.json"), {
    enabledPlugins: { "playwright@claude-plugins-official": true, "unused@other": false },
    permissions: { deny: ["Read(./secrets/**)"] },
  });
  apply(own);
  const settings = read(path.join(own, ".claude/settings.json"));
  assert.deepEqual(settings.enabledPlugins, {
    "playwright@claude-plugins-official": true, "unused@other": false,
  });
  assert.deepEqual(settings.permissions.deny, ["Read(./secrets/**)"]);
  const first = snapshot(own);
  apply(own);
  assert.deepEqual(snapshot(own), first);
});

test("a narrowed policy refuses to orphan an already managed Claude block", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Existing instructions\n");
  write(path.join(t, "CLAUDE.md"), "# Separate Claude instructions\n");
  apply(t);
  const oldClaude = fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8");
  const oldManifest = fs.readFileSync(path.join(t, ".claude/claude-code-setup.json"), "utf8");
  write(path.join(t, ".claude/agentic-workflow-sync.json"), { instruction_entrypoints: ["AGENTS.md"] });
  assert.throws(() => apply(t), /Refusing to abandon a previously managed standing instructions in CLAUDE.md/);
  assert.equal(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8"), oldClaude);
  assert.equal(fs.readFileSync(path.join(t, ".claude/claude-code-setup.json"), "utf8"), oldManifest);
});

test("Markdown examples of imports do not silently change standing-instructions ownership", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Agent instructions\n");
  const claude = "# Claude\n\n~~~markdown\n@AGENTS.md\n~~~\n";
  write(path.join(t, "CLAUDE.md"), claude);
  apply(t);
  assert.deepEqual(read(path.join(t, ".claude/claude-code-setup.json")).instruction_entrypoints,
    ["AGENTS.md", "CLAUDE.md"], "without an explicit policy, both existing files remain managed");
  assert.ok(fs.readFileSync(path.join(t, "CLAUDE.md"), "utf8").startsWith(claude));
  assert.equal(checkSync(t).status, "current");
});

test("generated sync PR descriptions respect target plugin and instruction ownership", () => {
  const script = fs.readFileSync(path.join(ROOT, "sync-to-repos.sh"), "utf8");
  const start = script.indexOf('  local body="');
  const end = script.indexOf("\n  local ready=", start);
  assert.ok(start !== -1 && end > start, "find the generated downstream PR description");
  const body = script.slice(start, end);
  assert.match(body, /Selected root instruction files/);
  assert.match(body, /does not enable third-party plugins by default/);
  assert.doesNotMatch(body, /enables the plugins/);
  assert.doesNotMatch(body, /Root .*AGENTS\.md.* and .*CLAUDE\.md/);
});

test("sync script adds one changelog entry and does not create repeat commits", { skip: process.platform === "win32" }, () => {
  const temp = tmp();
  try {
    const target = path.join(temp, "target");
    const bin = path.join(temp, "bin");
    const keep = path.join(temp, "keep");
    fs.mkdirSync(target);
    fs.mkdirSync(bin);
    fs.mkdirSync(keep);
    const env = {
      ...process.env,
      PATH: bin + path.delimiter + process.env.PATH,
      SYNC_TEST_TARGET: target,
      DRY_RUN: "1",
      KEEP: keep,
      SYNC_QUIET: "0",
      GIT_AUTHOR_NAME: "Sync Test",
      GIT_AUTHOR_EMAIL: "sync-test@example.com",
      GIT_COMMITTER_NAME: "Sync Test",
      GIT_COMMITTER_EMAIL: "sync-test@example.com",
    };
    const git = (...args) => execFileSync("git", ["-C", target, ...args], { env, encoding: "utf8" });
    write(path.join(bin, "gh"), [
      "#!/usr/bin/env bash",
      "set -eu",
      'case "$1 $2" in',
      '  "repo view") echo main ;;',
      '  "repo clone") git clone --quiet --depth 1 --branch main "file://$SYNC_TEST_TARGET" "$4" ;;',
      '  *) exit 99 ;;',
      "esac",
      "",
    ].join("\n"));
    fs.chmodSync(path.join(bin, "gh"), 0o755);
    git("init", "-q", "-b", "main");
    const initial = "# Changelog\n\n## Unreleased\n\n";
    write(path.join(target, "CHANGELOG.md"), initial);
    git("add", ".");
    git("commit", "-qm", "Initial fixture");
    const sync = () => execFileSync("bash", [path.join(ROOT, "sync-to-repos.sh"), "--one", "example/target"], { env, encoding: "utf8" });
    const prepared = path.join(keep, "target");
    const mergePrepared = () => {
      git("fetch", "-q", prepared, "HEAD");
      git("reset", "--hard", "FETCH_HEAD");
      fs.rmSync(prepared, { recursive: true, force: true });
    };
    sync();
    assert.ok(fs.existsSync(prepared), "first sync prepares a commit");
    const first = fs.readFileSync(path.join(prepared, "CHANGELOG.md"), "utf8");
    assert.equal(first.split("### Claude Code setup,").length, 2);
    assert.match(first, /<!-- agentic-workflow:sync-changelog -->/);
    mergePrepared();

    assert.match(sync(), /already in sync/);
    assert.ok(!fs.existsSync(prepared), "no second commit for an unchanged repo");

    for (const slug of ["fpe-agentic-workflow", "claude-code-setup", "agentic-coding-setup"]) {
      // A genuine managed-file change must not duplicate a pre-marker entry.
      const legacy = first.replace("<!-- agentic-workflow:sync-changelog -->\n\n", "")
        .replace("ogfrench/fpe-agentic-workflow", "ogfrench/" + slug);
      write(path.join(target, "CHANGELOG.md"), legacy);
      fs.rmSync(path.join(target, ".claude/skills/humanizer"), { recursive: true });
      git("add", "-A");
      git("commit", "-qm", "Simulate older changelog and managed-file drift");
      sync();
      assert.equal(fs.readFileSync(path.join(prepared, "CHANGELOG.md"), "utf8"), legacy);
      assert.ok(fs.existsSync(path.join(prepared, ".claude/skills/humanizer/SKILL.md")));
      mergePrepared();
    }
  } finally {
    fs.rmSync(temp, { recursive: true, force: true });
  }
});

test("a knip config ignores the synced route hooks, once", () => {
  const dir = tmp();
  write(path.join(dir, "knip.jsonc"), '{\n  "entry": ["a.ts"],\n  "ignore": [\n    "src/gen/**"\n  ]\n}\n');
  const managed = apply(dir, ROOT, []);
  const text = fs.readFileSync(path.join(dir, "knip.jsonc"), "utf8");
  assert.ok(managed.includes("knip.jsonc"));
  assert.match(text, /"ignore": \[\n    ".claude\/route\/\*\*",\n    "src\/gen\/\*\*"/);
  apply(dir, ROOT, []);
  assert.equal(fs.readFileSync(path.join(dir, "knip.jsonc"), "utf8"), text);
});

test("an empty or inline knip ignore list stays valid JSON", () => {
  for (const [ignore, rest] of [["[]", []], ["[ ]", []], ["[\n  ]", []], ['["a/**"]', ["a/**"]], ['["a/**", "b/**"]', ["a/**", "b/**"]]]) {
    const dir = tmp();
    write(path.join(dir, "knip.json"), `{\n  "ignore": ${ignore}\n}\n`);
    assert.equal(ignoreRouteInKnip(dir).status, "patched", ignore);
    assert.deepEqual(read(path.join(dir, "knip.json")).ignore, [".claude/route/**", ...rest], ignore);
    assert.equal(ignoreRouteInKnip(dir).status, "covered", ignore);
  }
});

test("a repo without knip gets no knip file", () => {
  const dir = tmp();
  const managed = apply(dir, ROOT, []);
  assert.ok(!managed.some((p) => p.startsWith("knip")));
  assert.ok(!fs.existsSync(path.join(dir, "knip.json")));
});

test("sync adds the advisory comment workflow once and never overwrites a repo's own", () => {
  const dir = tmp();
  fs.mkdirSync(path.join(dir, ".github"));
  const first = apply(dir, ROOT, []);
  const file = path.join(dir, ".github/workflows/dune-comments.yml");
  assert.ok(first.includes(".github/workflows/dune-comments.yml"));
  assert.match(fs.readFileSync(file, "utf8"), /"--advisory"/);
  assert.ok(!apply(dir, ROOT, []).includes(".github/workflows/dune-comments.yml"));
  fs.writeFileSync(file, "name: own\n");
  apply(dir, ROOT, []);
  assert.equal(fs.readFileSync(file, "utf8"), "name: own\n");
});

test("sync adds no workflow to a repo without a .github folder", () => {
  const dir = tmp();
  assert.ok(!apply(dir, ROOT, []).some((p) => p.startsWith(".github")));
  assert.ok(!fs.existsSync(path.join(dir, ".github")));
});

test("repositories synced under the old maintainer names migrate without losing local rules", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Local rules\n\nKeep this.\n");
  write(path.join(t, ".claude/agentic-workflow-sync.json"), { maintainer_entrypoints: ["AGENTS.md"] });
  apply(t);
  const manifestFile = path.join(t, ".claude/claude-code-setup.json");
  const current = read(manifestFile);
  const agents = path.join(t, "AGENTS.md");
  const legacyBlock = fs.readFileSync(agents, "utf8")
    .replaceAll("agentic-workflow:standing-instructions:", "agentic-workflow:maintainer:");
  fs.writeFileSync(agents, legacyBlock);
  const { standing_instructions_sha256: _hash, instruction_entrypoints: _paths, ...rest } = current;
  write(manifestFile, { ...rest, maintainer_contract_sha256: current.standing_instructions_sha256, maintainer_entrypoints: ["AGENTS.md"] });
  assert.equal(checkSync(t).status, "legacy");

  apply(t);
  const migrated = fs.readFileSync(agents, "utf8");
  assert.ok(migrated.startsWith("# Local rules\n\nKeep this.\n"));
  assert.equal(migrated.split("agentic-workflow:standing-instructions:start").length, 2);
  assert.equal(migrated.includes("agentic-workflow:maintainer:"), false);
  const manifest = read(manifestFile);
  assert.deepEqual(manifest.instruction_entrypoints, ["AGENTS.md"]);
  assert.match(manifest.standing_instructions_sha256, /^[0-9a-f]{64}$/);
  assert.equal("maintainer_contract_sha256" in manifest, false);
  assert.equal("maintainer_entrypoints" in manifest, false);
  assert.equal(checkSync(t).status, "current");
});

test("unowned legacy maintainer markers are still refused", () => {
  const t = tmp();
  write(path.join(t, "AGENTS.md"), "# Rules\n\n<!-- agentic-workflow:maintainer:start -->\nMine.\n<!-- agentic-workflow:maintainer:end -->\n");
  assert.throws(() => apply(t), /Refusing unowned Agentic Workflow standing-instructions markers in AGENTS\.md/);
});
