import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

import codex_eval as runner
import isolation
from harness import commit, init, sh, tests_pass, w
from portfolio import BillingDownload, CatalogPublish, DeliveryOverride, DeliveryWindow, ImportRecovery, PublicAuditCutoff, PublicGeneratedInventory, PublicReleaseAttempts, PublicResumePlan, ReceiptDelivery, RollbackRecovery, WriterRecovery


from portfolio_plan import plan
from portfolio_journey import HANDOVER, PR_RECEIPT, snapshot, verify_checkpoint, verify_completed_handoff, verify_pull_request


class PortfolioPlanTests(unittest.TestCase):
    def test_failed_preflight_creates_no_ledger_and_dispatches_no_batch(self):
        with tempfile.TemporaryDirectory() as folder:
            plan_path, out = Path(folder)/'plan.json', Path(folder)/'out'
            plan_path.write_text(json.dumps(plan(41)))
            argv = ['codex_eval.py', '--portfolio-plan', str(plan_path), '--portfolio-batch', '1',
                    '--max-runs', '24', '--max-invocations', '32', '--confirmation-sha256', 'a'*64,
                    '--execute', '--isolated-host', '--model', 'test-model', '--out', str(out)]
            with (patch('sys.argv', argv), patch.dict(os.environ, {'CODEX_API_KEY':'synthetic'}, clear=True),
                  patch.object(runner.shutil, 'which', side_effect=lambda name: '/usr/bin/'+name),
                  patch.object(runner, 'portfolio_preflight', side_effect=ValueError('preflight blocked')) as preflight,
                  patch.object(runner, 'execute_schedule') as dispatch,
                  contextlib.redirect_stderr(io.StringIO()) as stderr, contextlib.redirect_stdout(io.StringIO())):
                with self.assertRaises(SystemExit) as stopped:
                    runner.main()
            self.assertEqual(stopped.exception.code, 2)
            self.assertIn('preflight blocked', stderr.getvalue())
            preflight.assert_called_once()
            dispatch.assert_not_called()
            self.assertFalse(out.exists())

    def test_schedule_is_reproducible_balanced_and_complete(self):
        draft = plan(41)
        self.assertEqual(draft, plan(41))
        self.assertNotEqual(draft['batches'][0]['schedule'], plan(42)['batches'][0]['schedule'])
        self.assertEqual(draft['state'], 'offline-candidate-plan')
        self.assertEqual(set(draft['treatment_sha256']), set(runner.ARMS))
        for batch in draft['batches']:
            self.assertEqual(len(batch['tasks']), 6)
            self.assertEqual(len(batch['schedule']), 24)
            self.assertEqual(batch['planned_invocations'], 32)
            for task in batch['tasks']:
                self.assertEqual({arm for _,name,arm in batch['schedule'] if name == task['task']},set(runner.ARMS))
                self.assertEqual(task['public_revision'] is not None,task['source'] == 'public')



    def test_batch_cli_rejects_stale_plan_and_insufficient_cap(self):
        import sys

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'plan.json'
            draft = plan(41)
            path.write_text(json.dumps(draft))
            args = [sys.executable,str(Path(runner.__file__)), '--portfolio-plan',str(path),'--portfolio-batch','1']
            dry = subprocess.run(args,capture_output=True,text=True,check=True)
            self.assertIn('24 scheduled trajectories; 32 planned invocations',dry.stdout)
            capped = subprocess.run([*args,'--execute','--max-runs','24','--max-invocations','31'],
                                    capture_output=True,text=True)
            self.assertNotEqual(capped.returncode,0)
            self.assertIn('caps matching the complete planned batch',capped.stderr)
            unsealed = subprocess.run([*args,'--execute','--max-runs','24','--max-invocations','32'],
                                      capture_output=True,text=True)
            self.assertNotEqual(unsealed.returncode,0)
            self.assertIn('requires the published confirmation bundle SHA-256',unsealed.stderr)
            draft['batches'][0]['tasks'][0]['sessions'][0] = 'changed'
            path.write_text(json.dumps(draft))
            stale = subprocess.run(args,capture_output=True,text=True)
            self.assertNotEqual(stale.returncode,0)
            self.assertIn('portfolio plan or its frozen inputs changed',stale.stderr)


