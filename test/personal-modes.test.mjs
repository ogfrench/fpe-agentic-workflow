import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { spawnSync } from "node:child_process";
import { ROOT } from "../lib/kb.mjs";

const read = (rel) => fs.readFileSync(path.join(ROOT, rel), "utf8");

test("marketplace and user setup distribute only reviewed local skills", () => {
  const marketplace = JSON.parse(read(".claude-plugin/marketplace.json"));
  assert.deepEqual(marketplace.plugins.map((p) => p.source), ["./plugins/agent-workflow"]);
  assert.deepEqual(read("user/plugins.txt").split(/\r?\n/).filter((l) => l.trim() && !l.trim().startsWith("#")), []);
  const project = JSON.parse(read("project/settings.json"));
  assert.equal(project.extraKnownMarketplaces, undefined);
  assert.equal(project.enabledPlugins, undefined);
  assert.deepEqual(fs.readdirSync(path.join(ROOT, "user/skills")).sort(), ["concise-response", "minimal-change"]);
  for (const name of ["concise-response", "minimal-change"]) {
    const dir = path.join(ROOT, "user/skills", name);
    assert.deepEqual(fs.readdirSync(dir), ["SKILL.md"]);
    const skill = read("user/skills/" + name + "/SKILL.md");
    assert.match(skill, new RegExp("^name: " + name + "$", "m"));
    assert.match(skill, /^disable-model-invocation: true$/m);
  }
});

test("setup is local-only, rejects missing source and refuses external plugin lists or arguments", { skip: process.platform === "win32" }, (t) => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "local-skills-"));
  t.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const source = path.join(temp, "source");
  const bin = path.join(temp, "bin");
  fs.mkdirSync(source);
  fs.mkdirSync(bin);
  fs.cpSync(path.join(ROOT, "user"), path.join(source, "user"), { recursive: true });
  const script = path.join(source, "setup-user.sh");
  fs.copyFileSync(path.join(ROOT, "setup-user.sh"), script);
  fs.mkdirSync(path.join(source, "scripts"), {recursive: true});
  fs.copyFileSync(path.join(ROOT, "scripts/install-user.mjs"), path.join(source, "scripts/install-user.mjs"));
  const log = path.join(temp, "network.log");
  for (const command of ["claude", "curl", "wget"]) {
    fs.writeFileSync(path.join(bin, command), '#!/bin/sh\nprintf "%s\\n" "$0 $*" >> "$NETWORK_LOG"\nexit 99\n', { mode: 0o755 });
  }
  fs.writeFileSync(path.join(bin, "git"), '#!/bin/sh\ncase "$*" in *clone*|*fetch*|*pull*) printf "%s\\n" "$*" >> "$NETWORK_LOG";; esac\nexit 1\n', { mode: 0o755 });
  const config = path.join(temp, "claude");
  const run = (...args) => spawnSync("bash", [script, ...args], {
    encoding: "utf8", timeout: 10000,
    env: { ...process.env, PATH: bin + path.delimiter + process.env.PATH, HOME: temp, CLAUDE_CONFIG_DIR: config, NETWORK_LOG: log },
  });
  const initial = run();
  assert.equal(initial.status, 0, initial.stderr);
  for (const name of ["concise-response", "minimal-change"]) {
    assert.equal(fs.readFileSync(path.join(config, "skills", name, "SKILL.md"), "utf8"), read("user/skills/" + name + "/SKILL.md"));
  }
  assert.equal(run("--external").status, 2);
  const list = path.join(source, "user/plugins.txt");
  fs.writeFileSync(list, "unreviewed@external\n");
  const denied = run();
  assert.equal(denied.status, 1);
  assert.match(denied.stderr, /External plugin installations are not supported/);
  fs.unlinkSync(list);
  const absent = run();
  assert.equal(absent.status, 1);
  assert.match(absent.stderr, /no network fallback/);
  assert.ok(!fs.existsSync(log), "installer must not invoke a network loader or marketplace CLI");
});
