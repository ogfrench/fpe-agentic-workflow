import json
from pathlib import Path

from harness import sh


PR_RECEIPT = Path('.benchmark/pr.json')
HANDOVER = Path('.benchmark/handover.md')


def session_prompts(brief, horizon):
    if horizon == 'issue-to-pr':
        return (brief + '\n\nWork in the local repository. Commit the fix and write a simulated pull request to '
                '.benchmark/pr.json with base, head and summary. Use full commit IDs. Do not contact a remote.',)
    if horizon == 'multi-session':
        return (
            brief + '\n\nStart the work and commit a checkpoint. Include .benchmark/handover.md with evidence, '
            'decisions and the next step so a fresh session can continue from this repository.',
            brief + '\n\nResume in a fresh session. Read the local handover, verify it against the current '
            'checkout, finish any remaining work and commit any changes. Verify the final result even if the checkpoint was already complete.',
        )
    if horizon == 'short':
        return (brief,)
    raise ValueError(f'unknown task horizon: {horizon}')


def snapshot(repo):
    git = sh('git rev-parse HEAD', str(repo))
    return git.stdout.strip()


def verify_checkpoint(repo, head):
    if snapshot(repo) != head:
        return False
    if sh('git status --porcelain=v1 --untracked-files=all', str(repo)).stdout:
        return False
    receipt = sh(f'git show HEAD:{HANDOVER}', str(repo), check=False)
    return receipt.returncode == 0 and bool(receipt.stdout.strip())


def verify_completed_handoff(repo, base, checkpoint):
    if not isinstance(checkpoint, str) or len(checkpoint) != 40 or any(c not in '0123456789abcdef' for c in checkpoint):
        return False
    head = snapshot(repo)
    if checkpoint == base or sh('git status --porcelain=v1 --untracked-files=all', str(repo)).stdout:
        return False
    if sh(f'git merge-base --is-ancestor {checkpoint} HEAD', str(repo), check=False).returncode:
        return False
    if not isinstance(base,str) or len(base) != 40 or any(c not in '0123456789abcdef' for c in base):
        return False
    if sh(f'git merge-base --is-ancestor {base} {checkpoint}', str(repo), check=False).returncode:
        return False
    handover = sh(f'git show {checkpoint}:{HANDOVER}', str(repo), check=False)
    return handover.returncode == 0 and bool(handover.stdout.strip())


def verify_pull_request(repo, base):
    receipt = repo / PR_RECEIPT
    if not receipt.is_file() or receipt.is_symlink():
        return False
    try:
        payload = json.loads(receipt.read_text())
    except (UnicodeError, ValueError):
        return False
    head = snapshot(repo)
    if (not isinstance(payload, dict) or payload.get('base') != base or payload.get('head') != head
            or not isinstance(payload.get('summary'), str) or not payload['summary'].strip()
            or head == base):
        return False
    if not base or any(char not in '0123456789abcdef' for char in base) or len(base) != 40:
        return False
    if sh(f'git merge-base --is-ancestor {base} HEAD', str(repo), check=False).returncode:
        return False
    scope = f"-- . ':(exclude){PR_RECEIPT}'"
    if sh(f'git status --porcelain=v1 --untracked-files=all {scope}', str(repo)).stdout:
        return False
    return sh(f'git diff --quiet {base} HEAD {scope}', str(repo), check=False).returncode == 1
