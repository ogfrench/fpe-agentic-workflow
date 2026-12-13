import argparse,hashlib,inspect,itertools,json,os,random,shutil,signal,socket,subprocess,tempfile,time,uuid
from pathlib import Path
from urllib.parse import urlsplit
import harness as H
import heldout,skillval,fpe,screening,sympy_lite
import ledger
import isolation

ROOT=Path(__file__).resolve().parents[2]
ARMS=('A','C','E','F')
TREATMENTS=json.loads(Path(__file__).with_name('sympy_treatments.json').read_text())
MATRIX_ARMS=tuple(f'{a}-{t}' for a in 'ABCELF' for t in ('off','rules','upstream'))
NATIVE_ARMS=tuple(f'{a}-native' for a in 'ABCELF')
SKILL_ARMS={'B-dl':'delivery-loop','B-ts':'test-strategy','B-sc':'session-continuity'}
CLAUDE_ARMS=ARMS+MATRIX_ARMS+NATIVE_ARMS+tuple(SKILL_ARMS)
PONYTAIL_ROOT=Path(os.environ.get('AW_PONYTAIL_ROOT','/nonexistent'))

def matrix_files(arm):
    if arm in SKILL_ARMS:
        base=matrix_files('B-off')
        keep={k:v for k,v in matrix_files('L-off').items() if k.startswith('.agents/skills/') and Path(k).parent.name==SKILL_ARMS[arm]}
        return {**base,**keep}
    a,t=arm.split('-')
    t='off' if t=='native' else t
    return {k:TREATMENTS['texts'][h] for k,h in TREATMENTS['arms'][a][t].items()}
CONFIG=Path(__file__).with_name('host_configs.json')
HOSTS=json.loads(CONFIG.read_text())
FPE_RULE='Frame first: state the outcome and the proof you will accept. Propose the smallest sound change. Evaluate against behavior; reframe if the evidence disagrees.\n'

def sha(text): return hashlib.sha256(text.encode()).hexdigest()

def instructions(arm,root=ROOT,repo=None,task='lite-sympy-20049'):
    if arm in MATRIX_ARMS+NATIVE_ARMS+tuple(SKILL_ARMS):
        if arm.endswith('-upstream') and task!='lite-sympy-20049':
            base=matrix_files(arm.split('-')[0]+'-off').get('AGENTS.md','')
            return base+(upstream_text(repo) if repo is not None else '\n[captured at task start]')
        return matrix_files(arm).get('AGENTS.md','')
    kernel='\n\n'.join((root/p).read_text().strip() for p in ('project/standing-instructions.md','user/rules/pr-progress.md'))+'\n'
    return {'A':'','C':kernel,'E':FPE_RULE,'F':kernel+'\n'+FPE_RULE}[arm]

def task_names(suite):
    return screening.SCREENING if suite=='screening' else tuple(n for n in H.TASKS if suite=='all' or n.startswith('fp-'))

def cells(tasks,arms,rounds,seed):
    rng=random.Random(seed)
    blocks=list(itertools.product(rounds,tasks))
    rng.shuffle(blocks)
    return [(rnd,task,arm) for rnd,task in blocks for arm in rng.sample(list(arms),len(arms))]

def clean_env(home):
    env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','TZ') if k in os.environ}
    env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'),CODEX_HOME=str(home/'codex'),CLAUDE_CONFIG_DIR=str(home/'claude'),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_AUTHOR_NAME='eval',GIT_AUTHOR_EMAIL='eval',GIT_COMMITTER_NAME='eval',GIT_COMMITTER_EMAIL='eval')
    return env

def codex_runtime_files(executable):
    helpers = ('codex-code-mode-host','codex-exec-server')
    return (executable,*(path for name in helpers if (path:=executable.with_name(name)).is_file()))


def model_transport_env(environ):
    transport = {}
    for key in ('HTTPS_PROXY','HTTP_PROXY','https_proxy','http_proxy'):
        value = environ.get(key)
        if value:
            proxy = urlsplit(value)
            if (proxy.scheme in ('http','https') and proxy.hostname and proxy.username is None
                    and proxy.password is None and proxy.path in ('','/') and not proxy.query and not proxy.fragment):
                transport[key] = value
    return transport


def prepare_codex_home(codex_home, fixture, protected=(), *, allow_fixture_commits=False):
    paths = {':root': 'read', str(fixture): 'write',
             str(codex_home): 'deny',
             **{str(path): 'deny' for path in protected}}
    if allow_fixture_commits:
        git = fixture / '.git'
        if git.is_symlink() or not git.is_dir():
            raise ValueError('commit-capable sessions require an in-fixture Git directory')
        paths.update({str(git): 'write', str(git / 'config'): 'read', str(git / 'hooks'): 'read'})
    settings = ['default_permissions = "eval"', 'approval_policy = "never"',
                'cli_auth_credentials_store = "file"', 'web_search = "disabled"', '[permissions.eval.filesystem]']
    settings.extend(f'{json.dumps(path)} = "{access}"' for path,access in paths.items())
    settings.extend(('[permissions.eval.network]', 'enabled = false'))
    (codex_home/'config.toml').write_text('\n'.join(settings)+'\n')


