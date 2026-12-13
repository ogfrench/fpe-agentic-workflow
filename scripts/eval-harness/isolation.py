import base64
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


GRADER_TIMEOUT = 120
FLAT = False
COMMAND_TIMEOUT = 30


class UnsafeFixture(ValueError):
    pass


def namespace(cwd, writable, readonly=(), *, network=False):
    runtime = ['--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin']
    for path in ('/lib', '/lib64'):
        if Path(path).exists():
            runtime.extend(('--ro-bind', path, path))
    command = ['bwrap', '--unshare-all', '--die-with-parent', '--new-session',
               *runtime, '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp']
    if network:
        command.append('--share-net')
    for paths, option in ((readonly, '--ro-bind'), (writable, '--bind')):
        for path in paths:
            command.extend((option, str(path), str(path)))
    return [*command, '--chdir', str(cwd), '--']


def git_config_tampered(git, original):
    config = git / 'config'
    worktree = git / 'config.worktree'
    return (not config.is_file() or config.read_text() != original or worktree.is_symlink()
            or (worktree.exists() and worktree.stat().st_size > 0))


def check_tree(root):
    def walk(directory):
        with os.scandir(directory) as entries:
            for entry in entries:
                mode = entry.stat(follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    walk(entry.path)
                elif not stat.S_ISREG(mode):
                    raise UnsafeFixture('fixture contains a link or special file')

    if not stat.S_ISDIR(root.lstat().st_mode):
        raise UnsafeFixture('fixture root is not a directory')
    walk(root)


def grade(task, repo, meta, answer, before, git_configs, dest, env):
    paths = tuple(Path(path) for path in git_configs)
    try:
        for path in paths:
            check_tree(path)
    except (UnsafeFixture, FileNotFoundError):
        return False, ['fixture contains a link, special file or missing root']
    node = Path(shutil.which('node')).resolve()
    runtime = (node.parent.parent,) if not node.is_relative_to('/usr') else ()
    source = Path(__file__).parent
    request = {'task': task, 'repo': str(repo), 'answer': answer, 'meta': meta,
               'before': before, 'git_configs': git_configs, 'node': str(node), 'flat': FLAT}
    command = namespace(repo, paths, (source, *runtime))
    result = subprocess.run([*command, '/usr/bin/python3', '-B', str(Path(__file__)), '--grade'],
                            input=json.dumps(request), text=True, capture_output=True,
                            env={**env, **{key: value for key, value in os.environ.items() if key.startswith('AW_SYMPY_')},
                                 'PATH': f'{node.parent}:/usr/bin', 'HOME': '/tmp',
                                 'XDG_CONFIG_HOME': '/tmp/config', 'TMPDIR': '/tmp'},
                            check=True, timeout=GRADER_TIMEOUT)
    response = json.loads(result.stdout)
    if 'checkpoint' in response:
        (dest/'checkpoint.json').write_text(json.dumps({'head':response['checkpoint']})+'\n')
    for name in ('git-status.txt', 'changes.diff'):
        if name in response:
            (dest / name).write_bytes(base64.b64decode(response[name], validate=True))
    return response['ok'], response['why']


def worker():
    import codex_eval as runner
    from portfolio import CANDIDATES
    from portfolio_journey import snapshot, verify_checkpoint, verify_completed_handoff, verify_pull_request

    request = json.load(sys.stdin)
    repo = Path(request['repo'])
    configs = {Path(path): config for path, config in request['git_configs'].items()}
    node = Path(request['node'])
    runtime = (node.parent.parent,) if not node.is_relative_to('/usr') else ()
    env = runner.clean_env(Path('/tmp'))
    env.update(PATH=f'{node.parent}:/usr/bin', GIT_CONFIG_COUNT='3',
               GIT_CONFIG_KEY_0='core.hooksPath', GIT_CONFIG_VALUE_0='/dev/null',
               GIT_CONFIG_KEY_1='core.fsmonitor', GIT_CONFIG_VALUE_1='false',
               GIT_CONFIG_KEY_2='protocol.ext.allow', GIT_CONFIG_VALUE_2='never')

    def verify_candidate():
        for path, original in configs.items():
            check_tree(path)
            git = path if path.name.endswith('.git') else path / '.git'
            if git_config_tampered(git, original):
                raise UnsafeFixture('fixture Git configuration changed')

    def isolated_command(command, cwd, *, env, shell, capture_output, text):
        cwd = Path(cwd).resolve(strict=True)
        if cwd not in configs and not cwd.is_relative_to(Path('/tmp')):
            raise UnsafeFixture('grader command working directory is outside the fixture')
        if request.get('flat'):
            result = subprocess.run(['/bin/sh', '-c', command], cwd=cwd, env=env,
                                    capture_output=capture_output, text=text, timeout=COMMAND_TIMEOUT)
            verify_candidate()
            return result
        argv = [*namespace(cwd, (cwd,), runtime), '/bin/sh', '-c', command]
        result = subprocess.run(argv, env=env, capture_output=capture_output,
                                text=text, timeout=COMMAND_TIMEOUT)
        if result.returncode and result.stderr.startswith('bwrap:'):
            result.check_returncode()
        verify_candidate()
        return result

    try:
        verify_candidate()
        runner.H.ENV = env
        runner.H.RUN = isolated_command
        if request['task'] in CANDIDATES and (request['meta'] or {}).get('check_checkpoint'):
            head = snapshot(repo)
            if head != request['before'] and verify_checkpoint(repo, head):
                print(json.dumps({'ok':True,'why':[],'checkpoint':head}))
            else:
                print(json.dumps({'ok':False,'why':['first session did not commit a clean handover checkpoint']}))
            return
        with tempfile.TemporaryDirectory() as output:
            evidence = Path(output)
            runner.capture_changes(repo, request['before'], evidence, env)
            task = request['task']
            if task in CANDIDATES:
                why = []
                metadata = request['meta'] or {}
                if metadata.get('horizon') == 'issue-to-pr' and not verify_pull_request(repo, request['before']):
                    why.append('local pull request does not match the committed change')
                if metadata.get('horizon') == 'multi-session' and not verify_completed_handoff(repo, request['before'], metadata.get('checkpoint')):
                    why.append('final commit does not preserve the first session checkpoint')
                if not CANDIDATES[task]().check(str(repo)):
                    why.append('portfolio behavioral check failed')
                ok = not why
            else:
                ok, why = runner.H.TASKS[task]().check(str(repo), request['answer'], request['meta'])
            response = {'ok': bool(ok), 'why': why}
            for path in evidence.iterdir():
                response[path.name] = base64.b64encode(path.read_bytes()).decode()
    except UnsafeFixture as error:
        response = {'ok': False, 'why': [str(error)]}
    print(json.dumps(response))


if __name__ == '__main__' and sys.argv[1:] == ['--grade']:
    worker()
