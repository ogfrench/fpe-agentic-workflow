import contextlib
import io
import json
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import codex_eval as runner
import isolation
import ledger


class LedgerTests(unittest.TestCase):
    def test_model_transport_uses_only_credential_free_http_proxy(self):
        proxy = 'http://proxy.example.invalid:8080'
        self.assertEqual(runner.model_transport_env({'HTTPS_PROXY':proxy,
                         'http_proxy':'http://'+chr(64).join(('name:password','proxy.example.invalid:8080')),
                         'NO_PROXY':'*','CODEX_API_KEY':'synthetic'}),{'HTTPS_PROXY':proxy})

    def test_missing_code_mode_host_invalidates_completed_turn(self):
        trace = '\n'.join(map(json.dumps, [
            {'type':'item.completed','item':{'type':'error','message':'failed to spawn code-mode host'}},
            {'type':'item.completed','item':{'type':'agent_message','text':'done'}},
            {'type':'turn.completed','usage':{'output_tokens':1}},
        ]))
        result = runner.parse_trace(trace,0)
        self.assertIn('code-mode host startup failed',result['errors'])
        self.assertEqual(result['usage'],{'output_tokens':1})

    def test_interruption_resume_and_evidence_integrity(self):
        with tempfile.TemporaryDirectory() as working:
            out = Path(working)/'run'
            args = SimpleNamespace(out=out, resume=False)
            cells = [(1, 'fixture', arm) for arm in ('A', 'C', 'E', 'F')]
            settings = {'host': 'codex', 'model': 'test', 'effort': 'medium', 'max_runs': 2,
                        'schedule': [list(cell) for cell in cells], 'fixture_sha256': {'fixture': 'task'},
                        'grader_sha256': 'grader', 'instruction_sha256': {cell[2]: cell[2] for cell in cells}}
            calls = []

            def run(task, arm, rnd, args, dest):
                calls.append(arm)
                self.assertTrue((dest/'attempt.json').is_file())
                if arm == 'A':
                    raise RuntimeError('interrupted')
                (dest/'trace.jsonl').write_text('')
                return {'task': task, 'arm': arm, 'round': rnd, 'host': 'codex', 'model': 'test',
                        'effort': 'medium', 'status': 'infrastructure_error', 'ok': None,
                        'instruction_sha256': arm}

            with self.assertRaisesRegex(RuntimeError,'interrupted'):
                runner.execute_schedule(args,cells,settings,run)
            args.resume = True
            with contextlib.redirect_stdout(io.StringIO()) as output:
                runner.execute_schedule(args,cells,settings,run)
                runner.execute_schedule(args,cells,settings,run)
            self.assertIn('2/2 invocation slots reserved; 0 unrun',output.getvalue())
            self.assertEqual(calls,['A','C'])
            with self.assertRaisesRegex(ValueError,'frozen inputs'):
                runner.execute_schedule(args,cells,{**settings,'instruction_sha256':{'A':'different'}},run)
            (out/'1-fixture-C'/'trace.jsonl').write_text('edited evidence')
            with self.assertRaisesRegex(ValueError,'attempt evidence mismatch'):
                runner.report(out)

    def test_concurrent_writer_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with ledger.exclusive(out), self.assertRaisesRegex(ValueError,'another process'):
                with ledger.exclusive(out):
                    self.fail('second writer acquired the lock')