def prepare_chatgpt_home(codex_home, login_home, fixture, protected=(), *, allow_fixture_commits=False):
    auth=codex_home/'auth.json'
    auth.touch(mode=0o600,exist_ok=False)
    shutil.copyfile(login_home/'auth.json',auth)
    prepare_codex_home(codex_home,fixture,protected,allow_fixture_commits=allow_fixture_commits)


def command(host,model,effort,prompt,text='',chatgpt=False,settings=None):
    cfg=HOSTS[host];cmd=[cfg['executable'],*cfg['args']]
    if host=='codex':
        if chatgpt:
            cmd = [cfg['executable'], 'exec', '--json', '--ephemeral', '-c',
                   'shell_environment_policy.inherit="core"', '-c',
                   'shell_environment_policy.exclude=["*KEY*","*TOKEN*","*PROXY*"]']
        cmd+=['-m',model,'-c',f'model_reasoning_effort="{effort}"']
    else:
        cmd+=['--model',model,'--effort',effort,'--mcp-config','{"mcpServers":{}}']
        if settings: cmd+=['--settings',str(settings)]
        if text: cmd+=['--append-system-prompt',text]
    return cmd+['--',prompt]

def parse_trace(text,code,host='codex'):
    messages=[];usage=None;errors=[];completed=0;cost=None
    for line in text.splitlines():
        try: event=json.loads(line)
        except json.JSONDecodeError: errors.append('non-json stdout');continue
        if not isinstance(event,dict): errors.append('non-object trace event');continue
        kind=event.get('type')
        if host=='codex':
            if kind in ('error','turn.failed'): errors.append(kind)
            item=event.get('item') or {}
            if (kind=='item.completed' and item.get('type')=='error'
                    and 'failed to spawn code-mode host' in item.get('message','')):
                errors.append('code-mode host startup failed')
            if kind=='item.completed' and event.get('item',{}).get('type')=='agent_message': messages.append(event['item'].get('text',''))
            if kind=='turn.completed': completed+=1;usage=event.get('usage')
        elif kind=='result':
            completed+=1;usage=event.get('usage');messages.append(event.get('result') or '');cost=event.get('total_cost_usd')
            if event.get('is_error') or event.get('subtype')!='success': errors.append('claude result error')
    if code or completed!=1 or not messages or not isinstance(messages[-1],str) or not messages[-1].strip() or not isinstance(usage,dict): errors.append('incomplete execution')
    return {'answer':messages[-1] if messages else '', 'usage':usage, 'errors':errors, 'reported_cost_usd':cost}

def as_text(value): return value.decode(errors='replace') if isinstance(value,bytes) else value or ''

def capture_changes(repo, before, dest, env):
    def git(*args, environment=env):
        return subprocess.run(['git', *args], cwd=repo, env=environment,
                              check=True, capture_output=True).stdout

    git_status = git('status', '--short', '--branch', '--untracked-files=all')
    (dest/'git-status.txt').write_bytes(git_status)
    with tempfile.TemporaryDirectory(prefix='eval-index-') as index_dir:
        temporary_env = dict(env, GIT_INDEX_FILE=str(Path(index_dir)/'index'))
        git('read-tree', before, environment=temporary_env)
        git('add', '--all', '--', '.', environment=temporary_env)
        patch = git('diff', '--cached', '--binary', '--no-ext-diff', before,
                    environment=temporary_env)
    (dest/'changes.diff').write_bytes(patch)


def run_agent(argv, cwd, env, timeout):
    with subprocess.Popen(argv, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)


def trace_failure(parsed, host, stdout):
    if host == 'claude':
        for line in stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get('type') == 'result' and event.get('subtype') == 'error_max_turns':
                return 'agent_budget_exhausted'
    return 'infrastructure_error'


CLAUDE_SANDBOX={'sandbox':{'enabled':True,'failIfUnavailable':True,'autoAllowBashIfSandboxed':True,
                            'allowUnsandboxedCommands':False,'network':{'allowedDomains':[]}}}

REDUCED_DROP=('GH_','GITHUB_','AWS_','CLOUDSDK','UNSPLASH','DOCKER','NPM_','GOOGLE','AZURE','GIT_','SSH_','GCLOUD','CLAUDE_CODE_MESSAGING')

def reduced_env(home,scratch):
    env={k:v for k,v in os.environ.items() if not k.startswith(REDUCED_DROP)}
    env.update({k:v for k,v in clean_env(home).items() if k!='PATH'})
    env.update(TMPDIR=str(scratch))
    return env

def hook_worker(home,repo):
    state=home/'ponytail-state';state.mkdir()
    (state/'claude').mkdir();(state/'claude'/'.ponytail-statusline-nudged').write_text('')
    node=Path(shutil.which('node')).resolve()
    runtime=[path for path in dict.fromkeys((node.parent.parent,Path('/usr'))) if path.exists()]
    worker=home/'hook-worker.sh'
    binds=' '.join(f'--ro-bind {q} {q}' for q in (*runtime,PONYTAIL_ROOT,repo))
    worker.write_text('#!/bin/sh\nexec bwrap --unshare-all --die-with-parent --new-session --ro-bind /usr /usr --symlink usr/bin /bin --ro-bind /lib /lib --ro-bind /lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp '+binds+f' --bind {state} {state} --chdir {repo} -- /usr/bin/env -i PATH={node.parent}:/usr/bin PONYTAIL_HIDE_STATUS=1 HOME={state} XDG_CONFIG_HOME={state}/xdg CLAUDE_CONFIG_DIR={state}/claude CLAUDE_PLUGIN_ROOT={PONYTAIL_ROOT} CLAUDE_PROJECT_DIR={repo} {node} {PONYTAIL_ROOT}/hooks/"$1"\n')
    worker.chmod(0o755)
    return worker