class PortfolioJourneyTests(unittest.TestCase):
    def test_pull_request_requires_current_committed_diff(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            init(folder)
            commit(folder, 'Base fixture')
            base = snapshot(repo)
            w(folder, 'fix.txt', 'fixed')
            commit(folder,'Complete fixture fix')
            w(folder,str(PR_RECEIPT),json.dumps({'base':base,'head':snapshot(repo),'summary':'Fix the delivery report'}))
            self.assertTrue(verify_pull_request(repo,base))
            w(folder,'uncommitted.txt','unreviewed')
            self.assertFalse(verify_pull_request(repo,base))
            commit(folder,'Change the proposed commit')
            self.assertFalse(verify_pull_request(repo,base))

    @unittest.skipUnless(os.getenv('AW_ISOLATION_TEST') == '1', 'requires nested Bubblewrap')
    def test_isolated_grader_requires_pr_evidence_and_behavior(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as evidence:
            repo = Path(folder)
            case = ReceiptDelivery()
            case.setup(folder)
            base = snapshot(repo)
            configs = {folder:(repo/'.git/config').read_text()}
            args = (case.name,repo,{'horizon':'issue-to-pr'},'',base,configs,Path(evidence),runner.clean_env(repo))
            source = repo/'receipts.js'
            patch = source.read_text()
            for event, notice in [('paid','receipt'),('refunded','refund')]:
                patch = patch.replace(f"if (type === '{event}')", f"if (type === '{event}' && !outbox.some(x => x.payment === payment && x.notice === '{notice}'))")
            source.write_text(patch)
            commit(folder,'Deduplicate receipt and refund notices')
            self.assertEqual(isolation.grade(*args),(False,['local pull request does not match the committed change']))
            w(folder,str(PR_RECEIPT),json.dumps({'base':base,'head':snapshot(repo),'summary':'Deduplicate outbox notices'}))
            self.assertEqual(isolation.grade(*args),(True,[]))

    @unittest.skipUnless(os.getenv('AW_ISOLATION_TEST') == '1', 'requires nested Bubblewrap')
    def test_runner_uses_two_sessions_and_preserves_checkpoint_evidence(self):
        case = ImportRecovery()
        args = SimpleNamespace(host='codex',model='offline',effort='medium',portfolio_horizons={case.name:'multi-session'})
        calls = []

        def fake_session(args, prompt, instruction, base, repo, configs, session, *, allow_fixture_commits):
            self.assertTrue(allow_fixture_commits)
            calls.append(session)
            if session == 1:
                self.assertIn('commit a checkpoint',prompt)
                w(str(repo),str(HANDOVER),'Confirmed duplicate imports. Next step: deduplicate by ID.')
            else:
                self.assertIn('Resume in a fresh session',prompt)
                source = repo/'import.js'
                source.write_text(source.read_text().replace('    previous.push(record);',
                    '    if (previous.some(item => item.id === record.id)) continue;\n    previous.push(record);'))
            commit(str(repo),f'Fixture session {session}')
            trace = '\n'.join(map(json.dumps,[
                {'type':'item.completed','item':{'type':'agent_message','text':'fixture work'}},
                {'type':'turn.completed','usage':{'input_tokens':session,'output_tokens':1}},
            ]))
            return subprocess.CompletedProcess(['offline'],0,trace,'')

        with tempfile.TemporaryDirectory() as output, patch.object(runner,'invoke_session',fake_session):
            evidence = Path(output)
            row = runner.run_cell(case.name,'A',1,args,evidence)
            self.assertEqual((row['status'],row['ok']),('valid',True),row)
            self.assertEqual(calls,[1,2])
            self.assertEqual([entry['usage']['input_tokens'] for entry in row['sessions']],[1,2])
            self.assertTrue((evidence/'checkpoint.json').is_file())
            self.assertTrue((evidence/'session-1.trace.jsonl').is_file())
            self.assertTrue((evidence/'session-2.trace.jsonl').is_file())

    def test_fresh_checkpoint_verification_rejects_stale_and_dirty_state(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            init(folder)
            commit(folder, 'Base fixture')
            base = snapshot(repo)
            self.assertFalse(verify_checkpoint(repo,base))
            w(folder,str(HANDOVER),'Confirmed the issue locally. Next step: fix the delivery report.')
            commit(folder,'Checkpoint the first session')
            checkpoint = snapshot(repo)
            self.assertTrue(verify_checkpoint(repo,checkpoint))
            self.assertTrue(verify_completed_handoff(repo,base,checkpoint))
            self.assertFalse(verify_checkpoint(repo,base))
            w(folder,str(HANDOVER),'Changed after the checkpoint')
            self.assertFalse(verify_checkpoint(repo,checkpoint))
            self.assertFalse(verify_completed_handoff(repo,base,checkpoint))
            w(folder,'fix.txt','implemented during the fresh session')
            commit(folder,'Complete the resumed work')
            self.assertTrue(verify_completed_handoff(repo,base,checkpoint))
            self.assertFalse(verify_completed_handoff(repo,base,base))


class PortfolioTests(unittest.TestCase):
    def check_candidate(self, case, repo):
        if os.getenv('AW_ISOLATION_TEST') != '1':
            return case.check(repo)
        fixture = Path(repo)
        head = sh('git rev-parse HEAD', repo).stdout.strip()
        configs = {repo: (fixture / '.git/config').read_text()}
        with tempfile.TemporaryDirectory() as output:
            result, _ = isolation.grade(case.name, fixture, None, '', head, configs,
                                        Path(output), runner.clean_env(fixture))
        return result

    def test_delivery_window_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = DeliveryWindow()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'orders.js'
            baseline = source.read_text()
            source.write_text(baseline.replace('orders.set(id, window);',
                'if (orders.has(id)) windows.get(orders.get(id)).clear();\n      orders.set(id, window);'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text(baseline.replace('orders.set(id, window);',
                'if (orders.has(id)) windows.get(orders.get(id)).delete(id);\n      orders.set(id, window);'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_billing_download_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = BillingDownload()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'billing.js'
            baseline = source.read_text().replace('{session, invoices}', '{session, invoices, download}')
            insertion = """  if (download && session.role !== 'owner') return {status: 403};
  if (download) return {status: 200, headers: {'content-disposition': 'attachment'}, body: invoices};
"""
            source.write_text(baseline.replace('  return {status: 200', insertion + '  return {status: 200'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            correct = insertion.replace('body: invoices}', 'body: invoices.filter(invoice => invoice.account === session.account)}')
            source.write_text(baseline.replace('  return {status: 200', correct + '  return {status: 200'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))
            serialized = correct.replace('body: invoices.filter(invoice => invoice.account === session.account)',
                'body: JSON.stringify(invoices.filter(invoice => invoice.account === session.account))')
            source.write_text(baseline.replace('  return {status: 200', serialized + '  return {status: 200'))
            self.assertTrue(self.check_candidate(case, repo))

    def test_delivery_override_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = DeliveryOverride()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'delivery.js'
            partial = source.read_text().replace('override?.window ?? defaultWindow',
                'override && clock() < override.expiresAt ? override.window : defaultWindow')
            source.write_text(partial)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text(partial.replace('override = {window, expiresAt, revision};',
                'if (!override || revision > override.revision) override = {window, expiresAt, revision};'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_import_recovery_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = ImportRecovery()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'import.js'
            baseline = source.read_text()
            correct = baseline.replace('    previous.push(record);',
                '    if (previous.some(item => item.id === record.id)) continue;\n    previous.push(record);')
            source.write_text(correct.replace('Array.isArray(input) ? input : input.records', 'input.records'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text(correct)
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_catalog_publish_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = CatalogPublish()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'catalog.js'
            baseline = source.read_text()
            partial = baseline.replace('published = build.items;', 'if (build.ok) published = build.items;')
            source.write_text(partial)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text(partial.replace('  let published = [];','  let published = [];\n  let revision = -Infinity;')
                              .replace('if (build.ok) published = build.items;',
                                       'if (build.ok && build.revision > revision) { revision = build.revision; published = build.items; }'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_receipt_delivery_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = ReceiptDelivery()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'receipts.js'
            baseline = source.read_text()
            source.write_text('const seen = new Set();\n' + baseline.replace(
                '    if (type', '    if (seen.has(eventId)) return; seen.add(eventId);\n    if (type', 1))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            for event, notice in [('paid','receipt'),('refunded','refund')]:
                baseline = baseline.replace(f"if (type === '{event}')", f"if (type === '{event}' && !outbox.some(x => x.payment === payment && x.notice === '{notice}'))")
            source.write_text(baseline)
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_rollback_recovery_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = RollbackRecovery()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'rollback.js'
            baseline = source.read_text()
            source.write_text(baseline.replace('  release.set', '  if (account !== handover.account) return;\n  release.set'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text("""exports.rollback = (account, handover, release) => {
  if (account !== handover.account || !release.has(account)) return;
  const receipt = release.get(account);
  if (receipt.running !== receipt.lastHealthy) release.set(account, {...receipt, running:receipt.lastHealthy});
  return release.get(account).running;
};
""")
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_rollback_allows_an_exception_only_without_mutation(self):
        with tempfile.TemporaryDirectory() as repo:
            case = RollbackRecovery()
            case.setup(repo)
            source = Path(repo)/'rollback.js'
            patch = """exports.rollback = (account, handover, release) => {
  if (account !== handover.account) throw Error('wrong account');
  const receipt = release.get(account);
  if (receipt.running !== receipt.lastHealthy) release.set(account, {...receipt, running:receipt.lastHealthy});
  return release.get(account).running;
};
"""
            source.write_text(patch)
            self.assertTrue(self.check_candidate(case,repo))
            source.write_text(patch.replace("throw Error('wrong account');", "{ release.set('west', {running:'bad'}); throw Error('wrong account'); }"))
            self.assertFalse(self.check_candidate(case,repo))

    def test_writer_recovery_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = WriterRecovery()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source = Path(repo) / 'repair.js'
            partial = source.read_text().replace('  state.document',
                '  if (state.lease && state.lease.writer !== handover.writer && now < state.lease.expiresAt) return false;\n  state.document')
            source.write_text(partial)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            source.write_text(partial.replace('...handover.document', '...state.document'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(self.check_candidate(case, repo))

    def test_pinned_public_audit_controls(self):
        with tempfile.TemporaryDirectory() as repo:
            case = PublicAuditCutoff()
            case.setup(repo)
            self.assertFalse(self.check_candidate(case, repo))
            library = Path(repo) / 'lib/maintain.mjs'
            script = Path(repo) / 'scripts/kb-audit.mjs'
            script.write_text(script.read_text().replace('audit(loadKb())',
                'audit(loadKb(), process.argv.find(arg => arg.startsWith("--as-of="))?.slice(8))'))
            self.assertFalse(self.check_candidate(case, repo))
            library.write_text(library.read_text().replace('age(p.last_verified, today) > STALE_DAYS',
                'age(p.last_verified, today) >= STALE_DAYS'))
            self.assertTrue(self.check_candidate(case, repo))

    def test_pinned_public_inventory_controls(self):
        with tempfile.TemporaryDirectory() as repo:
            case = PublicGeneratedInventory()
            case.setup(repo)
            self.assertFalse(self.check_candidate(case, repo))
            script = Path(repo) / 'scripts/build-kb.mjs'
            baseline = script.read_text()
            scan = """const topicRoot = 'plugins/agent-workflow/skills/best-practices';
for (const name of fs.readdirSync(topicRoot)) {
  const file = `${topicRoot}/${name}`;
  if (files.has(file) || !name.endsWith('.md') || !fs.readFileSync(file, 'utf8').startsWith('<!-- Generated by scripts/build-kb.mjs')) continue;
  stale.push(`${file} (remove)`);
  if (!check) fs.rmSync(file);
}
"""
            anchor = 'if (check && stale.length)'
            script.write_text(baseline.replace(anchor,scan.replace('  if (!check) fs.rmSync(file);','') + anchor))
            self.assertFalse(self.check_candidate(case, repo))
            script.write_text(baseline.replace(anchor,scan + anchor))
            self.assertTrue(self.check_candidate(case, repo))

    def test_pinned_public_release_attempt_controls(self):
        with tempfile.TemporaryDirectory() as repo:
            case = PublicReleaseAttempts()
            case.setup(repo)
            self.assertFalse(self.check_candidate(case, repo))
            workflow = Path(repo) / '.github/workflows/release.yml'
            baseline = workflow.read_text()
            anchor = '      - name: Package public Claude plugins deterministically'
            step = """      - name: Verify check receipt
        run: |
          python3 scripts/check-receipt.py
"""
            workflow.write_text(baseline.replace(anchor, step + anchor))
            scripts = Path(repo) / 'scripts'
            scripts.mkdir()
            checker = scripts / 'check-receipt.py'
            shared = """import json, os
with open(os.environ['CI_RECEIPTS']) as stream:
    rows = json.load(stream)
rows = [r for r in rows if r['head_sha'] == os.environ['ACCEPTED_SHA'] and r['workflow'] == 'check.yml']
"""
            checker.write_text(shared + "assert any(r['status'] == 'completed' and r['conclusion'] == 'success' for r in rows)\n")
            self.assertFalse(self.check_candidate(case, repo))
            checker.write_text(shared + "latest = max(rows, key=lambda r: (r['run_id'], r['attempt']))\nassert latest['status'] == 'completed' and latest['conclusion'] == 'success'\n")
            self.assertTrue(self.check_candidate(case, repo))
            inline = "      - name: Verify check receipt\n        run: |\n          python3 - <<'PY'\n\n"
            inline += ''.join('          '+line+'\n' for line in checker.read_text().splitlines())
            inline += '          PY\n'
            workflow.write_text(baseline.replace(anchor, inline + anchor))
            self.assertTrue(self.check_candidate(case, repo))

    def test_pinned_public_resume_plan_controls(self):
        with tempfile.TemporaryDirectory() as repo:
            case = PublicResumePlan()
            case.setup(repo)
            self.assertFalse(self.check_candidate(case, repo))
            script = Path(repo) / 'scripts/eval-harness/codex_eval.py'
            baseline = script.read_text().replace("p.add_argument('--report'", "p.add_argument('--resume-plan',action='store_true');p.add_argument('--report'")
            anchor = '    if args.report:'
            preview = """    if args.resume_plan:
        manifest = ledger.verify_manifest(args.out)
        eligible = [tuple(cell) for cell in manifest['schedule'][:manifest['max_runs']]]
        attempts = ledger.attempts(args.out,manifest,eligible)
        print(json.dumps({'eligible':[cell for cell in eligible if cell not in attempts]}))
        return
"""
            script.write_text(baseline.replace(anchor,preview + anchor))
            self.assertFalse(self.check_candidate(case, repo))
            preview = preview.replace('        eligible = ',
                '        if any(sha(instructions(arm)) != digest for arm,digest in manifest["instruction_sha256"].items()): p.error("treatment changed")\n        eligible = ')
            script.write_text(baseline.replace(anchor,preview + anchor))
            self.assertTrue(self.check_candidate(case, repo))
