import { fileURLToPath } from 'node:url';
import { addedCommentViolations, reportCommentFindings, runCli } from '../plugins/agent-workflow/route/comments.mjs';

export { addedCommentViolations, reportCommentFindings };

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) process.exitCode = runCli(process.argv.slice(2));
