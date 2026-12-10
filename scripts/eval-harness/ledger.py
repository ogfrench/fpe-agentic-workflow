import fcntl
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone


EVIDENCE_FILES = ('trace.jsonl', 'stderr.txt', 'git-status.txt', 'changes.diff', 'grader-stderr.txt')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        temporary = path.parent / os.path.basename(stream.name)
        try:
            json.dump(value, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temporary, path)
            sync_directory(path.parent)
        finally:
            temporary.unlink(missing_ok=True)


def sync_directory(path):
    descriptor = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def read_json(path):
    return json.loads(path.read_text())


@contextmanager
def exclusive(out):
    with (out / '.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError('another process owns the execution directory') from error
        yield


def cell_directory(out, cell):
    return out / '-'.join(map(str, cell))


def verify_manifest(out):
    path = out / 'manifest.json'
    manifest = read_json(path)
    if 'run_id' in manifest and (out / 'manifest.sha256').read_text().strip() != digest(path):
        raise ValueError('execution manifest checksum mismatch')
    return manifest


def evidence_hashes(dest):
    hashes = {}
    session_files = sorted(path.name for path in dest.iterdir()
                           if re.fullmatch(r'session-[1-9][0-9]*(?:\.trace|\.stderr)?\.(?:json|jsonl|txt)',path.name))
    for name in (*EVIDENCE_FILES,'checkpoint.json',*session_files):
        path = dest / name
        if path.is_symlink():
            raise ValueError(f'evidence is a symlink: {name}')
        if path.is_file():
            hashes[name] = digest(path)
    return hashes


def result_hash(row):
    payload = {key:value for key,value in row.items() if key != 'result_sha256'}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def record_result(dest, row):
    row.update(attempt_sha256=digest(dest/'attempt.json'), evidence_sha256=evidence_hashes(dest))
    for name in row['evidence_sha256']:
        with (dest/name).open('rb') as stream:
            os.fsync(stream.fileno())
    row['result_sha256'] = result_hash(row)
    write_json(dest/'result.json',row)


def attempt_identity(out, manifest, cell):
    return {'run_id': manifest['run_id'], 'manifest_sha256': digest(out / 'manifest.json'),
            'cell': list(cell), 'instruction_sha256': manifest['instruction_sha256'][cell[2]],
            'fixture_sha256': manifest['fixture_sha256'][cell[1]],
            'grader_sha256': manifest['grader_sha256']}


def attempts(out, manifest, schedule):
    eligible = {cell_directory(out, cell).name: cell for cell in schedule}
    records = {}
    for path in out.iterdir():
        if path.is_symlink() or (path.is_dir() and path.name not in eligible):
            raise ValueError(f'unexpected execution entry: {path.name}')
        if not path.is_dir():
            continue
        cell = eligible[path.name]
        start = path / 'attempt.json'
        if not start.is_file():
            if any(path.iterdir()):
                raise ValueError(f'attempt metadata missing: {path.name}')
            records[cell] = 'interrupted_before_record'
            continue
        attempt = read_json(start)
        if any(attempt.get(key) != value for key, value in attempt_identity(out, manifest, cell).items()):
            raise ValueError(f'attempt metadata mismatch: {path.name}')
        result = path / 'result.json'
        if not result.exists():
            records[cell] = 'interrupted'
            continue
        row = read_json(result)
        if (row.get('attempt_sha256') != digest(start) or row.get('result_sha256') != result_hash(row)
                or row.get('evidence_sha256') != evidence_hashes(path)):
            raise ValueError(f'attempt evidence mismatch: {path.name}')
        if row.get('instruction_sha256') != attempt['instruction_sha256']:
            raise ValueError(f'result treatment mismatch: {path.name}')
        records[cell] = row['status']
    return records


def start_attempt(out, manifest, cell):
    dest = cell_directory(out, cell)
    dest.mkdir(mode=0o700)
    sync_directory(out)
    write_json(dest / 'attempt.json', {
        **attempt_identity(out, manifest, cell),
        'started_at': datetime.now(timezone.utc).isoformat(),
    })
    return dest
