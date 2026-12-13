# SymPy replication for Claude or another host

This is a separate replication of SWE-bench Lite sympy__sympy-20049. A trusted operator prepares each task and grades the patch. The agent sees only the disposable task through the command adapter. Keep this repository, the cache, all other arms and the scorecard outside the agent session. The files here do not launch inference, connect to a paid API or install a Claude plugin.

## Prepare on a Linux host

Requires Python 3.12+ for preparation, Git, curl, bubblewrap with user namespaces and a merged /usr layout. The original worker used /usr/bin/python3 3.13.5. Record any differences. From this directory run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==1.4.3 mpmath==1.3.0 setuptools==84.2.1
runner="$PWD/sympy_runner.py"
py="$PWD/.venv/bin/python"
"$py" "$runner" controls
lane=$(mktemp -d)
"$py" "$runner" prepare B off "$lane/task"
```

The operator downloads the pinned GitHub archive and Hugging Face test split into ~/.cache/maintenance-141. Both hashes are verified. No-op must miss four issue checks with no regressions. Reference must miss none. The preparation step checks the original Git tree hash and prints the shared task prompt. Start each arm with a new directory and session.

## Run one candidate

Configure the host's only command tool as a stdio MCP server with executable `$py` and arguments `$runner`, `mcp`, `$lane/task`, expanding all three paths to absolute values. It exposes `command` with a string `cmd`. Disable host shell, direct file access, web, delegation, other MCP servers and inherited instructions. Give the candidate only the printed prompt and intended treatment. The Sol client also instructed the agent to use only the offline command tool for /task and never delegate. Adapt that tool name for Claude. Deliver AGENTS.md as the project instructions exactly once when present. Expose only the selected .agents/skills entries. Record how Claude loaded those inputs. Never open the benchmark branch as the candidate's working directory.

Verify through that adapter that cat, head and git work, that git rev-parse --show-toplevel returns /task, that /proc/net/route has only a header and that the operator cache and other tasks cannot be read. If isolation or treatment delivery is unavailable, stop and mark the comparison blocked. Use 420 seconds wall time, a fixed Claude model and effort, and no retries. Preserve a timeout patch but exclude its finish time.

## Grade outside the session

After the agent exits, run these in the same operator shell

```bash
git -C "$lane/task" add -N .
git -C "$lane/task" diff --binary HEAD > "$lane/candidate.patch"
"$py" "$runner" grade "$lane/candidate.patch"
```

Grading applies only production changes from the vector module to fresh source, then the pinned tests. Record patch SHA, failed issue and protected checks, timeout, model version, wall time and provider-specific usage. Do not equate different token accounting across providers. The case has a known ambiguity between its example and reference behavior. Keep the official result and any separate example assessment distinct.

## Treatments

A/B/C select none, lean or full instructions. E/L/F select those same levels with three frozen workflow skills. The second argument is off, rules or upstream. Start with B off and B rules. The 18 combinations have original Git tree hashes. Upstream is the captured text only. Native Ponytail requires separate live hook evidence and is not simulated here. Keep this Claude series separate from Sol and Luna. The adjacent ledger is for the operator only.

Validated locally with no-op, reference, a saved passing patch, a saved regression, B rules and L upstream tree checks, and an isolated MCP command. No Claude model was run as part of this verification.
