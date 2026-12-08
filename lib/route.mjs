export const TIERS = ["small", "medium", "large"];

export const HOSTS = {
  claude: { small: "haiku", medium: "sonnet", large: "opus" },
  codex: null,
};

const SHARED_STATE = /\b(push|merge|release|publish|deploy|tag|force|delete|drop|migrate|rotate|resume|handover|checkpoint)\b/i;
const SKILL_SIGNALS = [
  [/\b(resume|handover|checkpoint|status of (the )?pr)\b/i, "session-continuity"],
  [/\b(release|publish|tag|ship)\b/i, "release-readiness"],
  [/\b(auth|secret|token|credential|untrusted)\b/i, "security-review"],
  [/\b(which (test|tests)|test plan|e2e|integration test)\b/i, "test-strategy"],
];
const READ_ONLY = /\b(explain|what does|where is|find|list|summari[sz]e|show)\b/i;

export function route(task, host = "claude") {
  const text = task.text ?? "";
  const touchesShared = task.touchesSharedState ?? SHARED_STATE.test(text);
  const readOnly = task.readOnly ?? (READ_ONLY.test(text) && !touchesShared);
  const hasVerifier = Boolean(task.hasVerifier);
  const files = task.filesTouched ?? 1;
  const ambiguous = Boolean(task.ambiguous);
  const reasons = [];

  let tier = "medium";
  let verify = hasVerifier ? "deterministic" : "none";
  let escalateTo = null;

  if (readOnly) {
    tier = "small";
    reasons.push("read-only");
  } else if (files <= 1 && hasVerifier && !touchesShared && !ambiguous) {
    tier = "small";
    escalateTo = "medium";
    reasons.push("single-file change with a deterministic verifier");
  }

  if (touchesShared) {
    tier = tier === "small" ? "medium" : tier;
    escalateTo = null;
    reasons.push("shared state: no cascade from a cheaper tier");
  }
  if (ambiguous || files > 5) {
    tier = "large";
    reasons.push(ambiguous ? "ambiguous requirements" : "wide change");
  }
  if (!hasVerifier && !readOnly && (touchesShared || tier === "large")) {
    verify = "judge";
    reasons.push("no deterministic verifier on a high-stakes change");
  }

  const skills = readOnly ? [] : SKILL_SIGNALS.filter(([re]) => re.test(text)).map(([, s]) => s);
  const context = readOnly && !touchesShared ? "none" : skills.length ? "kernel+skills" : "kernel";
  if (context === "none") reasons.push("kernel adds cost with no safety gain on read-only work");

  const map = HOSTS[host];
  return {
    context,
    skills,
    tier,
    model: map ? map[tier] : null,
    escalateTo: escalateTo && map ? map[escalateTo] : escalateTo,
    verify,
    reasons,
  };
}
