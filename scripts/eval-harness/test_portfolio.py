import os
import tempfile
import unittest
from pathlib import Path

import codex_eval as runner
import isolation
from harness import sh, tests_pass
from portfolio import BillingDownload, CatalogPublish, DeliveryOverride, DeliveryWindow, ImportRecovery, PublicAuditCutoff, PublicGeneratedInventory, ReceiptDelivery, RollbackRecovery, WriterRecovery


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
            insertion = """  if (download && !session.owner) return {status: 403};
  if (download) return {status: 200, headers: {'content-disposition': 'attachment'}, body: invoices};
"""
            source.write_text(baseline.replace('  return {status: 200', insertion + '  return {status: 200'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(self.check_candidate(case, repo))
            correct = insertion.replace('body: invoices}', 'body: invoices.filter(invoice => invoice.account === session.account)}')
            source.write_text(baseline.replace('  return {status: 200', correct + '  return {status: 200'))
            self.assertTrue(tests_pass(repo))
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