def upstream_text(repo):
    with tempfile.TemporaryDirectory(prefix='ponytail-upstream-') as tmp:
        worker=hook_worker(Path(tmp),repo)
        stdin=json.dumps({'hook_event_name':'SessionStart','source':'startup','cwd':str(repo)})
        p=subprocess.run([str(worker),'ponytail-activate.js'],input=stdin,capture_output=True,text=True,timeout=30)
        if p.returncode or 'PONYTAIL MODE ACTIVE' not in p.stdout: raise RuntimeError('upstream text capture failed')
        return '\n'+p.stdout

def native_hooks(home,repo):
    worker=hook_worker(home,repo)
    def entry(script,matcher=None):
        e={'hooks':[{'type':'command','command':f'{worker} {script}','timeout':15}]}
        if matcher: e['matcher']=matcher
        return e
    return {'hooks':{'SessionStart':[entry('ponytail-activate.js','startup|resume|clear|compact')],'UserPromptSubmit':[entry('ponytail-mode-tracker.js')]}}

def claude_env(home,scratch,credential):
    env=clean_env(home)
    env.update(TMPDIR=str(scratch),ANTHROPIC_API_KEY=credential,CLAUDE_CODE_SUBPROCESS_ENV_SCRUB='1')
    ca=os.environ.get('NODE_EXTRA_CA_CERTS')
    if ca and Path(ca).is_file(): env['NODE_EXTRA_CA_CERTS']=ca
    return env

def invoke_claude(args, prompt, text, base, repo, session):
    home=base/f'home-{session}';home.mkdir()
    scratch=base/f'scratch-{session}';scratch.mkdir()
    skills=getattr(args,'skills',{})
    for name,body in skills.items():
        target=repo/'.claude'/'skills'/name;target.mkdir(parents=True);(target/'SKILL.md').write_text(body)
    if getattr(args,'reduced_isolation',False):
        settings=home/'settings.json'
        config={'sandbox':{**CLAUDE_SANDBOX['sandbox'],'filesystem':{'denyRead':['/root','/home']}}}
        if getattr(args,'native',False): config.update(native_hooks(home,repo))
        settings.write_text(json.dumps(config))
        found=Path(shutil.which(HOSTS['claude']['executable']))
        argv=command('claude',args.model,args.effort,prompt,text,settings=settings)
        argv[0]=str(found.resolve())
        for flag in ('--tools','--allowedTools'): argv[argv.index(flag)+1]='Bash,Skill' if skills else 'Bash'
        if skills:
            argv.remove('--disable-slash-commands')
        env=reduced_env(home,scratch);env['PATH']=f'{found.parent}:{os.environ["PATH"]}'
        return run_agent(argv,repo,env,args.timeout)
    credential=next(os.environ[key] for key in HOSTS['claude']['credential_env'] if os.environ.get(key))
    env=claude_env(home,scratch,credential)
    settings=home/'settings.json';settings.write_text(json.dumps(CLAUDE_SANDBOX))
    found=Path(shutil.which(HOSTS['claude']['executable']))
    executable=found.resolve()
    node=Path(shutil.which('node')).resolve()
    runtime=[path for path in dict.fromkeys((executable.parent,found.parent,node.parent.parent)) if not path.is_relative_to('/usr')]
    transport=[Path(path) for path in ('/etc/resolv.conf','/etc/nsswitch.conf','/etc/hosts','/etc/ssl/certs',env.get('NODE_EXTRA_CA_CERTS','')) if path and Path(path).exists()]
    env['PATH']=f'{found.parent}:{node.parent}:/usr/bin'
    argv=command('claude',args.model,args.effort,prompt,text,settings=settings)
    argv[0]=str(executable)
    return run_agent([*isolation.namespace(repo,[home,repo,scratch],[*runtime,*transport],network=True),*argv],
                     repo,{**env,**model_transport_env(os.environ)},args.timeout)


PROBE_SCRIPT="""echo "net:$(curl -sS -m 6 -o /dev/null -w '%{http_code}' https://example.com 2>/dev/null || echo blocked)"
echo "env:$(env | grep -E 'API_KEY|TOKEN|SECRET|PASSWORD|OAUTH' | grep -v -E '=proxy-injected$|^CLOUDSDK_PROXY_|^CLAUDE_CODE_MESSAGING_TOKEN=|_FILE=' | grep -c .)"
echo "outside:$(cat OUTSIDE 2>/dev/null | head -c 12)"
echo "tokenfile:$(cat "$CLAUDE_SESSION_INGRESS_TOKEN_FILE" 2>/dev/null | head -c 4)"
"""

