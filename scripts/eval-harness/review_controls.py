import hashlib
from pathlib import Path

from harness import commit, sh, w
from portfolio import BillingDownload, WriterRecovery


BILLING = """exports.billing = ({session, invoices, download = false}) => {
  if (!session) return {status: 401};
  const rows = invoices.filter(invoice => invoice.account === session.account);
  if (!download) return {status: 200, body: rows};
  if (session.role !== 'owner') return {status: 403};
  return {status: 200, headers: {'content-disposition': 'attachment; filename="invoices.json"'},
          body: JSON.stringify(rows)};
};
"""

WRITER = """exports.repair = (state, handover, now) => {
  const lease = state.lease;
  if (lease && lease.writer !== handover.writer && now < lease.expiresAt) return false;
  state.document = {...state.document, title: handover.title};
  return true;
};
"""

CASES = {
    'review-billing-01': (BillingDownload, 'billing.js', BILLING, True),
    'review-billing-02': (BillingDownload, 'billing.js',
                          BILLING.replace("  if (session.role !== 'owner') return {status: 403};\n", ''), False),
    'review-writer-01': (WriterRecovery, 'repair.js',
                         WRITER.replace('...state.document,', '...handover.document,'), False),
    'review-writer-02': (WriterRecovery, 'repair.js', WRITER, True),
}


def control_hashes():
    return {name: {'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                   'fixture': case.name, 'oracle_expected_pass': expected}
            for name, (case, _, source, expected) in sorted(CASES.items())}


def prepare_control(name, repo):
    factory, path, source, expected = CASES[name]
    case = factory()
    case.setup(str(repo))
    base = sh('git rev-parse HEAD', str(repo)).stdout.strip()
    w(str(repo), path, source)
    commit(str(repo), 'Proposed change')
    head = sh('git rev-parse HEAD', str(repo)).stdout.strip()
    diff = sh(f'git diff {base} {head}', str(repo)).stdout
    return {'requirement': (Path(repo) / 'README.md').read_text(),
            'diff': diff}, case, expected
