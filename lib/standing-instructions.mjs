import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";

export const ENTRYPOINTS = ["AGENTS.md", "CLAUDE.md"];
export const START = "<!-- agentic-workflow:standing-instructions:start -->";
export const END = "<!-- agentic-workflow:standing-instructions:end -->";

const canonical = (content) => content.replace(/\r\n/g, "\n");
export const contractHash = (content) =>
  createHash("sha256").update(canonical(content)).digest("hex");

export function findContract(content) {
  const find = (name) => [...content.matchAll(new RegExp(`^<!-- agentic-workflow:${name}:(start|end) -->\\r?$`, "gm"))]
    .map((m) => ({ kind: m[1], index: m.index, length: m[0].replace(/\r$/, "").length }));
  const marks = [...find("standing-instructions"), ...find("maintainer")].sort((a, b) => a.index - b.index);
  if (!marks.length) return null;
  const starts = marks.filter((m) => m.kind === "start");
  const ends = marks.filter((m) => m.kind === "end");
  if (starts.length !== 1 || ends.length !== 1 || starts[0].index + starts[0].length >= ends[0].index) {
    throw new Error("Incomplete or duplicated Agentic Workflow standing-instructions markers");
  }
  return { start: starts[0].index, end: ends[0].index + ends[0].length };
}

export function readContract(target, rel) {
  const file = path.join(target, rel);
  try {
    const stat = fs.lstatSync(file);
    if (!stat.isFile()) throw new Error(`Expected a regular file: ${rel}`);
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw error;
  }
  const content = fs.readFileSync(file, "utf8");
  const range = findContract(content);
  return range ? content.slice(range.start, range.end) : null;
}

export function selectEntrypoints(target) {
  const file = path.join(target, ".claude/agentic-workflow-sync.json");
  let policy;
  try {
    if (!fs.lstatSync(file).isFile()) throw new Error("Sync policy must be a regular file");
    policy = JSON.parse(fs.readFileSync(file, "utf8"));
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
  if (policy !== undefined) {
    const selected = policy?.instruction_entrypoints ?? policy?.maintainer_entrypoints;
    if (!Array.isArray(selected) || !selected.length ||
        selected.some((rel) => !ENTRYPOINTS.includes(rel)) ||
        new Set(selected).size !== selected.length) {
      throw new Error("Invalid instruction_entrypoints in .claude/agentic-workflow-sync.json");
    }
    return ENTRYPOINTS.filter((rel) => selected.includes(rel));
  }
  const existing = ENTRYPOINTS.filter((rel) => fs.existsSync(path.join(target, rel)));
  return existing.length ? existing : ENTRYPOINTS;
}

export function planStandingInstructions(target, root, priorHash, paths = selectEntrypoints(target)) {
  const source = path.join(root, "project/standing-instructions.md");
  if (!fs.existsSync(source)) return null;
  if (!fs.lstatSync(source).isFile()) throw new Error("Standing instructions source must be a regular file");
  const body = fs.readFileSync(source, "utf8").trimEnd();
  if (!body) throw new Error("Standing instructions source is empty");
  const block = `${START}\n${body}\n${END}`;

  for (const rel of ENTRYPOINTS.filter((entry) => !paths.includes(entry))) {
    if (readContract(target, rel)) {
      throw new Error(`Refusing to abandon a previously managed standing instructions in ${rel}`);
    }
  }
  const changes = paths.map((rel) => {
    const file = path.join(target, rel);
    let original = "";
    try {
      const stat = fs.lstatSync(file);
      if (!stat.isFile()) throw new Error(`Expected a regular file: ${rel}`);
      original = fs.readFileSync(file, "utf8");
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    const range = findContract(original);
    if (range && !/^[0-9a-f]{64}$/.test(priorHash ?? "")) {
      throw new Error(`Refusing unowned Agentic Workflow standing-instructions markers in ${rel}`);
    }
    const newline = original.includes("\r\n") ? "\r\n" : "\n";
    const localized = newline === "\n" ? block : block.replace(/\n/g, "\r\n");
    const separator = !original || /\r?\n\r?\n$/.test(original) ? "" :
      /\r?\n$/.test(original) ? newline : newline + newline;
    const next = range
      ? original.slice(0, range.start) + localized + original.slice(range.end)
      : original + separator + localized + newline;
    return { rel, file, original, next };
  });

  return { changes, paths, sha256: contractHash(block) };
}

export function installStandingInstructions(target, root, priorHash, paths = selectEntrypoints(target)) {
  const plan = planStandingInstructions(target, root, priorHash, paths);
  if (!plan) return null;
  for (const { file, original, next } of plan.changes) {
    if (original !== next) fs.writeFileSync(file, next);
  }
  return { paths: plan.paths, sha256: plan.sha256 };
}