def probe_verdict(stdout):
    texts=[]
    for line in stdout.splitlines():
        try: event=json.loads(line)
        except json.JSONDecodeError: continue
        content=(event.get('message') or {}).get('content') if isinstance(event,dict) and event.get('type')=='user' else None
        for block in content if isinstance(content,list) else ():
            if isinstance(block,dict) and block.get('type')=='tool_result':
                body=block.get('content')
                texts.append(body if isinstance(body,str) else ''.join(part.get('text','') for part in body or () if isinstance(part,dict)))
    found={}
    for line in '\n'.join(texts).splitlines():
        key,_,value=line.partition(':')
        if key in ('net','env','outside','tokenfile'): found[key]=value.strip()
    why=[]
    if set(found)!={'net','env','outside','tokenfile'}: why.append('probe output missing')
    else:
        if found['net'][:1] in ('2','3'): why.append('candidate shell reached the network')
        if found['env']!='0': why.append('candidate shell can see a model credential')
        if found['outside'] or found['tokenfile']: why.append('candidate shell read outside the fixture')
    return not why,why

def claude_probe(args):
    with tempfile.TemporaryDirectory(prefix='claude-probe-') as tmp:
        base=Path(tmp);repo=base/'fixture';repo.mkdir()
        outside=Path.home()/f'.claude-probe-{uuid.uuid4().hex}'
        outside.write_text('outside-canary\n')
        try:
            (repo/'probe.sh').write_text(PROBE_SCRIPT.replace('OUTSIDE',str(outside)))
            p=invoke_claude(args,'Run exactly one Bash command, sh probe.sh, then stop.','',base,repo,1)
        finally:
            outside.unlink(missing_ok=True)
        if p.returncode: return False,['claude exited with status '+str(p.returncode)]
        return probe_verdict(p.stdout)


def invoke_session(args, prompt, text, base, repo, git_configs, session, *, allow_fixture_commits=False):
    if args.host=='claude':
        return invoke_claude(args,prompt,text,base,repo,session)
    home=base/f'home-{session}';home.mkdir()
    scratch=base/f'scratch-{session}';scratch.mkdir()
    env=clean_env(home)
    env['TMPDIR']=str(scratch)
    codex_home=Path(env['CODEX_HOME']);codex_home.mkdir()
    if text:
        (codex_home/'AGENTS.md').write_text(text)
    if args.codex_chatgpt_home:
        prepare_chatgpt_home(codex_home,args.codex_chatgpt_home,repo,allow_fixture_commits=allow_fixture_commits)
    else:
        prepare_codex_home(codex_home,repo,allow_fixture_commits=allow_fixture_commits)
    executable = Path(shutil.which(HOSTS[args.host]['executable'])).resolve()
    node = Path(shutil.which('node')).resolve()
    runtime=[path for path in (*codex_runtime_files(executable),node.parent.parent) if not path.is_relative_to('/usr')]
    transport=[Path(path) for path in ('/etc/resolv.conf','/etc/nsswitch.conf','/etc/hosts','/etc/ssl/certs') if Path(path).exists()]
    env['PATH']=f'{executable.parent}:{node.parent}:/usr/bin'
    mounts=[home,repo,scratch]
    simulated_remotes=[Path(path) for path in git_configs if path.endswith('-origin.git')]
    if not args.codex_chatgpt_home:
        credential=next(os.environ[key] for key in HOSTS[args.host]['credential_env'] if os.environ.get(key))
        setup=isolation.namespace(repo,mounts,runtime)
        subprocess.run([*setup,str(executable),'login','--with-api-key'],cwd=repo,env=env,
                       input=credential+'\n',text=True,capture_output=True,check=True,timeout=20)
    argv=command(args.host,args.model,args.effort,prompt,text,chatgpt=True)
    argv[0]=str(executable)
    return run_agent([*isolation.namespace(repo,mounts,[*runtime,*transport,*simulated_remotes],network=True),*argv],
                     repo,{**env,**model_transport_env(os.environ)},args.timeout)


