#!/usr/bin/env node
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const DOCS = ["CLAUDE.md", "AGENTS.md", "README.md"];
const EXT = "md|mjs|cjs|js|ts|tsx|json|yml|yaml|py|sh|toml";
const PATH_IN_CODE = new RegExp("^(?:\\./)?[\\w.-]+(?:/[\\w.-]+)*\\.(?:" + EXT + ")$");
const SKIP_PATH = /[*<>{}$~|\s]|^\/|\.\.|^https?:|^[\w.-]+\.(?:md|json|ya?ml|mjs|js|ts|py|sh|toml)$/;
const read = (file) => readFileSync(file, "utf8");

function stripFences(text) {
  return text.replace(/^(```|~~~)[^\n]*\n[\s\S]*?^\1[ \t]*$/gm, (block) => block.replace(/[^\n]/g, " "));
}

function lineOf(text, index) {
  return text.slice(0, index).split("\n").length;
}

function ignoreList(root) {
  const file = path.join(root, ".doc-drift-ignore");
  if (!existsSync(file)) return [];
  return read(file).split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("#"));
}

function manifestVersion(root) {
  for (const rel of ["package.json", ".claude-plugin/plugin.json"]) {
    const file = path.join(root, rel);
    if (!existsSync(file)) continue;
    try {
      const version = JSON.parse(read(file)).version;
      if (typeof version === "string") return { version, source: rel };
    } catch {
      return null;
    }
  }
  return null;
}

function npmScripts(root) {
  const file = path.join(root, "package.json");
  if (!existsSync(file)) return null;
  try {
    return new Set(Object.keys(JSON.parse(read(file)).scripts ?? {}));
  } catch {
    return new Set();
  }
}

export function findDrift(root) {
  const findings = [];
  const ignored = ignoreList(root);
  const isIgnored = (target) => ignored.some((entry) => target === entry || target.startsWith(entry));
  const scripts = npmScripts(root);
  const manifest = manifestVersion(root);

  for (const doc of DOCS) {
    const file = path.join(root, doc);
    if (!existsSync(file)) continue;
    const raw = read(file);
    const text = stripFences(raw);
    const add = (index, kind, detail) => findings.push({ file: doc, line: lineOf(raw, index), kind, detail });
    const missing = (target) => !existsSync(path.join(root, target)) && !existsSync(path.join(path.dirname(file), target));

    for (const m of text.matchAll(/\[[^\]]*\]\(([^)\s]+)\)/g)) {
      const target = m[1].split("#")[0];
      if (!target || /^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith("/") || isIgnored(target)) continue;
      if (missing(target)) add(m.index, "dead-link", target);
    }

    for (const m of text.matchAll(/`([^`\n]+)`/g)) {
      const target = m[1].replace(/^\.\//, "");
      if (!PATH_IN_CODE.test(m[1]) || SKIP_PATH.test(m[1]) || !target.includes("/") || isIgnored(target)) continue;
      if (missing(target)) add(m.index, "dead-path", target);
    }

    for (const m of text.matchAll(/\bnpm run ([\w:.-]+)/g)) {
      if (isIgnored(m[1])) continue;
      if (scripts === null) add(m.index, "missing-script", `${m[1]} (no package.json)`);
      else if (!scripts.has(m[1])) add(m.index, "missing-script", m[1]);
    }

    if (manifest) {
      for (const m of text.matchAll(/latest([^\n]{0,40})release[^\n]{0,60}?\bv?(\d+(?:\.\d+){2,})/gi)) {
        if (/\b(confirmed|accepted|verified|published|recorded|tagged)\b/i.test(m[1])) continue;
        if (m[2] !== manifest.version) add(m.index, "stale-version", `${m[2]} but ${manifest.source} says ${manifest.version}`);
      }
    }
  }
  return findings;
}

export function formatDrift(findings) {
  return findings.map((f) => `${f.file}:${f.line} ${f.kind}: ${f.detail}`).join("\n");
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const root = path.resolve(process.argv[2] ?? ".");
  const findings = findDrift(root);
  if (findings.length) {
    console.error(formatDrift(findings));
    console.error(`\n${findings.length} doc drift finding(s). Fix the doc or the code, or list a deliberate exception in .doc-drift-ignore.`);
    process.exit(1);
  }
  console.log("no doc drift found");
}
