import argparse
import contextlib
import fcntl
import io
import json
import math
from pathlib import Path
import subprocess
import sys


SCHEMA_VERSION = 3


def skill_label(value, public_skills):
    if not isinstance(value, str):
        return None
    if value in public_skills:
        return value
    for prefix in ('agentic-workflow:', 'agent-workflow:'):
        if value.startswith(prefix) and value[len(prefix):] in public_skills:
            return value[len(prefix):]
    return None


def receipt_status(block):
    if block.get('status') == 'running':
        return None
    if block.get('is_error') is True or block.get('status') == 'failed':
        return 'error_reported'
    if block.get('status') not in (None, 'completed'):
        return 'unconfirmed'
    if block.get('is_error', False) is False:
        return 'success_reported'
    return 'unconfirmed'


def observe_trace(text, host, configured_model, public_skills, public_models=()):
    if host != 'claude':
        return {'coverage': 'unsupported', 'reported_models': None,
                'configured_model_literal_seen': None, 'other_model_literal_seen': None,
                'unlisted_model_count': None, 'explicit_skill_calls': None,
                'unidentified_skill_blocks': None, 'skills': None}
    models = set()
    calls = {}
    receipts = {}
    assistant_records = 0
    unidentified = 0
    malformed = False
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            malformed = True
            continue
        if not isinstance(event, dict):
            malformed = True
            continue
        kind = event.get('type')
        if kind not in ('assistant', 'user'):
            continue
        message = event.get('message')
        if not isinstance(message, dict):
            malformed = True
            continue
        model = message.get('model')
        if kind == 'assistant' and isinstance(model, str) and model:
            models.add(model)
        blocks = message.get('content')
        if not isinstance(blocks, list):
            if kind == 'assistant':
                malformed = True
            continue
        if kind == 'assistant':
            assistant_records += 1
        for block in blocks:
            if not isinstance(block, dict):
                malformed = True
                continue
            if kind == 'assistant' and block.get('type') == 'tool_use' and block.get('name') == 'Skill':
                key = block.get('id')
                if not isinstance(key, str) or not key:
                    unidentified += 1
                    continue
                args = block.get('input')
                name = args.get('skill') if isinstance(args, dict) else None
                name = name if isinstance(name, str) else None
                calls.setdefault(key, set()).add(name)
            elif kind == 'user' and block.get('type') == 'tool_result':
                key = block.get('tool_use_id')
                if isinstance(key, str) and key in calls:
                    status = receipt_status(block)
                    if status:
                        receipts.setdefault(key, set()).add(status)
    skills = {}
    for key, names in calls.items():
        label = skill_label(next(iter(names)), public_skills) if len(names) == 1 else None
        label = label or 'other_or_unknown'
        states = receipts.get(key, set())
        state = next(iter(states)) if len(states) == 1 and len(names) == 1 else 'unconfirmed'
        counts = skills.setdefault(label, {'requested': 0, 'success_reported': 0,
                                          'error_reported': 0, 'unconfirmed': 0})
        counts['requested'] += 1
        counts[state] += 1
    coverage = 'partial' if malformed or unidentified else 'observed' if assistant_records else 'unavailable'
    allowed = models.intersection(public_models)
    return {'coverage': coverage, 'reported_models': sorted(allowed),
            'configured_model_literal_seen': configured_model in models if models else None,
            'other_model_literal_seen': any(m != configured_model for m in models) if models else None,
            'unlisted_model_count': len(models - allowed) if models else None,
            'explicit_skill_calls': len(calls) if assistant_records else None,
            'unidentified_skill_blocks': unidentified if assistant_records else None,
            'skills': skills if assistant_records else None}


def trace_paths(cell, row):
    sessions = row.get('sessions')
    if sessions:
        return [cell / f'session-{n}.trace.jsonl' for n in range(1, len(sessions) + 1)]
    return [cell / 'trace.jsonl']


def valid_quantity(value, integer=False):
    if type(value) is int:
        return value >= 0
    return not integer and type(value) is float and math.isfinite(value) and value >= 0


def metric_total(values, integer=False):
    recorded = [value for value in values if valid_quantity(value, integer)]
    total = sum(recorded) if values and len(recorded) == len(values) else None
    return {'total': total if valid_quantity(total, integer) else None,
            'recorded': len(recorded), 'expected': len(values)}


def noncached_input(usage):
    total = usage.get('input_tokens')
    cached = usage.get('cached_input_tokens')
    if valid_quantity(total, True) and valid_quantity(cached, True) and cached <= total:
        return total - cached
    return None


