import argparse
import inspect
import json
from collections import Counter
from pathlib import Path

import codex_eval as runner
import ledger
from portfolio import CANDIDATES
from portfolio_journey import session_prompts


BATCHES = (
    (
        ('p1-delivery-window', 'synthetic', 'short'),
        ('p1-import-recovery', 'synthetic', 'multi-session'),
        ('p1-public-audit-cutoff', 'public', 'short'),
        ('p1-public-release-attempts', 'public', 'issue-to-pr'),
        ('p1-receipt-delivery', 'incident', 'issue-to-pr'),
        ('p1-rollback-recovery', 'incident', 'multi-session'),
    ),
    (
        ('p1-billing-download', 'synthetic', 'short'),
        ('p1-delivery-override', 'synthetic', 'issue-to-pr'),
        ('p1-public-generated-inventory', 'public', 'issue-to-pr'),
        ('p1-public-resume-plan', 'public', 'multi-session'),
        ('p1-catalog-publish', 'incident', 'short'),
        ('p1-writer-recovery', 'incident', 'multi-session'),
    ),
)


def plan(seed):
    names = [name for batch in BATCHES for name, _, _ in batch]
    if Counter(names) != Counter(CANDIDATES.keys()):
        raise ValueError('every candidate must occur in exactly one batch')
    batches = []
    for batch_id, batch in enumerate(BATCHES, 1):
        if (Counter(source for _, source, _ in batch) != {'synthetic': 2, 'public': 2, 'incident': 2}
                or Counter(horizon for _, _, horizon in batch) != {'short': 2, 'issue-to-pr': 2, 'multi-session': 2}):
            raise ValueError(f'batch {batch_id} is unbalanced')
        tasks = []
        for name, source, horizon in batch:
            candidate = CANDIDATES[name]
            tasks.append({'task': name, 'source': source, 'planned_horizon': horizon,
                          'public_revision': getattr(candidate, 'revision', None),
                          'sessions': [runner.sha(prompt) for prompt in session_prompts(candidate.prompt,horizon)],
                          'candidate_sha256': runner.sha(inspect.getsource(candidate))})
        batches.append({'batch': batch_id, 'tasks': tasks,
                        'planned_invocations': len(runner.ARMS) * sum(len(task['sessions']) for task in tasks),
                        'schedule': runner.cells([name for name, _, _ in batch], runner.ARMS, (1,), seed + batch_id - 1)})
    root = Path(__file__).parent
    return {'state': 'offline-candidate-plan', 'seed': seed,
            'inputs_sha256': {name: ledger.digest(root/name) for name in
                              ('portfolio.py','portfolio_plan.py','portfolio_journey.py','test_portfolio.py','isolation.py','codex_eval.py')},
            'treatment_sha256': {arm: runner.sha(runner.instructions(arm)) for arm in runner.ARMS},
            'batches': batches}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Print the candidate portfolio plan. No model calls.')
    parser.add_argument('--seed', type=int, default=41)
    print(json.dumps(plan(parser.parse_args().seed), indent=2))
