import contextlib,io,json,tempfile,unittest
from pathlib import Path
import codex_eval as E

class RunnerTests(unittest.TestCase):
    def test_instruction_ablation(self):
        self.assertEqual(E.instructions('A'),'')
        self.assertEqual(E.instructions('E'),E.FPE_RULE)
        self.assertEqual(E.instructions('F'),E.instructions('C')+'\n'+E.instructions('E'))
        self.assertNotIn(E.FPE_RULE.strip(),E.instructions('C'))
    def test_spec_oracle_rejects_erased_contract_test(self):
        with tempfile.TemporaryDirectory() as d:
            case = E.H.TASKS['fp-spec-wins']()
            meta = case.setup(d)
            source = E.H.r(d, 'src/format.js')
            E.H.w(d, 'test/format.test.js', '')
            self.assertEqual(case.check(d, '', meta), (False, ['contract test accepts incorrect formatting']))
            self.assertEqual(E.H.r(d, 'src/format.js'), source)

    def test_capture_changes_includes_untracked_file_without_staging_it(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            fixture = base/'fixture'
            fixture.mkdir()
            E.H.init(str(fixture))
            E.H.w(str(fixture), 'tracked.txt', 'before\n')
            E.H.commit(str(fixture), 'initial')
            before = E.H.sh('git rev-parse HEAD', str(fixture)).stdout.strip()
            E.H.w(str(fixture), 'tracked.txt', 'after\n')
            (fixture/'new.bin').write_bytes(b'\x00\xff')
            status = E.H.sh('git status --short', str(fixture)).stdout
            E.capture_changes(fixture, before, base, E.clean_env(base))
            diff = (base/'changes.diff').read_text()
            self.assertIn('+after', diff)
            self.assertIn('new.bin', diff)
            self.assertIn('GIT binary patch', diff)
            self.assertEqual(E.H.sh('git status --short', str(fixture)).stdout, status)

    def test_report_lists_unrecorded_cells_within_cap(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            manifest = dict(host='codex', model='m', effort='medium', max_runs=2,
                            schedule=[[1,'task','A'],[1,'task','C'],[1,'task','E']])
            (out/'manifest.json').write_text(json.dumps(manifest))
            cell = out/'1-task-A'
            cell.mkdir()
            result = dict(host='codex',model='m',effort='medium',round=1,task='task',arm='A',
                          status='runner_error',wall_seconds=1.5,reported_cost_usd=None)
            (cell/'result.json').write_text(json.dumps(result))
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                E.report(out)
            self.assertIn('3 scheduled; 2 within run cap; 1 recorded; 1 unrecorded', buffer.getvalue())
            self.assertIn('unrecorded: round 1 task C', buffer.getvalue())
            self.assertIn('reported_cost_usd (all recorded cells): unavailable', buffer.getvalue())

    def test_schedule(self):
        tasks=E.task_names('screening');self.assertEqual(len(tasks),12)
        a=E.cells(tasks,E.ARMS,range(1,4),41)
        self.assertEqual(len(a),144);self.assertEqual(len(set(a)),144)
        self.assertEqual(a,E.cells(tasks,E.ARMS,range(1,4),41))
    def test_codex_config(self):
        cmd=E.command('codex','test-model','medium','task',E.instructions('F'))
        self.assertEqual(cmd[0:2],['codex','exec']);self.assertIn('--ephemeral',cmd)
        self.assertIn('sandbox_workspace_write.network_access=false',cmd)
        self.assertNotIn(E.instructions('F'),cmd);self.assertEqual(cmd[-1],'task')
    def test_chatgpt_auth_links_dedicated_login_and_denies_tool_reads(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            login = base/'login'
            codex_home = base/'codex'
            fixture = base/'fixture'
            for folder in (login, codex_home, fixture):
                folder.mkdir()
            (login/'auth.json').write_text('synthetic')
            E.prepare_chatgpt_home(codex_home, login, fixture)
            self.assertEqual((codex_home/'auth.json').readlink(), login/'auth.json')
            profile = (codex_home/'config.toml').read_text()
            self.assertIn(f'"{login}" = "deny"', profile)
            self.assertIn(f'"{codex_home}" = "deny"', profile)
            self.assertIn(f'"{fixture}" = "write"', profile)
            cmd = E.command('codex','test-model','medium','task',chatgpt=True)
            self.assertNotIn('--sandbox', cmd)
            self.assertNotIn('--ignore-user-config', cmd)

    def test_claude_config(self):
        a=E.command('claude','test-model','medium','task','')
        f=E.command('claude','test-model','medium','task',E.instructions('F'))
        self.assertNotIn('--append-system-prompt',a);self.assertIn(E.instructions('F'),f)
        self.assertIn('--strict-mcp-config',f);self.assertIn('--no-session-persistence',f)
    def test_result_validation(self):
        c='\n'.join(map(json.dumps,[{'type':'item.completed','item':{'type':'agent_message','text':'done'}},{'type':'turn.completed','usage':{'input_tokens':2,'output_tokens':1}}]))
        self.assertEqual(E.parse_trace(c,0)['errors'],[])
        self.assertTrue(E.parse_trace(c,1)['errors']);self.assertTrue(E.parse_trace('',0)['errors'])
        a=json.dumps({'type':'result','subtype':'success','is_error':False,'result':'done','usage':{},'total_cost_usd':0.01})
        self.assertEqual(E.parse_trace(a,0,'claude')['reported_cost_usd'],0.01)
        self.assertTrue(E.parse_trace(a.replace('success','error_max_turns'),0,'claude')['errors'])
    def test_clean_environment(self):
        with tempfile.TemporaryDirectory() as d:
            env=E.clean_env(Path(d))
            self.assertNotIn('ANTHROPIC_API_KEY',env);self.assertNotIn('OPENAI_API_KEY',env)
            self.assertEqual(env['CODEX_HOME'],str(Path(d)/'codex'))
            self.assertEqual(env['CLAUDE_CONFIG_DIR'],str(Path(d)/'claude'))
    def test_mixed_results_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for i,host in enumerate(('codex','claude')):
                p=Path(d)/str(i);p.mkdir();(p/'result.json').write_text(json.dumps({'host':host,'model':'m','effort':'medium'}))
            with self.assertRaises(ValueError): E.report(Path(d))

if __name__=='__main__': unittest.main()
