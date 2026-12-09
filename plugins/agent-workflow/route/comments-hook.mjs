import { execFileSync } from "node:child_process";
import { addedCommentViolations } from "./comments.mjs";

let diff = "";
try {
  diff = execFileSync("git", ["diff", "--no-ext-diff", "--unified=0", "HEAD", "--"], { encoding: "utf8", maxBuffer: 16 << 20, stdio: ["ignore", "pipe", "ignore"] });
} catch {
  process.exit(0);
}
const findings = addedCommentViolations(diff);
if (findings.length) {
  console.error(`Added source comments: ${findings.join(", ")}. Remove them: express intent in code and tests, open an issue for a workaround, write an ADR for a decision.`);
}
