import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
const read = (path) => readFileSync(new URL("../" + path, import.meta.url), "utf8");

test("CalVer release publishes both validated plugin editions", () => {
  const claude = JSON.parse(read("plugins/agent-workflow/.claude-plugin/plugin.json"));
  const chatgpt = JSON.parse(read("portable/agentic-workflow/plugin.json"));
  assert.equal(claude.version, "2027.1.3");
  assert.equal(chatgpt.version, claude.version);
  assert.ok(claude.description.length > 0 && claude.description.length <= 500, "Claude upload description must be at most 500 characters");
  const wf = read(".github/workflows/release.yml");
  for (const phrase of ["workflow_dispatch:", "ACCEPTED_SHA", "GITHUB_SHA", "refs/heads/main", "gh release create", "SHA256SUMS.txt"])
    assert.ok(wf.includes(phrase), phrase);
  assert.doesNotMatch(wf, /presentation-craft/);
  assert.ok(wf.includes(".claude-plugin/plugin.json"), "Claude ZIP must contain root manifest");
  assert.ok(wf.includes("zipfile"), "release must verify the built archive");
  assert.ok(read(`docs/releases/${claude.version}.md`).includes(claude.version), "Release notes must identify the candidate version");
  assert.ok(wf.includes('--notes-file dist/release-notes.md'), "Published notes must describe the exact candidate and acceptance status");
  assert.ok(wf.includes('dist/agentic-workflow-claude-v"$VERSION".zip'), "Release must attach the Claude edition");
  assert.ok(wf.includes('dist/agentic-workflow-chatgpt-v"$VERSION".zip'), "Release must attach the ChatGPT edition");
  assert.ok(wf.includes('sha256sum agentic-workflow-chatgpt-v*.zip >> SHA256SUMS.txt'), "ChatGPT archive must be in published checksums");
  assert.ok(wf.includes('verify_skill_parity(claude, path)'), "Validate both archives against canonical source");
  assert.doesNotMatch(wf, /acceptance_waiver|ACCEPTANCE_WAIVER/, "Do not require boilerplate host-acceptance waivers");
  assert.doesNotMatch(wf, /Keep ChatGPT package private for explicitly reviewed installation/, "Release must not hide distributable ZIP in a temporary artifact");
});

test("CI candidate labels do not drift from the versioned archives", () => {
  const wf = read(".github/workflows/check.yml");
  assert.match(wf, /name: agentic-workflow-claude-candidate\b/);
  assert.match(wf, /name: agentic-workflow-chatgpt-candidate\b/);
  assert.ok(wf.includes('f"agentic-workflow-claude-v{version}.zip"'));
  assert.doesNotMatch(wf, /name: agentic-workflow-claude-v\d{4}\.\d{1,2}\.\d+-candidate/);
});

test("ChatGPT portable installation guides match the canonical package", () => {
  const version = JSON.parse(read("portable/agentic-workflow/plugin.json")).version;
  const readme = read("portable/agentic-workflow/README.md");
  const guide = read("docs/agentic-workflow-chatgpt.md");
  assert.ok(readme.includes(`Full portable edition, v${version}`));
  assert.ok(readme.includes("22 source-owned"));
  assert.ok(readme.includes("all 22 skills"));
  assert.ok(guide.includes('`agentic-workflow` v' + version + ' is the'));
  assert.ok(guide.includes("**22 skills**"));
  assert.ok(guide.includes("inventory (22 skills)"));
  assert.ok(guide.includes(`dist/agentic-workflow-chatgpt-v${version}.zip`));
  assert.ok(guide.includes("release-readiness"));
});

test("maintainer guide matches the distributed skill inventories and marketplace version", () => {
  const guide = read("docs/maintainers-guide.md");
  const marketplace = read(".claude-plugin/marketplace.json");
  const version = JSON.parse(read("plugins/agent-workflow/.claude-plugin/plugin.json")).version;
  assert.ok(guide.includes("Full 22-skill engineering"));
  assert.ok(guide.includes("Full 22-skill ChatGPT"));
  assert.ok(guide.includes("Full 22-skill"));
  assert.ok(marketplace.includes(`Agentic Workflow v${version}: 22 Claude skills`));
});

test("no plugin name is reserved for Anthropic's own plugins", () => {
  const reserved = /^(claude|anthropic|anthropics|cc-plugin)(-|$)|^claude-mods$/;
  const marketplace = JSON.parse(read(".claude-plugin/marketplace.json"));
  const manifests = [
    "plugins/agent-workflow/.claude-plugin/plugin.json",
    "portable/ogfrench-workflow/.claude-plugin/plugin.json"
  ].map((path) => JSON.parse(read(path)).name);
  for (const name of [...marketplace.plugins.map((p) => p.name), ...manifests])
    assert.doesNotMatch(name, reserved, `${name} is reserved by Claude Code and is refused on upload`);
});

