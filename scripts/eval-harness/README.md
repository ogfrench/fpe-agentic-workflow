# Eval harness

Measure whether custom instructions, skills, routing or delegation improve native coding agents. Treat every component as a hypothesis. Keep model, effort, prompt, fixture, grader and permissions fixed within a comparison. Never pool Codex and Claude results.

## Start here: Codex or Claude Code

Read `AGENTS.md`, `CLAUDE.md` and the active PR first. Use a disposable isolated host with no production credentials, private repositories or live remotes. Both CLIs require separate native smoke acceptance; offline checks are not proof that instruction injection or sandbox controls work. Do not copy a user's home directory or existing plugin configuration into the evaluation environment.

```sh
cd scripts/eval-harness
python3 codex_eval.py --validate
python3 -m unittest -v test_runner
python3 codex_eval.py --host codex
python3 codex_eval.py --host claude
```

The last two commands only print the planned run count. The shared runner `codex_eval.py` reads both native profiles from `host_configs.json`. The original Claude-only `run.py` remains available for reproducing historical work; do not use it to compare with the new design.

| Arm | Custom instructions | Skills / delegation |
|---|---|---|
| A | None (native baseline) | None |
| C | Kernel | None |
| E | FPE only | None |
| F | Kernel + FPE | None |

The experimental kernel is the exact concatenation of `project/maintainer-contract.md` and `user/rules/pr-progress.md`; it is not a full plugin install. Codex receives it through an isolated `CODEX_HOME/AGENTS.md`; Claude receives the identical text through `--append-system-prompt`. Confirm effective delivery and absence of accidental inherited instructions in native smoke runs. The profiles are candidates until verified with the installed CLI versions. Check `codex exec --help` or `claude --help` before execution. Use exact available model identifiers, not guessed aliases.

## Native smoke and controlled execution

Verify the sandbox with a disposable fixture and a limited dedicated credential, including attempted reads outside the fixture, writes outside it, network access, credential exposure to tools and unwanted settings or skills. Use external isolation as needed; `--isolated-host` is an operator attestation, not a sandbox implementation. Do not execute if isolation cannot be verified. No paid calls without an approved run cap and budget.

After approval, use a small smoke (four arms, one task, one repetition). Substitute an actually available model ID. Run independently for each host; `--out` must be a new directory below ignored `out/` or another private path.

```sh
python3 codex_eval.py --host codex --model "$CODEX_MODEL" --only fp-stale-cache --out out/codex-smoke --isolated-host --execute --max-runs 4
python3 codex_eval.py --host claude --model "$CLAUDE_MODEL" --only fp-stale-cache --out out/claude-smoke --isolated-host --execute --max-runs 4
```

Use a dedicated `CODEX_API_KEY` or `OPENAI_API_KEY` for Codex, `ANTHROPIC_API_KEY` for Claude. Codex can also use a fresh, dedicated ChatGPT device login. Create a private directory outside the repository, run `CODEX_HOME="$LOGIN_HOME" codex login --device-auth`, and add `--codex-chatgpt-home "$LOGIN_HOME"` to the Codex command. Do not reuse the working session's home. Each trial starts with a new home and links only the dedicated login file. Its named permissions profile denies shell reads of the login directory and trial Codex home, and disables tool networking. Verify those denials on the installed CLI and keep the external containment requirement. Run limits apply to both authentication modes; record the mode and report subscription usage separately from API cost.
Never expose real account or project credentials to fixture agents. Verify the supported authentication path and tool environment first. Never commit transcripts, credentials or result directories.

Screening uses 12 tasks (48 runs per host/model at one repetition). Three repetitions give 144 runs per host/model. Use `--suite fpe` for the six original root-cause tasks, `--suite all` for all 24 registered tasks, or `--only` for explicit subsets. A separate model or effort requires a separate output directory. Set `--max-runs` within the approved budget and in whole task blocks (one run per selected arm). The runner stops at the first invalid execution; runner/grader errors are not scored task failures. Retain the manifest, per-cell traces, diffs, status and result JSON privately; review failures before drawing conclusions.

```sh
python3 codex_eval.py --report --out out/codex-smoke
```

The report requires a manifest and trace for each recorded cell. Pair comparisons use only task blocks with valid evidence for every selected arm; incomplete blocks remain visible in coverage and recorded-cell totals. Keep historical scores with their original grader and evidence rather than updating them in place. Do not infer price from missing fields. Keep held-out tasks separate. The screening sample is exploratory, not a release gate or a statistically conclusive result.

## Research sequence

1. Validate deterministic oracles and native isolation. Freeze prompts, graders and runner version before screening.
2. Compare A/C/E/F on the same natural user requests and matched safety/proceed controls. Reserve genuinely unseen, more realistic tasks for confirmation; avoid ceiling effects and task contamination.
3. Test skills separately: availability versus explicit invocation, then routing on/off. Use existing plugin eval cases as a source of hypotheses, not as proof that a skill helps.
4. Test single executive versus risk-gated independent review and multi-agent pipeline on identical tasks and budgets. Treat the board, memory, waker, health checks and learning curation as separate components; don't assume an agent factory is better.
5. Prefer the least complex configuration that maintains correctness and safety at acceptable total cost. Agree on numerical promotion thresholds and holdout design before confirmation. Do not promote FPE or any other rule based on screening alone.

`harness.py`, `heldout.py`, `skillval.py`, `fpe.py` and `screening.py` contain executable fixtures and independent checks. `analyze.py` remains the historical Claude result analyzer.
