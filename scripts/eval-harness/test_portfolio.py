import tempfile
import unittest
from pathlib import Path

from harness import tests_pass
from portfolio import DeliveryWindow


class PortfolioTests(unittest.TestCase):
    def test_delivery_window_control_variants(self):
        with tempfile.TemporaryDirectory() as repo:
            case = DeliveryWindow()
            case.setup(repo)
            self.assertTrue(tests_pass(repo))
            self.assertFalse(case.check(repo))
            source = Path(repo) / 'orders.js'
            baseline = source.read_text()
            source.write_text(baseline.replace('orders.set(id, window);',
                'if (orders.has(id)) windows.get(orders.get(id)).clear();\n      orders.set(id, window);'))
            self.assertTrue(tests_pass(repo))
            self.assertFalse(case.check(repo))
            source.write_text(baseline.replace('orders.set(id, window);',
                'if (orders.has(id)) windows.get(orders.get(id)).delete(id);\n      orders.set(id, window);'))
            self.assertTrue(tests_pass(repo))
            self.assertTrue(case.check(repo))
