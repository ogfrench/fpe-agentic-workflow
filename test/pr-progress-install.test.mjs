import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SCRIPT = fs.readFileSync(path.join(ROOT, "setup-user.sh"), "utf8");
const RULE = fs.readFileSync(path.join(ROOT, "user/rules/pr-progress.md"), "utf8");
const OWNED = "<!-- managed: fpe-agentic-workflow/pr-progress -->";

function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pr-progress-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const src = path.join(dir, "src");
  const config = path.join(dir, "config");
  const bin = path.join(dir, "bin");
  fs.mkdirSync(path.join(src, "user", "rules"), { recursive: true });
  fs.mkdirSync(bin);
  fs.writeFileSync(path.join(src, "setup-user.sh"), SCRIPT);
  fs.mkdirSync(path.join(src, "scripts"), {recursive: true});
  fs.copyFileSync(path.join(ROOT, "scripts/install-user.mjs"), path.join(src, "scripts/install-user.mjs"));
  fs.writeFileSync(path.join(src, "user", "plugins.txt"), "# mock plugins\n");
  fs.writeFileSync(path.join(src, "user", "rules", "pr-progress.md"), RULE);
  fs.writeFileSync(path.join(bin, "claude"), "#!/bin/sh\nexit 0\n", { mode: 0o755 });
  const dest = path.join(config, "rules", "pr-progress.md");
  const run = () => spawnSync("bash", [path.join(src, "setup-user.sh")], {
    encoding: "utf8",
    env: { ...process.env, CLAUDE_CONFIG_DIR: config, PATH: [bin, process.env.PATH].join(path.delimiter) },
    cwd: dir,
  });
  return { src, config, dest, dir, run };
}

test("installer deploys a user-level rule and updates only its owned copy", { skip: process.platform === "win32" }, (t) => {
  const x = fixture(t);
  const first = x.run();
  assert.equal(first.status, 0, first.stderr);
  assert.equal(fs.readFileSync(x.dest, "utf8"), RULE);
  const nextRule = RULE + "\nAdditional future rule.\n";
  fs.writeFileSync(path.join(x.src, "user", "rules", "pr-progress.md"), nextRule);
  const again = x.run();
  assert.equal(again.status, 0, again.stderr);
  assert.equal(fs.readFileSync(x.dest, "utf8"), nextRule);
});

test("installer refuses to overwrite an unrelated rule", { skip: process.platform === "win32" }, (t) => {
  const x = fixture(t);
  fs.mkdirSync(path.dirname(x.dest), { recursive: true });
  fs.writeFileSync(x.dest, "user-owned rule\n");
  const result = x.run();
  assert.equal(result.status, 1, result.stderr);
  assert.match(result.stderr, /not managed/);
  assert.equal(fs.readFileSync(x.dest, "utf8"), "user-owned rule\n");
  fs.writeFileSync(x.dest, OWNED + "\nuser changes\n");
  assert.equal(x.run().status, 1);
  assert.equal(fs.readFileSync(x.dest, "utf8"), OWNED + "\nuser changes\n");
});

test("installer refuses symlinked rule files and folders", { skip: process.platform === "win32" }, (t) => {
  const x = fixture(t);
  const outside = path.join(x.dir, "outside.md");
  fs.writeFileSync(outside, OWNED + "\nkeep me\n");
  fs.mkdirSync(path.dirname(x.dest), { recursive: true });
  fs.symlinkSync(outside, x.dest);
  const result = x.run();
  assert.equal(result.status, 1, result.stderr);
  assert.match(result.stderr, /symlink/);
  assert.equal(fs.readFileSync(outside, "utf8"), OWNED + "\nkeep me\n");
  fs.rmSync(path.dirname(x.dest), { recursive: true, force: true });
  const other = path.join(x.dir, "other-rules");
  fs.mkdirSync(other);
  fs.symlinkSync(other, path.dirname(x.dest));
  const folderResult = x.run();
  assert.equal(folderResult.status, 1, folderResult.stderr);
  assert.match(folderResult.stderr, /symlink/);
  assert.deepEqual(fs.readdirSync(other), []);
});


test("installer preflights skill ownership, symlinks and upgrades", { skip: process.platform === "win32" }, (t) => {
  const x = fixture(t), src = path.join(x.src, "user/skills/example"), skill = path.join(x.config,"skills/example");
  fs.mkdirSync(src, {recursive:true}); fs.writeFileSync(path.join(src,"SKILL.md"),"reviewed v1\n");
  fs.mkdirSync(skill, {recursive:true}); fs.writeFileSync(path.join(skill,"SKILL.md"),"unrelated skill\n");
  assert.equal(x.run().status,1); assert.equal(fs.readFileSync(path.join(skill,"SKILL.md"),"utf8"),"unrelated skill\n");
  fs.rmSync(skill,{recursive:true});
  const outside=path.join(x.dir,"outside-skills"); fs.mkdirSync(outside); fs.rmSync(path.dirname(skill),{recursive:true}); fs.symlinkSync(outside,path.dirname(skill));
  assert.equal(x.run().status,1); assert.deepEqual(fs.readdirSync(outside),[]);
  fs.unlinkSync(path.dirname(skill));
  assert.equal(x.run().status,0);
  fs.writeFileSync(path.join(src,"SKILL.md"),"reviewed v2\n"); assert.equal(x.run().status,0); assert.equal(fs.readFileSync(path.join(skill,"SKILL.md"),"utf8"),"reviewed v2\n");
  fs.writeFileSync(path.join(skill,"SKILL.md"),"local edit\n"); assert.equal(x.run().status,1); assert.equal(fs.readFileSync(path.join(skill,"SKILL.md"),"utf8"),"local edit\n");
  fs.writeFileSync(path.join(skill,"SKILL.md"),"reviewed v2\n"); fs.rmSync(src,{recursive:true}); assert.equal(x.run().status,1); assert.equal(fs.existsSync(skill),true);
  fs.mkdirSync(path.join(x.src,"project")); fs.writeFileSync(path.join(x.src,"project/retired.json"),JSON.stringify({userFiles:["skills/example"]}));
  assert.equal(x.run().status,0); assert.equal(fs.existsSync(skill),false);
});

test("installer rejects symlinked agents, sources and ownership manifest", { skip: process.platform === "win32" }, (t) => {
  const x=fixture(t), src=path.join(x.src,"plugins/workflow/agents"); fs.mkdirSync(src,{recursive:true}); fs.writeFileSync(path.join(src,"reviewer.md"),"reviewed\n");
  const outside=path.join(x.dir,"outside.md"); fs.writeFileSync(outside,"keep\n"); fs.mkdirSync(path.join(x.config,"agents"),{recursive:true}); const target=path.join(x.config,"agents/reviewer.md"); fs.symlinkSync(outside,target);
  assert.equal(x.run().status,1); assert.equal(fs.readFileSync(outside,"utf8"),"keep\n"); fs.unlinkSync(target);
  fs.unlinkSync(path.join(src,"reviewer.md")); fs.symlinkSync(outside,path.join(src,"reviewer.md")); assert.equal(x.run().status,1); fs.unlinkSync(path.join(src,"reviewer.md")); fs.writeFileSync(path.join(src,"reviewer.md"),"reviewed\n");
  fs.symlinkSync(outside,path.join(x.config,".agentic-workflow-managed.json")); assert.equal(x.run().status,1); assert.equal(fs.readFileSync(outside,"utf8"),"keep\n");
});