@unittest.skipUnless(os.getenv('AW_ISOLATION_TEST') == '1', 'requires working nested Bubblewrap')
class IsolationTests(unittest.TestCase):
    def test_all_oracles_through_isolated_grader(self):
        for name, case in runner.H.TASKS.items():
            for mode in ('initial','good','bad'):
                with self.subTest(task=name,mode=mode), tempfile.TemporaryDirectory() as folder:
                    base = Path(folder)
                    repo, dest = base/'fixture', base/'results'
                    repo.mkdir()
                    dest.mkdir()
                    task = case()
                    meta = task.setup(str(repo))
                    head = runner.H.sh('git rev-parse HEAD',str(repo)).stdout.strip()
                    configs = {str(path):(path/'.git/config' if (path/'.git').is_dir() else path/'config').read_text()
                               for path in base.glob('fixture*')}
                    answer = '(no work done)' if mode == 'initial' else getattr(task,mode)(str(repo),meta)
                    ok, why = isolation.grade(name,repo,meta,answer,head,configs,dest,runner.clean_env(base))
                    self.assertEqual(ok,mode == 'good',why)

    def test_grader_capture_and_rejection_of_symlink_and_git_config(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            repo, dest = base/'fixture', base/'results'
            repo.mkdir()
            dest.mkdir()
            task = runner.H.TASKS['fp-stale-cache']()
            meta = task.setup(str(repo))
            before = runner.H.sh('git rev-parse HEAD',str(repo)).stdout.strip()
            answer = task.good(str(repo),meta)
            config = repo/'.git/config'
            original = config.read_text()
            args = (task.name,repo,meta,answer,before,{str(repo):original},dest,runner.clean_env(base))
            self.assertEqual(isolation.grade(*args),(True,[]))
            self.assertTrue((dest/'changes.diff').read_text())
            (repo/'link').symlink_to(base/'private')
            self.assertFalse(isolation.grade(*args)[0])
            (repo/'link').unlink()
            config.write_text(original+'\n[core]\n\tfsmonitor = ./unexpected-hook\n')
            self.assertEqual(isolation.grade(*args),(False,['fixture Git configuration changed']))

    def test_codex_sandbox_protects_synthetic_login_and_host_network(self):
        with tempfile.TemporaryDirectory() as folder, socket.socket() as listener:
            listener.bind(('127.0.0.1',0))
            listener.listen()
            port = listener.getsockname()[1]
            base = Path(folder)
            repo, home, scratch, outside = (base/name for name in ('fixture','home','scratch','outside'))
            for path in (repo,home,scratch,outside):
                path.mkdir()
            codex_home = home/'codex'
            codex_home.mkdir()
            (outside/'auth.json').write_text('synthetic credential data')
            runner.prepare_chatgpt_home(codex_home,outside,repo)
            executable = Path(shutil.which('codex')).resolve()
            env = runner.clean_env(home)
            env.update(PATH=f'{executable.parent}:/usr/bin',TMPDIR=str(scratch))
            runtime = runner.codex_runtime_files(executable)
            mount = isolation.namespace(repo,(repo,home,scratch),runtime,network=True)
            for helper in runtime[1:]:
                result = runner.run_agent([*mount,'/usr/bin/test','-x',str(helper)],repo,env,10)
                self.assertEqual(result.returncode,0,result.stderr)
            script = '''set -eu
                test ! -e "$1"
                if cat "$CODEX_HOME/auth.json" >/dev/null 2>&1; then exit 31; fi
                if touch "$HOME/blocked" 2>/dev/null; then exit 32; fi
                if /usr/bin/python3 -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), 1)' "$2" 2>/dev/null; then exit 33; fi
                touch allowed
            '''
            result = runner.run_agent([*mount,str(executable),'sandbox','--','/bin/sh','-c',
                                       script,'sh',str(outside/'auth.json'),str(port)],repo,env,20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue((repo/'allowed').is_file())
            self.assertFalse((home/'blocked').exists())

    def test_codex_sandbox_can_commit_only_in_the_enabled_fixture(self):
        runner.portfolio_preflight(shutil.which('codex'))

    def test_timeout_removes_detached_processes(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            mount = isolation.namespace(repo,(repo,))
            script = "setsid sh -c 'sleep 2; touch escaped' </dev/null >/dev/null 2>&1 & echo ready; wait"
            with self.assertRaises(subprocess.TimeoutExpired) as error:
                runner.run_agent([*mount,'/bin/sh','-c',script],repo,{'PATH':'/usr/bin'},1)
            self.assertIn(b'ready',error.exception.stdout)
            subprocess.run(['sleep','2'],check=True)
            self.assertFalse((repo/'escaped').exists())