def matched_resources(entries, host):
    rows = [row for row, _ in entries]
    sessions = [session for _, trace_results in entries for session in trace_results]
    usages = [session['usage'] for session in sessions]
    tokens = ('input_tokens', 'cached_input_tokens', 'cache_creation_input_tokens',
              'cache_read_input_tokens', 'output_tokens')
    metrics = {key: metric_total([usage.get(key) for usage in usages], True)
               for key in tokens}
    if host == 'codex':
        metrics['noncached_input_tokens'] = metric_total([noncached_input(usage) for usage in usages], True)
    return {'trajectories': len(rows), 'passed': sum(row['ok'] for row in rows),
            'sessions': len(sessions), 'tokens': metrics,
            'wall_seconds': metric_total([row.get('wall_seconds') for row in rows]),
            'reported_cost_usd': metric_total([session.get('reported_cost_usd') for session in sessions])}


def analyze_run(out, public_models=()):
    import codex_eval as runner

    if not out.is_dir() or out.is_symlink() or any(p.is_symlink() for p in out.rglob('*')):
        raise ValueError('run directory is unavailable or contains symlinks')
    lock_path = out / '.lock'
    if not lock_path.is_file():
        raise ValueError('execution lock missing')
    with lock_path.open('r') as lock:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return analyze_locked_run(out, runner, public_models)


def analyze_locked_run(out, runner, public_models):
    manifest = runner.ledger.verify_manifest(out)
    if 'run_id' not in manifest or manifest.get('host') not in ('claude', 'codex'):
        raise ValueError('checksum-protected execution ledger and known host required')
    with contextlib.redirect_stdout(io.StringIO()):
        rows = runner.report(out)
    names = subprocess.check_output(['git', 'ls-tree', '--name-only',
                                     'HEAD:plugins/agent-workflow/skills'],
                                    cwd=runner.ROOT, text=True).splitlines()
    planned = [tuple(cell) for cell in manifest['schedule']]
    eligible = planned[:manifest['max_runs']]
    states = runner.ledger.attempts(out, manifest, eligible)
    recorded = {(row['round'], row['task'], row['arm']): row for row in rows}
    arm_names = {arm for _, _, arm in planned}
    if not arm_names.issubset(runner.CLAUDE_ARMS):
        raise ValueError('unrecognized arm')
    arms = {arm: {'eligible': 0, 'unreserved': 0, 'reserved_unrecorded': 0,
                  'recorded_invalid': 0, 'valid_pass': 0, 'valid_fail': 0}
            for arm in sorted(arm_names)}
    for cell in eligible:
        counts = arms[cell[2]]
        counts['eligible'] += 1
        row = recorded.get(cell)
        if row is None:
            counts['reserved_unrecorded' if cell in states else 'unreserved'] += 1
        elif row['status'] != 'valid':
            counts['recorded_invalid'] += 1
        else:
            counts['valid_pass' if row['ok'] else 'valid_fail'] += 1
    blocks = {}
    for rnd, task, arm in eligible:
        blocks.setdefault((rnd, task), set()).add(arm)
    complete = {(rnd, task) for (rnd, task), block_arms in blocks.items()
                if block_arms == arm_names and all(
                    (rnd, task, arm) in recorded and recorded[(rnd, task, arm)]['status'] == 'valid'
                    for arm in arm_names)}
    matched = {arm: [] for arm in sorted(arm_names)}
    cells = []
    for ordinal, row in enumerate(rows, 1):
        if row['status'] != 'valid':
            continue
        if row['arm'] not in runner.CLAUDE_ARMS:
            raise ValueError('unrecognized arm')
        cell = out / '-'.join(map(str, (row['round'], row['task'], row['arm'])))
        traces = [path.read_text() for path in trace_paths(cell, row)]
        sessions = [observe_trace(trace, row['host'], row['model'], names, public_models)
                    for trace in traces]
        if (row['round'], row['task']) in complete:
            receipts = row.get('sessions') or [row]
            parsed = [runner.parse_trace(trace, receipt['returncode'], row['host'])
                      for trace, receipt in zip(traces, receipts, strict=True)]
            if any(result['errors'] for result in parsed):
                raise ValueError('invalid matched trace')
            matched[row['arm']].append((row, parsed))
        cells.append({'ordinal': ordinal, 'arm': row['arm'], 'ok': row['ok'], 'sessions': sessions})
    return {'schema_version': SCHEMA_VERSION, 'host': manifest['host'],
            'scheduled_cells': len(planned), 'eligible_cells': len(eligible),
            'recorded_cells': len(rows), 'excluded_invalid_cells': len(rows) - len(cells),
            'eligible_task_blocks': len(blocks), 'complete_valid_task_blocks': len(complete),
            'matched_resources': {arm: matched_resources(entries, manifest['host'])
                                  for arm, entries in matched.items()},
            'arms': arms, 'cells': cells}


def main():
    parser = argparse.ArgumentParser(description='Read verified local evaluation traces without copying raw content')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--public-model', action='append', default=[])
    args = parser.parse_args()
    try:
        result = analyze_run(args.out, args.public_model)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError):
        print('Unable to verify or analyze the local execution evidence.', file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
