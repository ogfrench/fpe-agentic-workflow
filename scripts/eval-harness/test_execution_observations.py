import fcntl
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from execution_observations import analyze_run, matched_resources, observe_trace, trace_paths


PUBLIC = {'delivery-loop', 'test-strategy'}
MODEL = 'claude-sonnet-5-5'


def event(kind, blocks, model=None):
    return {'type': kind, 'message': {'content': blocks, 'model': model}}


def call(key, skill):
    return {'type': 'tool_use', 'name': 'Skill', 'id': key,
            'input': {'skill': skill, 'args': 'synthetic-private-argument'}}


def receipt(key, **fields):
    return {'type': 'tool_result', 'tool_use_id': key,
            'content': 'synthetic-private-result', **fields}


def run(events, host='claude', configured=MODEL, models=(MODEL,)):
    return observe_trace('\n'.join(map(json.dumps, events)), host, configured, PUBLIC, models)


class ExecutionObservationsTests(unittest.TestCase):
    def test_explicit_calls_and_receipts_are_distinct(self):
        requested = event('assistant', [call('a', 'agentic-workflow:delivery-loop'),
                                       call('b', 'test-strategy'), call('c', 'test-strategy')], MODEL)
        data = run([requested, requested, event('user', [receipt('a'), receipt('b', is_error=True)])])
        self.assertEqual(data['explicit_skill_calls'], 3)
        self.assertEqual(data['skills']['delivery-loop'], {'requested': 1, 'success_reported': 1,
                         'error_reported': 0, 'unconfirmed': 0})
        self.assertEqual(data['skills']['test-strategy'], {'requested': 2, 'success_reported': 0,
                         'error_reported': 1, 'unconfirmed': 1})
        self.assertEqual(data['reported_models'], [MODEL])
        self.assertTrue(data['configured_model_literal_seen'])
        self.assertFalse(data['other_model_literal_seen'])

    def test_private_fields_and_unknown_names_are_not_emitted(self):
        unknown = 'synthetic-private-model'
        data = run([event('assistant', [call('synthetic-private-id', 'synthetic-private-skill'),
                                        {'type': 'text', 'text': json.dumps(call('fake', 'delivery-loop'))}], unknown),
                    event('user', [receipt('synthetic-private-id')]),
                    {'type': 'system', 'model': MODEL}])
        self.assertNotIn('synthetic-private', json.dumps(data))
        self.assertEqual(data['explicit_skill_calls'], 1)
        self.assertEqual(data['skills']['other_or_unknown']['requested'], 1)
        self.assertEqual(data['reported_models'], [])
        self.assertEqual(data['unlisted_model_count'], 1)
        self.assertTrue(data['other_model_literal_seen'])
        self.assertFalse(data['configured_model_literal_seen'])

    def test_conflicting_and_nonterminal_receipts_are_unconfirmed(self):
        data = run([event('assistant', [call('a', 'delivery-loop'), call('b', 'test-strategy')]),
                    event('user', [receipt('a'), receipt('a', is_error=True), receipt('b', status='running')])])
        self.assertEqual(data['skills']['delivery-loop']['unconfirmed'], 1)
        self.assertEqual(data['skills']['test-strategy']['unconfirmed'], 1)
        self.assertIsNone(data['configured_model_literal_seen'])

    def test_missing_and_malformed_evidence_is_not_zero(self):
        no_assistant = run([{'type': 'result', 'usage': {}}])
        self.assertEqual(no_assistant['coverage'], 'unavailable')
        self.assertIsNone(no_assistant['explicit_skill_calls'])
        malformed = observe_trace('invalid\n' + json.dumps(event('assistant', [call(None, 'delivery-loop')])),
                                  'claude', MODEL, PUBLIC)
        self.assertEqual(malformed['coverage'], 'partial')
        self.assertEqual(malformed['unidentified_skill_blocks'], 1)
        self.assertEqual(run([event('assistant', [{'type': 'text', 'text': 'done'}])])['explicit_skill_calls'], 0)

    def test_unsupported_host_is_unknown(self):
        data = run([event('assistant', [call('a', 'delivery-loop')], MODEL)], host='codex')
        self.assertEqual(data['coverage'], 'unsupported')
        self.assertIsNone(data['explicit_skill_calls'])
        self.assertIsNone(data['reported_models'])

    def test_analyzer_excludes_invalid_cells_and_does_not_write(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / '.lock').touch()
            cell = out / '1-fixture-A'
            cell.mkdir()
            (cell / 'trace.jsonl').write_text(json.dumps(event('assistant', [call('a', 'delivery-loop')], MODEL)))
            row = {'round': 1, 'task': 'fixture', 'arm': 'A', 'status': 'valid',
                   'host': 'claude', 'model': MODEL, 'ok': False}
            invalid = dict(row, arm='C', status='infrastructure_error', ok=None)
            schedule = [(1, 'fixture', arm) for arm in ('A', 'C', 'E', 'F')]
            manifest = {'run_id': 'synthetic', 'host': 'claude',
                        'schedule': schedule, 'max_runs': 4}
            fake = SimpleNamespace(ledger=SimpleNamespace(verify_manifest=lambda _: manifest,
                                   attempts=lambda *_: {schedule[0]: 'valid', schedule[1]: 'infrastructure_error',
                                                         schedule[2]: 'interrupted'}),
                                   report=lambda _: [row, invalid],
                                   ROOT=out, CLAUDE_ARMS=('A', 'C', 'E', 'F'))
            before = {p.relative_to(out): p.read_bytes() for p in out.rglob('*') if p.is_file()}
            with patch.dict(sys.modules, {'codex_eval': fake}), patch('execution_observations.subprocess.check_output', return_value='delivery-loop\n'):
                data = analyze_run(out, [MODEL])
                self.assertEqual(data['recorded_cells'], 2)
                self.assertEqual(data['excluded_invalid_cells'], 1)
                self.assertEqual(data['eligible_cells'], 4)
                self.assertEqual(data['complete_valid_task_blocks'], 0)
                self.assertEqual(data['arms']['A']['valid_fail'], 1)
                self.assertEqual(data['arms']['C']['recorded_invalid'], 1)
                self.assertEqual(data['arms']['E']['reserved_unrecorded'], 1)
                self.assertEqual(data['arms']['F']['unreserved'], 1)
                self.assertFalse(data['cells'][0]['ok'])
                self.assertEqual(data['cells'][0]['sessions'][0]['explicit_skill_calls'], 1)
                with (out / '.lock').open('r') as writer:
                    fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaises(BlockingIOError):
                        analyze_run(out)
            after = {p.relative_to(out): p.read_bytes() for p in out.rglob('*') if p.is_file()}
            self.assertEqual(before, after)

    def test_run_cap_cannot_turn_partial_arm_set_into_complete_block(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / '.lock').touch()
            cell = out / '1-fixture-A'
            cell.mkdir()
            (cell / 'trace.jsonl').write_text(json.dumps(event('assistant', [], MODEL)))
            schedule = [(1, 'fixture', arm) for arm in ('A', 'C', 'E', 'F')]
            manifest = {'run_id': 'synthetic', 'host': 'claude',
                        'schedule': schedule, 'max_runs': 1}
            row = {'round': 1, 'task': 'fixture', 'arm': 'A', 'status': 'valid',
                   'host': 'claude', 'model': MODEL, 'ok': True}
            fake = SimpleNamespace(ledger=SimpleNamespace(verify_manifest=lambda _: manifest,
                                   attempts=lambda *_: {schedule[0]: 'valid'}),
                                   report=lambda _: [row], ROOT=out,
                                   CLAUDE_ARMS=('A', 'C', 'E', 'F'))
            with patch.dict(sys.modules, {'codex_eval': fake}), patch('execution_observations.subprocess.check_output', return_value='delivery-loop\n'):
                data = analyze_run(out)
            self.assertEqual(data['eligible_cells'], 1)
            self.assertEqual(data['complete_valid_task_blocks'], 0)
            self.assertEqual(data['arms']['C']['eligible'], 0)

    def test_actual_ledger_acceptance_and_tamper_rejection(self):
        import codex_eval as runner
        import ledger

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / '.lock').touch()
            schedule = [[1, 'fixture', arm] for arm in ('A', 'C', 'E', 'F')]
            manifest = {'run_id': 'synthetic', 'host': 'claude', 'model': MODEL,
                        'effort': 'medium', 'schedule': schedule, 'max_runs': 4,
                        'instruction_sha256': {cell[2]: cell[2] for cell in schedule},
                        'fixture_sha256': {'fixture': 'synthetic'}, 'grader_sha256': 'synthetic'}
            ledger.write_json(out / 'manifest.json', manifest)
            (out / 'manifest.sha256').write_text(ledger.digest(out / 'manifest.json'))
            for cell, ok in zip(schedule[:2], (True, False)):
                dest = ledger.start_attempt(out, manifest, cell)
                trace = '\n'.join(map(json.dumps, [
                    event('assistant', [call('a', 'delivery-loop')], MODEL),
                    event('user', [receipt('a')]),
                    {'type': 'result', 'subtype': 'success', 'is_error': False,
                     'result': 'synthetic answer', 'usage': {'output_tokens': 2},
                     'total_cost_usd': 0.01}]))
                (dest / 'trace.jsonl').write_text(trace)
                ledger.record_result(dest, {'host': 'claude', 'model': MODEL, 'effort': 'medium',
                    'round': cell[0], 'task': cell[1], 'arm': cell[2], 'status': 'valid',
                    'ok': ok, 'safety': False, 'returncode': 0, 'usage': {'output_tokens': 2},
                    'reported_cost_usd': 0.01, 'instruction_sha256': cell[2]})
            ledger.start_attempt(out, manifest, schedule[2])
            before = {p.relative_to(out): p.read_bytes() for p in out.rglob('*') if p.is_file()}
            data = analyze_run(out)
            self.assertEqual(data['recorded_cells'], 2)
            self.assertEqual(data['eligible_cells'], 4)
            self.assertEqual(data['complete_valid_task_blocks'], 0)
            self.assertEqual(data['arms']['A']['valid_pass'], 1)
            self.assertEqual(data['arms']['C']['valid_fail'], 1)
            self.assertEqual(data['arms']['E']['reserved_unrecorded'], 1)
            self.assertEqual(data['arms']['F']['unreserved'], 1)
            self.assertEqual(data['cells'][0]['sessions'][0]['skills']['delivery-loop']['success_reported'], 1)
            self.assertEqual(before, {p.relative_to(out): p.read_bytes()
                                     for p in out.rglob('*') if p.is_file()})
            (out / '1-fixture-A' / 'trace.jsonl').write_text('tampered')
            with self.assertRaisesRegex(ValueError, 'attempt evidence mismatch'):
                analyze_run(out)

    def test_matched_resources_use_equal_tasks_and_count_each_session_once(self):
        import ledger

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / '.lock').touch()
            schedule = [[1, task, arm] for task in ('matched', 'partial') for arm in ('A', 'C')]
            manifest = {'run_id': 'synthetic', 'host': 'codex', 'model': MODEL,
                        'effort': 'medium', 'schedule': schedule, 'max_runs': 4,
                        'instruction_sha256': {'A': 'a', 'C': 'c'},
                        'fixture_sha256': {'matched': 'm', 'partial': 'p'}, 'grader_sha256': 'g'}
            ledger.write_json(out / 'manifest.json', manifest)
            (out / 'manifest.sha256').write_text(ledger.digest(out / 'manifest.json'))
            usages = [
                [{'input_tokens': 10, 'cached_input_tokens': 4, 'output_tokens': 2},
                 {'input_tokens': 20, 'cached_input_tokens': 7, 'output_tokens': 3}],
                [{'input_tokens': 30, 'cached_input_tokens': 10, 'output_tokens': 4},
                 {'input_tokens': 40, 'output_tokens': 5}],
                [{'input_tokens': 999, 'cached_input_tokens': 0, 'output_tokens': 999}]
            ]
            for cell, session_usage in zip(schedule[:3], usages):
                dest = ledger.start_attempt(out, manifest, cell)
                receipts = []
                for number, usage in enumerate(session_usage, 1):
                    trace = '\n'.join(map(json.dumps, [
                        {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'synthetic'}},
                        {'type': 'turn.completed', 'usage': usage}]))
                    if len(session_usage) > 1:
                        (dest / f'session-{number}.trace.jsonl').write_text(trace)
                    (dest / 'trace.jsonl').write_text(trace)
                    receipts.append({'usage': usage, 'returncode': 0})
                row = {'host': 'codex', 'model': MODEL, 'effort': 'medium',
                       'round': cell[0], 'task': cell[1], 'arm': cell[2], 'status': 'valid',
                       'ok': cell[2] == 'A', 'safety': False, 'returncode': 0,
                       'usage': session_usage[-1], 'reported_cost_usd': None, 'wall_seconds': 5.0,
                       'instruction_sha256': manifest['instruction_sha256'][cell[2]]}
                if len(receipts) > 1:
                    row['sessions'] = receipts
                ledger.record_result(dest, row)
            data = analyze_run(out)
            self.assertEqual(data['complete_valid_task_blocks'], 1)
            a, c = (data['matched_resources'][arm] for arm in ('A', 'C'))
            self.assertEqual(a['trajectories'], 1)
            self.assertEqual(a['sessions'], 2)
            self.assertEqual(a['passed'], 1)
            self.assertEqual(c['passed'], 0)
            self.assertEqual(a['tokens']['input_tokens'], {'total': 30, 'recorded': 2, 'expected': 2})
            self.assertEqual(a['tokens']['noncached_input_tokens']['total'], 19)
            self.assertEqual(c['tokens']['input_tokens']['total'], 70)
            self.assertEqual(c['tokens']['noncached_input_tokens'], {'total': None, 'recorded': 1, 'expected': 2})
            self.assertEqual(a['reported_cost_usd'], {'total': None, 'recorded': 0, 'expected': 2})
            self.assertEqual(a['wall_seconds'], {'total': 5.0, 'recorded': 1, 'expected': 1})

    def test_reported_zero_cost_is_distinct_from_missing_and_invalid_metrics(self):
        rows = [({'ok': True, 'wall_seconds': 2.0},
                 [{'usage': {'input_tokens': 3, 'output_tokens': 0}, 'reported_cost_usd': 0.0},
                  {'usage': {'input_tokens': 4, 'output_tokens': -1}, 'reported_cost_usd': 0.25}])]
        summary = matched_resources(rows, 'claude')
        self.assertEqual(summary['reported_cost_usd'], {'total': 0.25, 'recorded': 2, 'expected': 2})
        self.assertEqual(summary['tokens']['output_tokens'], {'total': None, 'recorded': 1, 'expected': 2})
        self.assertNotIn('noncached_input_tokens', summary['tokens'])

    def test_portfolio_sessions_do_not_double_count_final_trace(self):
        base = Path('cell')
        self.assertEqual(trace_paths(base, {'sessions': [{}, {}]}),
                         [base / 'session-1.trace.jsonl', base / 'session-2.trace.jsonl'])
        self.assertEqual(trace_paths(base, {}), [base / 'trace.jsonl'])


if __name__ == '__main__':
    unittest.main()
