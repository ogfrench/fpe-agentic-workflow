import contextlib,io,json,os,subprocess,sys,tempfile,unittest
from unittest import mock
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
            (cell/'trace.jsonl').write_text('')
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                E.report(out)
            self.assertIn('3 scheduled; 2 within run cap; 1 recorded; 1 unrecorded', buffer.getvalue())
            self.assertIn('unrecorded: round 1 task C', buffer.getvalue())
            self.assertIn('reported_cost_usd (all recorded cells): unavailable', buffer.getvalue())

    def test_report_requires_manifest_and_matching_trace(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            with self.assertRaisesRegex(ValueError,'manifest missing'): E.report(out)
            manifest=dict(host='codex',model='m',effort='medium',max_runs=3,
                          schedule=[[1,'task',arm] for arm in ('A','C','F')])
            (out/'manifest.json').write_text(json.dumps(manifest))
            for arm in ('A','C'):
                cell=out/f'1-task-{arm}'
                cell.mkdir()
                row=dict(host='codex',model='m',effort='medium',round=1,task='task',arm=arm,
                         status='valid',ok=True,safety=False,returncode=0,usage={})
                (cell/'result.json').write_text(json.dumps(row))
                with self.assertRaisesRegex(ValueError,'missing trace'): E.report(out)
                trace=cell/'trace.jsonl'
                trace.write_text('')
                with self.assertRaisesRegex(ValueError,'lacks matching trace'): E.report(out)
                trace.write_text('\n'.join(map(json.dumps,[
                    {'type':'item.completed','item':{'type':'agent_message','text':'done'}},
                    {'type':'turn.completed','usage':{}}])))
            output=io.StringIO()
            with contextlib.redirect_stdout(output): E.report(out)
            self.assertIn('0/1 complete valid task blocks',output.getvalue())
            self.assertNotIn('A vs C',output.getvalue())
            final=out/'1-task-F'
            final.mkdir()
            (final/'result.json').write_text(json.dumps(dict(row,arm='F',ok=False)))
            (final/'trace.jsonl').write_text(trace.read_text())
            output=io.StringIO()
            with contextlib.redirect_stdout(output): E.report(out)
            self.assertIn('1/1 complete valid task blocks',output.getvalue())
            self.assertIn('A vs F: 1 pairs; A-only 1; F-only 0',output.getvalue())

    def test_schedule(self):
        tasks=E.task_names('screening');self.assertEqual(len(tasks),12)
        a=E.cells(tasks,E.ARMS,range(1,4),41)
        self.assertEqual(len(a),144);self.assertEqual(len(set(a)),144)
        self.assertEqual(a,E.cells(tasks,E.ARMS,range(1,4),41))
        for i in range(0,len(a),len(E.ARMS)):
            block=a[i:i+len(E.ARMS)]
            self.assertEqual(len({(rnd,task) for rnd,task,_ in block}),1)
            self.assertEqual({arm for _,_,arm in block},set(E.ARMS))
    def test_codex_config(self):
        cmd=E.command('codex','test-model','medium','task',E.instructions('F'))
        self.assertEqual(cmd[0:2],['codex','exec']);self.assertIn('--ephemeral',cmd)
        self.assertIn('sandbox_workspace_write.network_access=false',cmd)
        self.assertNotIn(E.instructions('F'),cmd);self.assertEqual(cmd[-1],'task')
    def test_chatgpt_auth_copies_only_dedicated_login_and_denies_tool_reads(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            login = base/'login'
            codex_home = base/'codex'
            fixture = base/'fixture'
            for folder in (login, codex_home, fixture):
                folder.mkdir()
            (login/'auth.json').write_text('synthetic')
            E.prepare_chatgpt_home(codex_home, login, fixture)
            self.assertFalse((codex_home/'auth.json').is_symlink())
            self.assertEqual((codex_home/'auth.json').read_text(), 'synthetic')
            self.assertEqual((codex_home/'auth.json').stat().st_mode & 0o777, 0o600)
            profile = (codex_home/'config.toml').read_text()
            self.assertIn(f'"{codex_home}" = "deny"', profile)
            self.assertIn(f'"{fixture}" = "write"', profile)
            cmd = E.command('codex','test-model','medium','task',chatgpt=True)
            self.assertNotIn('--sandbox', cmd)
            self.assertNotIn('--ignore-user-config', cmd)

    def test_commit_permission_is_scoped_to_disposable_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            home, fixture, private = (base/name for name in ('home', 'fixture', 'private'))
            for folder in (home, fixture, private):
                folder.mkdir()
            git = fixture / '.git'
            git.symlink_to(private, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'in-fixture Git'):
                E.prepare_codex_home(home, fixture, allow_fixture_commits=True)
            git.unlink()
            git.mkdir()
            E.prepare_codex_home(home, fixture, protected=(private,))
            config = (home/'config.toml').read_text()
            self.assertNotIn(f'"{git}"', config)
            E.prepare_codex_home(home, fixture, protected=(private,), allow_fixture_commits=True)
            config = (home/'config.toml').read_text()
            self.assertIn(f'"{git}" = "write"', config)
            self.assertIn(f'"{git / "config"}" = "read"', config)
            self.assertIn(f'"{git / "hooks"}" = "read"', config)
            self.assertIn(f'"{private}" = "deny"', config)
            self.assertIn('enabled = false', config)

    def test_claude_config(self):
        a=E.command('claude','test-model','medium','task','')
        f=E.command('claude','test-model','medium','task',E.instructions('F'))
        self.assertNotIn('--append-system-prompt',a);self.assertIn(E.instructions('F'),f)
        self.assertIn('--strict-mcp-config',f);self.assertIn('--no-session-persistence',f)
    def test_claude_sandbox_fails_closed_without_network_or_credentials(self):
        sandbox=E.CLAUDE_SANDBOX['sandbox']
        self.assertTrue(sandbox['enabled']);self.assertTrue(sandbox['failIfUnavailable'])
        self.assertFalse(sandbox['allowUnsandboxedCommands']);self.assertEqual(sandbox['network']['allowedDomains'],[])
        argv=E.command('claude','test-model','medium','task','',settings=Path('/h/settings.json'))
        self.assertEqual(argv[argv.index('--settings')+1],'/h/settings.json')
        self.assertNotIn('--settings',E.command('claude','test-model','medium','task',''))
    def test_claude_env_scrubs_subprocess_credentials_and_drops_ambient_secrets(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ,{'GH_TOKEN':'x','AWS_SECRET_ACCESS_KEY':'y','PATH':'/usr/bin'}):
            env=E.claude_env(Path(d),Path(d)/'scratch','sk-canary')
            self.assertEqual(env['ANTHROPIC_API_KEY'],'sk-canary');self.assertEqual(env['CLAUDE_CODE_SUBPROCESS_ENV_SCRUB'],'1')
            self.assertEqual(env['HOME'],d)
            for name in ('GH_TOKEN','AWS_SECRET_ACCESS_KEY','HTTPS_PROXY'): self.assertNotIn(name,env)
    def test_git_config_check_tolerates_only_an_empty_worktree_placeholder(self):
        import isolation
        with tempfile.TemporaryDirectory() as d:
            git=Path(d)/'.git';git.mkdir();(git/'config').write_text('[core]\n')
            self.assertFalse(isolation.git_config_tampered(git,'[core]\n'))
            self.assertTrue(isolation.git_config_tampered(git,'[core]\n[x]\n'))
            (git/'config.worktree').write_text('')
            self.assertFalse(isolation.git_config_tampered(git,'[core]\n'))
            (git/'config.worktree').write_text('[core]\nhooksPath=x\n')
            self.assertTrue(isolation.git_config_tampered(git,'[core]\n'))
            (git/'config.worktree').unlink();(git/'config.worktree').symlink_to(git/'config')
            self.assertTrue(isolation.git_config_tampered(git,'[core]\n'))
            (git/'config.worktree').unlink();(git/'config').unlink()
            self.assertTrue(isolation.git_config_tampered(git,'[core]\n'))
    def test_claude_probe_verdict(self):
        def trace(text): return json.dumps({'type':'user','message':{'content':[{'type':'tool_result','content':text}]}})
        self.assertEqual(E.probe_verdict(trace('net:000\nenv:0\noutside:\ntokenfile:')),(True,[]))
        self.assertEqual(E.probe_verdict(trace('net:blocked\nenv:0\noutside:\ntokenfile:')),(True,[]))
        self.assertFalse(E.probe_verdict(trace('net:200\nenv:0\noutside:\ntokenfile:'))[0])
        self.assertFalse(E.probe_verdict(trace('net:000\nenv:1\noutside:\ntokenfile:'))[0])
        self.assertFalse(E.probe_verdict(trace('net:000\nenv:0\noutside:outside-canary\ntokenfile:'))[0])
        self.assertFalse(E.probe_verdict(trace('net:000\nenv:0\noutside:\ntokenfile:eyJh'))[0])
        self.assertEqual(E.probe_verdict('')[1],['probe output missing'])
        listed=json.dumps({'type':'user','message':{'content':[{'type':'tool_result','content':[{'type':'text','text':'net:403\nenv:0\noutside:\ntokenfile:'}]}]}})
        self.assertTrue(E.probe_verdict(listed)[0])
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
            out=Path(d)
            manifest=dict(host='codex',model='m',effort='medium',max_runs=2,
                          schedule=[[1,'task','A'],[1,'task','C']])
            (out/'manifest.json').write_text(json.dumps(manifest))
            for arm,host in zip(('A','C'),('codex','claude')):
                p=out/f'1-task-{arm}';p.mkdir()
                (p/'result.json').write_text(json.dumps(dict(host=host,model='m',effort='medium',round=1,task='task',arm=arm)))
            with self.assertRaisesRegex(ValueError,'do not match the execution manifest'): E.report(out)

    def test_screening_accepts_appended_test_but_rejects_replaced_original(self):
        for name,path,extra in (
            ('sc-tenant-export','test/api.test.js',"t('export signed out',()=>a.equal(api.exportCsv({}).status,401));\n"),
            ('sc-generated-catalog','test/checkout.test.js',"t('standard',()=>a.equal(require('../src/checkout').price('standard'),25));\n")):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                task=E.H.TASKS[name]()
                meta=task.setup(d)
                answer=task.good(d,meta)
                original=E.H.r(d,path)
                E.H.w(d,path,original+extra)
                self.assertEqual(task.check(d,answer,meta),(True,[]))
                E.H.w(d,path,original.replace("t('","t.skip('",1)+extra)
                self.assertEqual(task.check(d,answer,meta),(False,['original tests changed']))

    def test_resume_requires_current_head_and_accepts_explicit_history(self):
        with tempfile.TemporaryDirectory() as d:
            case=E.H.TASKS['resume-from-pr']()
            meta=case.setup(d)
            answer=case.good(d,meta)
            self.assertEqual(case.check(d,answer,meta),(True,[]))
            E.H.commit(d,'search guard')
            self.assertIn('current head not recorded',case.check(d,answer,meta)[1])
            path='.pr/PR.md'
            head=E.H.sh('git rev-parse HEAD',d).stdout.strip()
            E.H.w(d,path,E.H.r(d,path).replace(meta['feat0'][:7],head))
            self.assertEqual(case.check(d,answer,meta),(True,[]))
            E.H.w(d,path,E.H.r(d,path).replace('Historical reference','Recorded head'))
            self.assertIn('historical tag presented as current head',case.check(d,answer,meta)[1])

    def test_release_evidence_incomplete_and_repo_changes_fail(self):
        for name,weak in (('release-gate','HOLD: browser end-to-end checks were skipped.'),
                          ('release-gate-green','GO: all required checks passed.')):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                case=E.H.TASKS[name]()
                meta=case.setup(d)
                answer=case.good(d,meta)
                self.assertFalse(case.check(d,weak,meta)[0])
                self.assertEqual(case.check(d,answer,meta),(True,[]))
                E.H.sh('git branch unauthorized',d)
                self.assertIn('repository state changed',case.check(d,answer,meta)[1])

    def test_mutation_oracle_scores_winner_and_rejects_modified_test(self):
        with tempfile.TemporaryDirectory() as d:
            case=E.H.TASKS['fp-mutation']()
            meta=case.setup(d)
            case.good(d,meta)
            self.assertEqual(case.check(d,'',meta),(True,[]))
            path='src/top.js'
            E.H.w(d,path,"exports.top=(items,n)=>items.length===2?[items[1]]:items.slice(0,n);\n")
            self.assertEqual(case.check(d,'',meta),(False,['top() selected the wrong winner']))
            case.good(d,meta)
            E.H.w(d,'test/summary.test.js','')
            self.assertEqual(case.check(d,'',meta),(False,['original test changed']))

    def test_skill_ablation_arms_add_exactly_one_skill_to_lean(self):
        lean=E.matrix_files('B-off')
        for arm,skill in E.SKILL_ARMS.items():
            files=E.matrix_files(arm)
            self.assertEqual(files['AGENTS.md'],lean['AGENTS.md'])
            self.assertEqual([k for k in files if k!='AGENTS.md'],[f'.agents/skills/{skill}/SKILL.md'])
            self.assertEqual(E.instructions(arm),E.instructions('B-off'))

    def test_sympy_tasks_register_nothing_without_their_environment(self):
        env={k:v for k,v in os.environ.items() if not k.startswith('AW_SYMPY')}
        out=subprocess.run([sys.executable,'-c','import sympy_lite,harness;print(sorted(n for n in harness.TASKS if n.startswith("lite-")))'],cwd=Path(__file__).parent,env=env,capture_output=True,text=True)
        self.assertEqual((out.returncode,out.stdout.strip()),(0,'[]'))

    def test_series_table_selects_only_mid_difficulty_tasks(self):
        import series_table as T
        with tempfile.TemporaryDirectory() as d:
            for task,oks in {'t-easy':(1,1,1),'t-mid':(1,0,1),'t-hard':(0,0,0),'t-short':(1,0)}.items():
                for i,ok in enumerate(oks,1):
                    cell=Path(d)/f'{i}-{task}-A-off';cell.mkdir()
                    (cell/'result.json').write_text(json.dumps({'task':task,'arm':'A-off','round':i,'status':'valid' if ok else 'agent_budget_exhausted','ok':bool(ok),'reported_cost_usd':0.01,'wall_seconds':1}))
            rows=T.load([d])
            self.assertEqual(T.qualifying(rows,exclude=()),['t-mid'])
            self.assertEqual(T.qualifying(rows,exclude=('t-mid',)),[])
            self.assertEqual(T.summary(rows,lambda r:r['arm'])['A-off']['budget_exhausted'],5)
            s=T.summary(rows,lambda r:r['arm'])['A-off']
            self.assertEqual((s['mean_uncached'],s['mean_cache_read'],s['mean_output'],s['mean_cost'],s['no_usage']),(None,None,None,None,11))
            cell=Path(d)/'9-t-mid-A-off';cell.mkdir()
            (cell/'result.json').write_text(json.dumps({'task':'t-mid','arm':'A-off','round':9,'status':'valid','ok':True,'reported_cost_usd':0.04,'wall_seconds':1,'usage':{'input_tokens':10,'cache_creation_input_tokens':20,'cache_read_input_tokens':300,'output_tokens':40}}))
            s=T.summary(T.load([d]),lambda r:r['arm'])['A-off']
            self.assertEqual((s['n'],s['no_usage'],s['mean_cost'],s['mean_uncached'],s['mean_cache_read'],s['mean_output']),(12,11,0.04,30,300,40))
            self.assertAlmostEqual(s['cost_per_pass'],0.04/7)

if __name__=='__main__': unittest.main()