test("writing is provided by Agentic Workflow without legacy marketplace plugins", () => {
  const market = JSON.parse(read(".claude-plugin/marketplace.json"));
  assert.ok(market.plugins.some((p) => p.name === "agentic-workflow"));
  assert.ok(!market.plugins.some((p) => ["frog-writing", "chatgpt-workflow-lite"].includes(p.name)));
  for (const name of ["humanizer"])
    assert.ok(read(`plugins/agent-workflow/skills/${name}/SKILL.md`).startsWith(`---\nname: ${name}\n`));
  assert.match(read("plugins/agent-workflow/skills/humanizer/LICENSE"), /MIT License/);
});

test("release-readiness requires asset-to-publisher closure, not just green CI", () => {
  const skill = read("plugins/agent-workflow/skills/release-readiness/SKILL.md");
  for (const phrase of ["Release-asset closure (mandatory)", "delivery inventory",
                        "notes-only release", "fail if required files or checksums",
                        "stale version/commit, bad checksum",
                        "download and", "incomplete", "privacy scope"])
    assert.ok(skill.includes(phrase), `Missing release guard: ${phrase}`);
  assert.match(skill, /upload-artifact.*not.*GitHub Release asset/);
  assert.match(skill, /publication does not update accounts/);
});

test("release readiness requires durable downloads and exact-byte retrieval", () => {
  const skill = read("plugins/agent-workflow/skills/release-readiness/SKILL.md");
  assert.ok(skill.includes("references/persistent-delivery.md"));
  const contract = read("plugins/agent-workflow/skills/release-readiness/references/persistent-delivery.md");
  for (const phrase of ["Persistent delivery and exact-byte retrieval (mandatory)",
                        "depend on artifact retention", "direct authenticated release retrieval",
                        "never rebuild a published package", "actual downloaded file",
                        "withdrawal and historical rollback", "including after",
                        "host cannot perform the transfer"])
    assert.ok(contract.includes(phrase), `Missing persistent delivery guard: ${phrase}`);
  const wf = read(".github/workflows/release.yml");
  assert.ok(wf.includes("--draft"), "Stage complete release before publishing");
  assert.ok(wf.indexOf('gh release download') < wf.indexOf('gh release edit'), "Verify draft bytes before publishing");
  assert.ok(wf.lastIndexOf('gh release download') > wf.indexOf('gh release edit'), "Verify published bytes after publishing");
});

test("the weekly audit workflow is read-only, scheduled and covers audit, tests, release and CI", () => {
  const wf = read(".github/workflows/weekly-audit.yml");
  assert.match(wf, /schedule:\s*\n\s*- cron:/);
  assert.match(wf, /permissions:\s*\n\s*contents: read\s*\n\s*actions: read/);
  assert.doesNotMatch(wf, /contents: write|pull-requests: write|issues: write/);
  for (const step of ["scripts/kb-audit.mjs", "node --test", "releases/latest", "check.yml", "--status completed"]) assert.ok(wf.includes(step), step);
});

