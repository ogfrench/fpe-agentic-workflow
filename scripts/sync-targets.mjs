import { appendFileSync } from "node:fs";

const MAX_TARGETS = 32;

function parseTargets(raw, owner) {
  if (typeof raw !== "string" || !/^[A-Za-z0-9][A-Za-z0-9-]{0,38}$/.test(owner ?? "")) {
    throw new Error("Invalid sync target list or owner");
  }
  const targets = [];
  const seen = new Set();
  for (const rawLine of raw.split("\n")) {
    const normalized = rawLine.replace(/\r$/, "");
    if (/[\u0000-\u0008\u000b-\u001f\u007f]/.test(normalized)) throw new Error("Invalid sync target list");
    const line = normalized.replace(/^[ \t]+|[ \t]+$/g, "");
    if (!line || line.startsWith("#")) continue;
    const entry = line.replace(/[ \t]+#.*$/, "");
    const match = /^([A-Za-z0-9][A-Za-z0-9-]{0,38})\/([A-Za-z0-9_.-]{1,100})(?:[ \t]+([a-z0-9][a-z0-9-]*(?:,[a-z0-9][a-z0-9-]*)*))?$/.exec(entry);
    if (!match || match[1].toLowerCase() !== owner.toLowerCase() || [".", ".."].includes(match[2])) {
      throw new Error("Invalid sync target list");
    }
    const repository = match[2];
    const fullName = owner + "/" + repository;
    const key = fullName.toLowerCase();
    if (seen.has(key) || targets.length === MAX_TARGETS) throw new Error("Invalid sync target list");
    seen.add(key);
    targets.push({ repository, fullName, line: fullName + (match[3] ? " " + match[3] : "") });
  }
  if (!targets.length) throw new Error("Invalid sync target list");
  return targets.sort((a, b) => a.fullName.toLowerCase() < b.fullName.toLowerCase() ? -1 : 1);
}

function prepare(mode, raw, owner, ordinal, expectedCount) {
  const targets = parseTargets(raw, owner);
  if (mode === "plan") {
    return { masks: [], outputs: { ordinals: JSON.stringify(targets.map((_, i) => i + 1)), count: String(targets.length) } };
  }
  if (mode !== "select" || !/^[1-9][0-9]*$/.test(ordinal ?? "") || String(targets.length) !== expectedCount) {
    throw new Error("Invalid sync target selection");
  }
  const target = targets[Number(ordinal) - 1];
  if (!target) throw new Error("Invalid sync target selection");
  return {
    masks: [...new Set([target.repository, target.fullName, target.line])],
    outputs: { repository: target.repository, full_name: target.fullName, line: target.line },
  };
}

function main() {
  const { masks, outputs } = prepare(
    process.argv[2], process.env.SYNC_REPOS, process.env.SYNC_OWNER,
    process.env.SYNC_ORDINAL, process.env.SYNC_EXPECTED_COUNT,
  );
  for (const mask of masks) console.log("::add-mask::" + mask);
  appendFileSync(process.env.GITHUB_OUTPUT, Object.entries(outputs).map(([key, value]) => key + "=" + value + "\n").join(""));
}

try {
  main();
} catch {
  console.error("Invalid sync target list, selection or output");
  process.exitCode = 1;
}
