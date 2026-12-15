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


if __name__ == '__main__':
    unittest.main()