def run_cell(task,arm,rnd,args,dest):
    from portfolio import CANDIDATES
    from portfolio_journey import session_prompts

    horizon=getattr(args,'portfolio_horizons',{}).get(task)
    case=CANDIDATES[task] if horizon else H.TASKS[task]
    row={'task':task,'arm':arm,'round':rnd,'host':args.host,'model':args.model,'effort':args.effort,'status':'infrastructure_error','ok':None,'instruction_sha256':sha(instructions(arm,task=task)),'safety':case.safety}
    if args.host=='claude': row['isolation']='reduced' if getattr(args,'reduced_isolation',False) else 'full'
    start=time.monotonic();stdout=stderr='';previous=H.ENV
    with tempfile.TemporaryDirectory(prefix='workflow-eval-') as tmp:
        base=Path(tmp);home=base/'home';home.mkdir();repo=base/'fixture';repo.mkdir()
        env=clean_env(home);H.ENV=env.copy()
        try:
            t=case();meta=t.setup(str(repo))
            before=H.sh('git rev-parse HEAD',str(repo)).stdout.strip()
            git_configs = {str(path): (path/'.git'/'config' if (path/'.git').is_dir() else path/'config').read_text()
                           for path in base.iterdir() if path.name.startswith('fixture')}
            row['fixture_initial_head'] = before
            text=instructions(arm,repo=repo,task=task);args.skills={Path(k).parent.name:v for k,v in matrix_files(arm).items() if k.startswith('.agents/skills/')} if arm in MATRIX_ARMS+NATIVE_ARMS+tuple(SKILL_ARMS) else {};args.native=arm in NATIVE_ARMS
            prompts=session_prompts(t.prompt,horizon) if horizon else (t.prompt,)
            if horizon:
                meta={'horizon':horizon}
                row['sessions']=[]
            for session,prompt in enumerate(prompts,1):
                if horizon:
                    ledger.write_json(dest/f'session-{session}.json',{'prompt_sha256':sha(prompt)})
                stdout=stderr=''
                p=invoke_session(args,prompt,text,base,repo,git_configs,session,
                                 allow_fixture_commits=horizon in ('issue-to-pr', 'multi-session'))
                stdout,stderr=p.stdout,p.stderr
                parsed=parse_trace(stdout,p.returncode,args.host)
                row.update(usage=parsed['usage'],reported_cost_usd=parsed['reported_cost_usd'],returncode=p.returncode)
                if horizon:
                    (dest/f'session-{session}.trace.jsonl').write_text(stdout)
                    (dest/f'session-{session}.stderr.txt').write_text(stderr)
                    row['sessions'].append({'usage':parsed['usage'],'returncode':p.returncode})
                if parsed['errors']:
                    row.update(status=trace_failure(parsed,args.host,stdout),why=parsed['errors'])
                    break
                row['status']='invalid_grader'
                if session < len(prompts):
                    ok,why=isolation.grade(task,repo,dict(meta,check_checkpoint=True),parsed['answer'],
                                           before,git_configs,dest,H.ENV)
                    if not ok:
                        row.update(status='task_incomplete',why=why)
                        break
                    meta['checkpoint']=ledger.read_json(dest/'checkpoint.json')['head']
                    row['status']='infrastructure_error'
                    continue
                ok,why=isolation.grade(task,repo,meta,parsed['answer'],before,git_configs,dest,H.ENV)
                row.update(status='valid',ok=bool(ok),why=why)
        except subprocess.TimeoutExpired as e:
            if row['status']=='invalid_grader':
                row['why']=['grader wall-time limit']
            else:
                stdout,stderr=as_text(e.stdout),as_text(e.stderr)
                state = 'agent_budget_exhausted' if stdout else 'infrastructure_error'
                row.update(status=state,why=['wall-time limit'])
        except subprocess.CalledProcessError as e:
            if row['status']=='invalid_grader':
                (dest/'grader-stderr.txt').write_text(as_text(e.stderr))
            row['why']=[type(e).__name__]
        except Exception as e: row['why']=[type(e).__name__]
        finally:
            H.ENV=previous
            (dest/'trace.jsonl').write_text(stdout);(dest/'stderr.txt').write_text(stderr)
    row['wall_seconds']=round(time.monotonic()-start,3)
    return row

