import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const source = /\.(?:js|mjs|cjs|jsx|ts|tsx|py)$/;
const testFile = /(?:^|\/)(?:tests?|__tests__|eval-harness)\/|\.(?:test|spec)\.[a-z]+$|(?:^|\/)test_[^/]+\.py$/;
const logCall = /(?:console\.(?:log|info|debug|warn|error)|logger\.\w+|log\.\w+|print)\s*\(/;
const sensitive = /\b(?:headers|authorization|cookie|password|passwd|secret|token|api[_-]?key|private[_-]?key|credentials?|process\.env|os\.environ)\b/i;
const redacted = /redact|mask|sanitize|scrub|\[REDACTED\]|\*{3,}/i;

export function secretLoggingViolations(diff) {
  const findings = [];
  let file = '';
  let lineNumber = 0;
  let inHunk = false;
  for (const line of diff.split('\n')) {
    if (line.startsWith('diff --git ')) {
      file = '';
      inHunk = false;
    } else if (line.startsWith('+++ b/')) {
      file = line.slice(6);
    } else if (line.startsWith('@@')) {
      lineNumber = Number(/\+(\d+)/.exec(line)?.[1] || 0);
      inHunk = true;
    } else if (inHunk && line.startsWith('+') && !line.startsWith('+++')) {
      const added = line.slice(1);
      if (source.test(file) && !testFile.test(file) && logCall.test(added) && sensitive.test(added) && !redacted.test(added)) findings.push(`${file}:${lineNumber}`);
      lineNumber += 1;
    } else if (inHunk && line.startsWith(' ')) {
      lineNumber += 1;
    }
  }
  return findings;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const base = process.argv[2] ?? 'origin/main';
  const diff = execFileSync('git', ['diff', '--unified=0', `${base}...HEAD`], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  const findings = secretLoggingViolations(diff);
  if (findings.length) {
    console.error(`Added logging of possibly sensitive data: ${findings.join(', ')}. Redact credentials before logging.`);
    process.exit(1);
  }
}
