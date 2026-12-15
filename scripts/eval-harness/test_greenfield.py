import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from greenfield import GreenfieldTicketPortal, REFERENCE


class GreenfieldOracleTests(unittest.TestCase):
    def verify(self, source, expected):
        with tempfile.TemporaryDirectory() as repo:
            case = GreenfieldTicketPortal()
            case.setup(repo)
            if source is not None:
                case.reference(repo, source)
            self.assertEqual(case.check(repo)[0], expected)

    def test_reference_passes_and_untouched_fixture_fails(self):
        self.verify(REFERENCE, True)
        self.verify(None, False)

    def test_transient_storage_is_rejected(self):
        source = REFERENCE.replace(
            'const save = () => fs.writeFileSync(dataFile, JSON.stringify(tickets));',
            'const save = () => {};')
        self.assertNotEqual(source, REFERENCE)
        self.verify(source, False)

    def test_cross_account_reads_are_rejected(self):
        source = REFERENCE.replace('tickets.filter(ticket => ticket.owner === user).map(view)',
                                   'tickets.map(view)')
        self.assertNotEqual(source, REFERENCE)
        self.verify(source, False)


    @unittest.skipUnless(os.environ.get('AW_GREENFIELD_BROWSER') == '1',
                         'optional browser smoke needs Playwright and Chromium')
    def test_browser_oracle_rejects_missing_and_simulated_ui(self):
        with tempfile.TemporaryDirectory() as root:
            case = GreenfieldTicketPortal()
            for variant in ('reference', 'static', 'fake'):
                target = Path(root) / variant
                target.mkdir()
                case.reference(target)
                if variant == 'static':
                    (target / 'index.html').write_text('<!doctype html><h1>Support tickets</h1>')
                if variant == 'fake':
                    (target / 'app.js').write_text("""
document.querySelector('form').addEventListener('submit', event => {
  event.preventDefault();
  const item = document.createElement('li');
  item.textContent = event.currentTarget.elements.title.value + ' (open)';
  document.querySelector('ul').append(item);
});
""")
                self.assertTrue(case.check(target)[0], variant)
            result = subprocess.run(
                ['node', str(Path(__file__).with_name('greenfield_browser.cjs')), root],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