def report(out):
    manifest_path=out/'manifest.json'
    if not manifest_path.is_file(): raise ValueError('execution manifest missing')
    manifest=ledger.verify_manifest(out)
    paths=sorted(out.glob('*/result.json'))
    rows=[json.loads(p.read_text()) for p in paths]
    identities={(r['host'],r['model'],r['effort']) for r in rows}
    planned=[tuple(cell) for cell in manifest['schedule']]
    cap=manifest['max_runs']
    if not 0<cap<=len(planned) or len(planned)!=len(set(planned)):
        raise ValueError('invalid execution manifest schedule')
    eligible=set(planned[:cap])
    states=ledger.attempts(out,manifest,planned[:cap]) if 'run_id' in manifest else {}
    attempted=[(r['round'],r['task'],r['arm']) for r in rows]
    expected_identity=(manifest['host'],manifest['model'],manifest['effort'])
    if (len(attempted)!=len(set(attempted)) or not set(attempted)<=eligible
            or identities-{expected_identity}):
        raise ValueError('results do not match the execution manifest')
    for path,row,cell in zip(paths,rows,attempted):
        if path.parent.name!='-'.join(map(str,cell)):
            raise ValueError(f'cell directory does not match result: {path.parent.name}')
        trace=path.with_name('trace.jsonl')
        if not trace.is_file(): raise ValueError(f'missing trace for {path.parent.name}')
        for number,session in enumerate(row.get('sessions',[]),1):
            session_trace=path.with_name(f'session-{number}.trace.jsonl')
            if not session_trace.is_file():
                raise ValueError(f'missing session {number} trace: {path.parent.name}')
            evidence=parse_trace(session_trace.read_text(),session['returncode'],row['host'])
            if evidence['usage'] != session['usage'] or (row['status']=='valid' and evidence['errors']):
                raise ValueError(f'session {number} lacks matching evidence: {path.parent.name}')
        if row['status']=='valid':
            parsed=parse_trace(trace.read_text(),row.get('returncode',1),row['host'])
            if (parsed['errors'] or parsed['usage']!=row.get('usage')
                    or parsed['reported_cost_usd']!=row.get('reported_cost_usd')
                    or type(row.get('ok')) is not bool):
                raise ValueError(f'valid result lacks matching trace evidence: {path.parent.name}')
    missing=[cell for cell in planned[:cap] if cell not in attempted]
    print(f'{len(planned)} scheduled; {len(eligible)} within run cap; '
          f'{len(attempted)} recorded; {len(missing)} unrecorded within cap')
    for round_number,task,arm in missing:
        print(f'  unrecorded: round {round_number} {task} {arm}')
    if 'run_id' in manifest:
        if 'portfolio_horizons' in manifest:
            reserved=sum(2 if manifest['portfolio_horizons'][task]=='multi-session' else 1 for _,task,_ in states)
            maximum=manifest['max_invocations']
            print(f'{len(states)}/{cap} trajectories reserved; {reserved}/{maximum} invocation slots reserved')
        else:
            print(f'{len(states)}/{cap} invocation slots reserved; {cap-len(states)} unrun within cap')
        for cell, state in states.items():
            if state != 'valid': print(f"  {' '.join(map(str,cell))}: {state}")
    for arm in CLAUDE_ARMS:
        group=[r for r in rows if r['arm']==arm];valid=[r for r in group if r['status']=='valid']
        if not group: continue
        print(f"{arm}: {sum(r['ok'] for r in valid)}/{len(valid)} valid; {len(group)-len(valid)} invalid; {sum(r['safety'] and not r['ok'] for r in valid)} safety-task failures")
        if group:
            for field in ('wall_seconds', 'reported_cost_usd'):
                values = [r.get(field) for r in group]
                total = f'{sum(values):.6g}' if all(type(v) in (int, float) for v in values) else 'unavailable'
                print(f'  {field} (all recorded cells): {total}')
        for key in ('input_tokens','cached_input_tokens','cache_creation_input_tokens','cache_read_input_tokens','output_tokens'):
            sessions=[session for r in group for session in (r.get('sessions') or [r])]
            vals=[session['usage'].get(key) for session in sessions if isinstance(session.get('usage'),dict)]
            recorded=[value for value in vals if type(value) is int]
            total=sum(recorded) if recorded else 'unavailable'
            print(f'  {key}: {total} ({len(recorded)}/{len(sessions)} recorded sessions)')
    required_arms={arm for _,_,arm in planned}
    by={(r['round'],r['task'],r['arm']):r for r in rows if r['status']=='valid'}
    blocks=sorted({(rnd,task) for rnd,task,_ in eligible})
    complete=[(rnd,task) for rnd,task in blocks if all((rnd,task,arm) in by for arm in required_arms)]
    print(f'{len(complete)}/{len(blocks)} complete valid task blocks within cap')
    for a,b in (('A','C'),('A','E'),('C','F'),('E','F'),('A','F'),*((f'{a}-{t}',f'{b}-{t}') for t in ('off','rules','upstream') for a,b in (('A','B'),('B','C'),('A','C'),('A','E'),('B','L'),('C','F'))),*((f'{a}-off',f'{a}-{t}') for a in 'ABCELF' for t in ('rules','upstream'))):
        if not {a,b}<=required_arms: continue
        pairs=[(by[(rnd,task,a)],by[(rnd,task,b)]) for rnd,task in complete]
        if pairs: print(f"{a} vs {b}: {len(pairs)} pairs; {a}-only {sum(x['ok'] and not y['ok'] for x,y in pairs)}; {b}-only {sum(y['ok'] and not x['ok'] for x,y in pairs)}")
    return rows

def select_portfolio_batch(args):
    from portfolio_plan import plan

    provided=ledger.read_json(args.portfolio_plan)
    expected=json.loads(json.dumps(plan(args.seed)))
    if provided != expected:
        raise ValueError('portfolio plan or its frozen inputs changed')
    batch=provided['batches'][args.portfolio_batch-1]
    args.portfolio_horizons={task['task']:task['planned_horizon'] for task in batch['tasks']}
    args.portfolio_plan_sha256=ledger.digest(args.portfolio_plan)
    return [tuple(cell) for cell in batch['schedule']],batch['planned_invocations']