test("release build cannot write contents and publisher only handles the bound bundle", () => {
  const wf = read(".github/workflows/release.yml");
  const [build, publish] = wf.split(/^  publish:\s*$/m);
  assert.match(build, /^  build:\s*$/m);
  assert.doesNotMatch(build, /contents: write|id-token: write|attestations: write|gh release (create|edit)/);
  assert.match(publish, /^    needs: build$/m);
  assert.match(publish, /^      contents: write$/m);
  assert.doesNotMatch(publish, /actions\/checkout|setup-node|\bnpx\b|docker run|scripts\//);
  assert.match(publish, /artifact-ids: \$\{\{ needs\.build\.outputs\.artifact_id \}\}/);
  assert.match(publish, /digest-mismatch: error/);
  assert.match(publish, /git\/ref\/heads\/main/);
  assert.ok(publish.includes('gh release create "v$VERSION" --repo "$GITHUB_REPOSITORY"'));
  assert.ok(publish.indexOf("Verify the publication bundle") < publish.indexOf("Attest the validated archive provenance"));
  assert.ok(publish.indexOf("Verify the signed archive provenance and inventories") < publish.indexOf("gh release create"));
  assert.match(publish, /^      id-token: write$/m);
  assert.match(publish, /^      attestations: write$/m);
  assert.equal((publish.match(/uses: actions\/attest@[a-f0-9]{40}/g) ?? []).length, 3);
  assert.match(publish, /--source-ref refs\/heads\/main --source-digest "\$ACCEPTED_SHA"/);
  assert.match(publish, /--predicate-type https:\/\/spdx\.dev\/Document\/v2\.3/);
  for (const host of ["claude", "chatgpt"]) {
    assert.ok(build.includes(`dist/agentic-workflow-${host}-v` + "${{ inputs.version }}.spdx.json"));
    assert.ok(publish.includes(`sbom-path: dist/agentic-workflow-${host}-v` + "${{ inputs.version }}.spdx.json"));
    assert.ok(publish.includes(`dist/agentic-workflow-${host}-v"$VERSION".spdx.json`));
  }
});

test("publication bundle rejects missing, extra, changed or unexpected files before staging", (t) => {
  const wf = read(".github/workflows/release.yml");
  const code = wf.match(/- name: Verify the publication bundle\n[\s\S]*?python3 - <<'PYTHON'\n([\s\S]*?)\n          PYTHON/)[1]
    .replace(/^ {10}/gm, "");
  const work = mkdtempSync(join(tmpdir(), "workflow-release-"));
  t.after(() => rmSync(work, { recursive: true, force: true }));
  const dist = join(work, "dist");
  mkdirSync(dist);
  const version = JSON.parse(read("portable/agentic-workflow/plugin.json")).version;
  const claude = `agentic-workflow-claude-v${version}.zip`;
  const chatgpt = `agentic-workflow-chatgpt-v${version}.zip`;
  const put = (name, value) => writeFileSync(join(dist, name), value);
  const hash = (value) => createHash("sha256").update(value).digest("hex");
  const claudeSbom = claude.replace(/\.zip$/, ".spdx.json");
  const chatgptSbom = chatgpt.replace(/\.zip$/, ".spdx.json");
  const fixture = spawnSync("python3", ["-", version], {
    cwd: dist, encoding: "utf8", input: `import json, sys
from zipfile import ZipFile
for host in ("claude", "chatgpt"):
    with ZipFile(f"agentic-workflow-{host}-v{sys.argv[1]}.zip", "w") as z:
        manifest = ".claude-plugin/plugin.json" if host == "claude" else "plugin.json"
        z.writestr(manifest, json.dumps({"name":"agentic-workflow", "version":sys.argv[1]}))
        z.writestr("skills/humanizer/LICENSE", "MIT License\\nFixture notice")
        z.writestr("skills/humanizer/README.md", "| Upstream tag | " + chr(96) + "v1.0.0" + chr(96) + " |\\n| Upstream commit | " + chr(96) + ("b" * 40) + chr(96) + " |\\n")
        z.writestr("skills/humanizer/SKILL.md", "humanizer fixture")
        z.writestr("README.md", f"{host} fixture")
`,
  });
  assert.equal(fixture.status, 0, fixture.stderr);
  const sbomScript = new URL("../scripts/release_sbom.py", import.meta.url);
  const generate = spawnSync("python3", [sbomScript.pathname, claude, chatgpt], { cwd: dist, encoding: "utf8" });
  assert.equal(generate.status, 0, generate.stderr);
  const original = Object.fromEntries([claude, chatgpt, claudeSbom, chatgptSbom].map(name => [name, readFileSync(join(dist, name))]));
  const signedFiles = [claude, chatgpt, claudeSbom, chatgptSbom];
  const checksumsFor = () => signedFiles.map(name => `${hash(readFileSync(join(dist, name)))}  ${name}\n`).join("");
  const checksums = checksumsFor();
  for (const name of [claudeSbom, chatgptSbom]) {
    const document = JSON.parse(original[name]);
    assert.equal(document.spdxVersion, "SPDX-2.3");
    assert.equal(document.dataLicense, "CC0-1.0");
    assert.equal(document.packages[0].licenseDeclared, "NOASSERTION");
    assert.equal(document.packages[1].licenseDeclared, "MIT");
    assert.equal(document.packages[1].versionInfo, "1.0.0");
    assert.equal(document.files.length, 5);
    assert.equal(document.relationships.filter(r => r.spdxElementId === "SPDXRef-Plugin" && r.relationshipType === "CONTAINS").length, 6);
  }
  const notes = "Release notes";
  const run = (check = checksums) => spawnSync("python3", ["-"], {
    cwd: work, input: code, encoding: "utf8",
    env: { ...process.env, VERSION: version, NOTES_DIGEST: hash(notes), CHECKSUMS_DIGEST: hash(check) },
  });
  put("SHA256SUMS.txt", checksums);
  put("release-notes.md", notes);
  assert.equal(run().status, 0);
  put(claude, "changed archive");
  assert.match(run().stderr, /Bundle checksum mismatch/);
  rmSync(join(dist, claude));
  assert.match(run().stderr, /Unexpected bundle inventory/);
  put(claude, original[claude]);
  rmSync(join(dist, claudeSbom));
  assert.match(run().stderr, /Unexpected bundle inventory/);
  put(claudeSbom, original[claudeSbom]);
  put("extra.txt", "unexpected");
  assert.match(run().stderr, /Unexpected bundle inventory/);
  rmSync(join(dist, "extra.txt"));
  put("release-notes.md", "wrong notes");
  assert.match(run().stderr, /Release notes changed/);
  put("release-notes.md", notes);
  const wrong = checksums.replace(claude, "other.zip");
  put("SHA256SUMS.txt", wrong);
  assert.match(run().stderr, /Checksum manifest changed/);
  assert.match(run(wrong).stderr, /Unexpected checksum entry/);
  const stale = JSON.parse(original[claudeSbom]);
  stale.files.pop();
  put(claudeSbom, JSON.stringify(stale));
  const staleChecksums = checksumsFor();
  put("SHA256SUMS.txt", staleChecksums);
  assert.match(run(staleChecksums).stderr, /SBOM file inventory mismatch/);
  put(claudeSbom, original[chatgptSbom]);
  const swappedChecksums = checksumsFor();
  put("SHA256SUMS.txt", swappedChecksums);
  assert.notEqual(run(swappedChecksums).status, 0);
});
