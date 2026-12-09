# Eval harness

Runs `claude -p` on fixture repos and grades the result with deterministic checks.

- `harness.py`: fixtures and graders. `python3 -c "import harness; harness.validate()"` proves each grader (good passes, bad fails, untouched fails). Run it before any run.
- `heldout.py`, `skillval.py`: further task sets (`TASKSET=held`, `TASKSET=skillval`).
- `run.py`: `SRC=<kernel snapshot dir> RES=<results.jsonl> TASKSET=<set> ARMSET=A,C,S python3 run.py <round numbers>`. Arms: A native, B workflow+skills, C kernel only, S skill named in the prompt, H Haiku, O Opus. Stops cleanly at a usage limit.
- `fpe.py`: six tasks whose obvious first fix passes the visible test but fails a hidden check (`TASKSET=fpe`). Arm F is arm C plus one Frame, Propose, Evaluate rule.
- `analyze.py <results.jsonl> [armX armY]`: pass rate and cost per arm, paired by task and round.

Costs are CLI list-price estimates. Read failed transcripts before trusting a failure: a grader can be wrong.