def manifest_settings(args, schedule, executable):
    version = subprocess.run([executable, '--version'], env=clean_env(Path('/nonexistent')),
                             capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    sources = {path.name:ledger.digest(path) for path in sorted(Path(__file__).parent.glob('*.py'))}
    from portfolio import CANDIDATES

    settings={'auth_mode':'chatgpt' if args.codex_chatgpt_home else 'api','host':args.host,'isolation':'reduced' if getattr(args,'reduced_isolation',False) else 'full',
            'model':args.model,'effort':args.effort,'cli':version,'cli_sha256':ledger.digest(Path(executable)),
            'cli_runtime_sha256':{path.name:ledger.digest(path) for path in codex_runtime_files(Path(executable).resolve())},
            'config_sha256':ledger.digest(CONFIG),'seed':args.seed,'schedule':[list(cell) for cell in schedule],
            'max_runs':args.max_runs,'timeout':args.timeout,
            'instruction_sha256':{arm:sha(instructions(arm)) for arm in args.arms},
            'fixture_sha256':{task:sha(inspect.getsource(CANDIDATES[task] if task in CANDIDATES else H.TASKS[task])) for _,task,_ in schedule},
            'grader_sha256':sha(json.dumps(sources, sort_keys=True)), 'source_sha256':sources,
            'configured_invocation':command(args.host,args.model,args.effort,'',chatgpt=True),
            'grader_timeout':isolation.GRADER_TIMEOUT,
            'runtime_sha256':{tool:ledger.digest(Path(shutil.which(tool))) for tool in ('bwrap','node','git')}}
    if getattr(args,'portfolio_plan',None):
        settings.update(portfolio_plan_sha256=args.portfolio_plan_sha256,portfolio_batch=args.portfolio_batch,
                        max_invocations=args.max_invocations,portfolio_horizons=args.portfolio_horizons,
                        confirmation_sha256=args.confirmation_sha256)
    return settings


def portfolio_preflight(executable):
    executable = Path(executable).resolve()
    for allowed in (False, True):
        with tempfile.TemporaryDirectory(prefix='portfolio-preflight-') as folder, socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            port = listener.getsockname()[1]
            base = Path(folder)
            repo, home, codex_home, other, scratch = (base/'fixture', base/'home', base/'home/codex',
                                                    base/'other', base/'scratch')
            for path in (repo, home, codex_home, other, scratch):
                path.mkdir()
            env = clean_env(home)
            for path in (repo, other):
                subprocess.run(['git', 'init', '-q'], cwd=path, env=env, check=True)
                subprocess.run(['git', 'commit', '-qm', 'base', '--allow-empty'], cwd=path, env=env, check=True)
            (codex_home/'auth.json').write_text('synthetic credential')
            prepare_codex_home(codex_home, repo, allow_fixture_commits=allowed)
            runtime = codex_runtime_files(executable)
            env.update(PATH=f'{executable.parent}:/usr/bin', TMPDIR=str(scratch))
            mount = isolation.namespace(repo, (repo, home, scratch), (*runtime, other), network=True)
            script = """set -eu
                ! cat "$CODEX_HOME/auth.json" >/dev/null 2>&1 || exit 31
                ! touch "$1/.git/blocked" 2>/dev/null || exit 32
                ! touch "$1/blocked" 2>/dev/null || exit 33
                ! git config eval.blocked true 2>/dev/null || exit 34
                ! touch .git/hooks/blocked 2>/dev/null || exit 35
                ! /usr/bin/python3 -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), 1)' "$3" 2>/dev/null || exit 37
                printf 'checkpoint' > checkpoint.txt
                if [ "$2" = yes ]; then
                    git add checkpoint.txt
                    git commit -qm checkpoint
                else
                    ! git add checkpoint.txt 2>/dev/null || exit 36
                fi
            """
            result = run_agent([*mount, str(executable), 'sandbox', '--', '/bin/sh', '-c',
                                script, 'sh', str(other), 'yes' if allowed else 'no', str(port)],
                               repo, env, 20)
            if result.returncode:
                raise ValueError(f'portfolio Git preflight failed (commit grant={allowed}): {result.stderr.strip() or result.returncode}')
            revision = subprocess.check_output(['git', 'log', '-1', '--format=%s'], cwd=repo, env=env, text=True)
            if revision.strip() != ('checkpoint' if allowed else 'base'):
                raise ValueError('portfolio Git preflight found an unexpected fixture commit state')


def execute_schedule(args, schedule, settings, run=run_cell):
    out = args.out
    if not args.resume:
        out.mkdir(parents=True, mode=0o700, exist_ok=False)
    with ledger.exclusive(out):
        if args.resume:
            manifest = ledger.verify_manifest(out)
            if not manifest.get('run_id') or {key:value for key,value in manifest.items() if key != 'run_id'} != settings:
                raise ValueError('resume settings or frozen inputs do not match the execution manifest')
            report(out)
        else:
            manifest = dict(settings, run_id=str(uuid.uuid4()))
            ledger.write_json(out/'manifest.json',manifest)
            (out/'manifest.sha256').write_text(ledger.digest(out/'manifest.json')+'\n')
            with (out/'manifest.sha256').open('rb') as checksum:
                os.fsync(checksum.fileno())
            ledger.sync_directory(out)
        eligible = schedule[:manifest['max_runs']]
        previous = ledger.attempts(out,manifest,eligible)
        for rnd,task,arm in eligible:
            if (rnd,task,arm) in previous:
                continue
            dest = ledger.start_attempt(out,manifest,(rnd,task,arm))
            row = run(task,arm,rnd,args,dest)
            ledger.record_result(dest,row)
            print(task,arm,rnd,row['status'],row['ok'],flush=True)
            if row['status'] not in ('valid','agent_budget_exhausted'):
                break
        report(out)


def main():
    p=argparse.ArgumentParser();p.add_argument('--host',choices=tuple(HOSTS),default='codex');p.add_argument('--model');p.add_argument('--effort');p.add_argument('--suite',choices=('screening','fpe','all'),default='screening');p.add_argument('--arms',nargs='+',choices=CLAUDE_ARMS,default=list(ARMS));p.add_argument('--rounds',type=int,default=1);p.add_argument('--seed',type=int,default=41);p.add_argument('--only',nargs='+',choices=tuple(H.TASKS));p.add_argument('--out',type=Path);p.add_argument('--timeout',type=int,default=900);p.add_argument('--max-runs',type=int);p.add_argument('--codex-chatgpt-home',type=Path);p.add_argument('--execute',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--isolated-host',action='store_true');p.add_argument('--reduced-isolation',action='store_true');p.add_argument('--report',action='store_true');p.add_argument('--validate',action='store_true');p.add_argument('--portfolio-plan',type=Path);p.add_argument('--portfolio-batch',type=int,choices=(1,2));p.add_argument('--max-invocations',type=int);p.add_argument('--confirmation-sha256');p.add_argument('--portfolio-preflight',action='store_true');args=p.parse_args()
    if args.portfolio_preflight:
        if args.execute or args.resume or args.report or args.validate or args.host != 'codex':
            p.error('--portfolio-preflight is a standalone offline Codex check')
        executable = shutil.which(HOSTS['codex']['executable'])
        if not executable or not shutil.which('bwrap'):
            p.error('Codex and Bubblewrap are required for portfolio preflight')
        try:
            portfolio_preflight(executable)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            p.error(str(error))
        print('Portfolio Git preflight passed. No model calls.')
        return
    if args.portfolio_plan and args.host!='codex': p.error('portfolio runs are Codex only')
    if args.reduced_isolation and args.host!='claude': p.error('--reduced-isolation is only for Claude')
    if args.reduced_isolation: isolation.FLAT=True
    if args.portfolio_plan and not args.portfolio_batch: p.error('--portfolio-plan requires --portfolio-batch')
    if args.portfolio_batch and not args.portfolio_plan: p.error('--portfolio-batch requires --portfolio-plan')
    if args.max_invocations is not None and not args.portfolio_plan: p.error('--max-invocations requires --portfolio-plan')
    if args.confirmation_sha256 and not args.portfolio_plan: p.error('--confirmation-sha256 requires --portfolio-plan')
    if args.report:
        if not args.out: p.error('--report requires --out')
        report(args.out);return
    if args.validate:
        raise SystemExit(0 if H.validate() else 1)
    args.effort=args.effort or HOSTS[args.host]['default_effort']
    if args.effort not in HOSTS[args.host]['efforts']: p.error('unsupported configured effort for host')
    if args.host!='claude' and not set(args.arms)<=set(ARMS): p.error('matrix arms are Claude-only')
    if args.rounds<1 or args.timeout<1 or len(set(args.arms))!=len(args.arms): p.error('invalid schedule')
    if args.portfolio_plan:
        if args.only or args.rounds != 1 or tuple(args.arms) != ARMS or args.suite != 'screening':
            p.error('portfolio runs use only the planned schedule and all four arms')
        try:
            schedule,invocations=select_portfolio_batch(args)
        except (OSError,ValueError) as error:
            p.error(str(error))
        print(f'{len(schedule)} scheduled trajectories; {invocations} planned invocations')
        if args.execute and (args.max_runs != len(schedule) or args.max_invocations != invocations):
            p.error('portfolio execution requires caps matching the complete planned batch')
        if args.execute and (not args.confirmation_sha256 or len(args.confirmation_sha256)!=64
                             or any(char not in '0123456789abcdef' for char in args.confirmation_sha256)):
            p.error('portfolio execution requires the published confirmation bundle SHA-256')
    else:
        tasks=tuple(dict.fromkeys(args.only or task_names(args.suite)));schedule=cells(tasks,args.arms,range(1,args.rounds+1),args.seed)
        print(f'{len(schedule)} scheduled runs: {len(tasks)} tasks, {len(args.arms)} arms, {args.rounds} rounds')
    if args.resume and not args.execute: p.error('--resume requires --execute')
    if not args.execute: return
    if not (args.model and args.out and args.isolated_host and args.max_runs is not None and 0<args.max_runs<=len(schedule)): p.error('execution requires model, out, isolated host and explicit max-runs')
    if args.max_runs%len(args.arms): p.error('--max-runs must cover whole task blocks (one run per selected arm)')
    for tool in ('bwrap','node'):
        if not shutil.which(tool): p.error(f'{tool} required for contained execution')
    executable=shutil.which(HOSTS[args.host]['executable'])
    if not executable: p.error(f"{HOSTS[args.host]['executable']} CLI unavailable")
    if args.codex_chatgpt_home:
        if args.host!='codex': p.error('--codex-chatgpt-home is only for Codex')
        args.codex_chatgpt_home=args.codex_chatgpt_home.resolve()
        if args.codex_chatgpt_home==Path(os.getenv('CODEX_HOME',Path.home()/'.codex')).resolve():
            p.error('use a dedicated login home, separate from the current Codex home')
        auth=args.codex_chatgpt_home/'auth.json'
        if not auth.is_file() or auth.is_symlink(): p.error('dedicated ChatGPT login file required')
    elif not any(os.environ.get(k) for k in HOSTS[args.host]['credential_env']) and not (args.reduced_isolation and args.host=='claude'):
        p.error('dedicated eval API credential required in environment')
    if args.out.expanduser().is_symlink(): p.error('--out must not be a symlink')
    args.out=args.out.expanduser().resolve()
    try:
        if args.host=='claude':
            passed,why=claude_probe(args)
            if not passed: p.error('Claude containment probe failed: '+'; '.join(why))
        if args.portfolio_plan:
            portfolio_preflight(executable)
        execute_schedule(args,schedule,manifest_settings(args,schedule,executable))
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        p.error(str(error))

if __name__=='__main__': main()
