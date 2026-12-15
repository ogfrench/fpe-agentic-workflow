import fcntl
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from execution_observations import analyze_run, observe_trace, trace_paths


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
            fake = SimpleNamespace(ledger=SimpleNamespace(verify_manifest=lambda _: {'run_id': 'synthetic', 'host': 'claude'}),
                                   report=lambda _: [row, {'status': 'infrastructure_error'}],
                                   ROOT=out, CLAUDE_ARMS=('A',))
            before = {p.relative_to(out): p.read_bytes() for p in out.rglob('*') if p.is_file()}
            with patch.dict(sys.modules, {'codex_eval': fake}), patch('execution_observations.subprocess.check_output', return_value='delivery-loop\n'):
                data = analyze_run(out, [MODEL])
                self.assertEqual(data['recorded_cells'], 2)
                self.assertEqual(data['excluded_invalid_cells'], 1)
                self.assertFalse(data['cells'][0]['ok'])
                self.assertEqual(data['cells'][0]['sessions'][0]['explicit_skill_calls'], 1)
                with (out / '.lock').open('r') as writer:
                    fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaises(BlockingIOError):
                        analyze_run(out)
            after = {p.relative_to(out): p.read_bytes() for p in out.rglob('*') if p.is_file()}
            self.assertEqual(before, after)

    def test_portfolio_sessions_do_not_double_count_final_trace(self):
        base = Path('cell')
        self.assertEqual(trace_paths(base, {'sessions': [{}, {}]}),
                         [base / 'session-1.trace.jsonl', base / 'session-2.trace.jsonl'])
        self.assertEqual(trace_paths(base, {}), [base / 'trace.jsonl'])


if __name__ == '__main__':
    unittest.main()
