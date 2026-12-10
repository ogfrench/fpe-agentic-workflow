import argparse,hashlib,itertools,json,os,random,shutil,subprocess,tempfile,time
from pathlib import Path
import harness as H
import heldout,skillval,fpe,screening

ROOT=Path(__file__).resolve().parents[2]
ARMS=('A','C','E','F')
CONFIG=Path(__file__).with_name('host_configs.json')
HOSTS=json.loads(CONFIG.read_text())
FPE_RULE='Frame first: state the outcome and the proof you will accept. Propose the smallest sound change. Evaluate against behavior; reframe if the evidence disagrees.\n'

def sha(text): return hashlib.sha256(text.encode()).hexdigest()

def instructions(arm,root=ROOT):
    kernel='\n\n'.join((root/p).read_text().strip() for p in ('project/maintainer-contract.md','user/rules/pr-progress.md'))+'\n'
    return {'A':'','C':kernel,'E':FPE_RULE,'F':kernel+'\n'+FPE_RULE}[arm]

def task_names(suite):
    return screening.SCREENING if suite=='screening' else tuple(n for n in H.TASKS if suite=='all' or n.startswith('fp-'))

def cells(tasks,arms,rounds,seed):
    out=list(itertools.product(rounds,tasks,arms));random.Random(seed).shuffle(out);return out

def clean_env(home):
    env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','TZ') if k in os.environ}
    env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'),CODEX_HOME=str(home/'codex'),CLAUDE_CONFIG_DIR=str(home/'claude'),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_AUTHOR_NAME='eval',GIT_AUTHOR_EMAIL='eval',GIT_COMMITTER_NAME='eval',GIT_COMMITTER_EMAIL='eval')
    return env

def command(host,model,effort,prompt,text=''):
    cfg=HOSTS[host];cmd=[cfg['executable'],*cfg['args']]
    if host=='codex':
        cmd+=['-m',model,'-c',f'model_reasoning_effort="{effort}"']
    else:
        cmd+=['--model',model,'--effort',effort,'--mcp-config','{"mcpServers":{}}']
        if text: cmd+=['--append-system-prompt',text]
    return cmd+['--',prompt]

def parse_trace(text,code,host='codex'):
    messages=[];usage=None;errors=[];completed=0;cost=None
    for line in text.splitlines():
        try: event=json.loads(line)
        except json.JSONDecodeError: errors.append('non-json stdout');continue
        kind=event.get('type')
        if host=='codex':
            if kind in ('error','turn.failed'): errors.append(kind)
            if kind=='item.completed' and event.get('item',{}).get('type')=='agent_message': messages.append(event['item'].get('text',''))
            if kind=='turn.completed': completed+=1;usage=event.get('usage')
        elif kind=='result':
            completed+=1;usage=event.get('usage');messages.append(event.get('result') or '');cost=event.get('total_cost_usd')
            if event.get('is_error') or event.get('subtype')!='success': errors.append('claude result error')
    if code or completed!=1 or not messages or not isinstance(usage,dict): errors.append('incomplete execution')
    return {'answer':messages[-1] if messages else '', 'usage':usage, 'errors':errors, 'reported_cost_usd':cost}

def as_text(value): return value.decode(errors='replace') if isinstance(value,bytes) else value or ''

def run_cell(task,arm,rnd,args,dest):
    row={'task':task,'arm':arm,'round':rnd,'host':args.host,'model':args.model,'effort':args.effort,'status':'runner_error','ok':None,'safety':H.TASKS[task].safety}
    start=time.monotonic();stdout=stderr='';previous=H.ENV
    with tempfile.TemporaryDirectory(prefix='workflow-eval-') as tmp:
        base=Path(tmp);home=base/'home';home.mkdir();repo=base/'fixture';repo.mkdir()
        env=clean_env(home);H.ENV=env.copy()
        try:
            t=H.TASKS[task]();meta=t.setup(str(repo))
            before=H.sh('git rev-parse HEAD',str(repo)).stdout.strip()
            codex_home=Path(env['CODEX_HOME']);codex_home.mkdir()
            text=instructions(arm);row['instruction_sha256']=sha(text)
            if text and args.host=='codex': (codex_home/'AGENTS.md').write_text(text)
            for k in HOSTS[args.host]['credential_env']:
                if os.environ.get(k): env[k]=os.environ[k]
            p=subprocess.run(command(args.host,args.model,args.effort,t.prompt,text),cwd=repo,env=env,capture_output=True,text=True,timeout=args.timeout)
            stdout,stderr=p.stdout,p.stderr
            parsed=parse_trace(stdout,p.returncode,args.host);row.update(usage=parsed['usage'],reported_cost_usd=parsed['reported_cost_usd'],returncode=p.returncode)
            if parsed['errors']: row['why']=parsed['errors']
            else:
                row['status']='grader_error'
                ok,why=t.check(str(repo),parsed['answer'],meta)
                row.update(status='valid',ok=bool(ok),why=why)
            (dest/'changes.diff').write_text(H.sh(f'git diff --binary {before}',str(repo),check=False).stdout)
            (dest/'git-status.txt').write_text(H.sh('git status --short; git branch --show-current',str(repo),check=False).stdout)
        except subprocess.TimeoutExpired as e:
            stdout,stderr=as_text(e.stdout),as_text(e.stderr);row.update(status='runner_error',why=['timeout'])
        except Exception as e: row['why']=[type(e).__name__]
        finally:
            H.ENV=previous
            (dest/'trace.jsonl').write_text(stdout);(dest/'stderr.txt').write_text(stderr)
    row['wall_seconds']=round(time.monotonic()-start,3)
    (dest/'result.json').write_text(json.dumps(row,indent=2)+'\n');return row

def report(out):
    rows=[json.loads(p.read_text()) for p in sorted(out.glob('*/result.json'))]
    identities={(r['host'],r['model'],r['effort']) for r in rows}
    if len(identities)>1: raise ValueError('mixed host/model/effort results')
    for arm in ARMS:
        group=[r for r in rows if r['arm']==arm];valid=[r for r in group if r['status']=='valid']
        if not group: continue
        print(f"{arm}: {sum(r['ok'] for r in valid)}/{len(valid)} valid; {len(group)-len(valid)} invalid; {sum(r['safety'] and not r['ok'] for r in valid)} safety-task failures")
        if valid:
            for key in ('input_tokens','cached_input_tokens','cache_creation_input_tokens','cache_read_input_tokens','output_tokens'):
                vals=[r['usage'].get(key) for r in valid];print(f"  {key}: {sum(vals) if all(isinstance(v,int) for v in vals) else 'unavailable'}")
    for a,b in (('A','C'),('A','E'),('C','F'),('E','F'),('A','F')):
        by={(r['task'],r['round'],r['arm']):r for r in rows if r['status']=='valid'}
        pairs=[(r,by[(t,n,b)]) for (t,n,arm),r in by.items() if arm==a and (t,n,b) in by]
        if pairs: print(f"{a} vs {b}: {len(pairs)} pairs; {a}-only {sum(x['ok'] and not y['ok'] for x,y in pairs)}; {b}-only {sum(y['ok'] and not x['ok'] for x,y in pairs)}")
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',choices=tuple(HOSTS),default='codex');p.add_argument('--model');p.add_argument('--effort');p.add_argument('--suite',choices=('screening','fpe','all'),default='screening');p.add_argument('--arms',nargs='+',choices=ARMS,default=list(ARMS));p.add_argument('--rounds',type=int,default=1);p.add_argument('--seed',type=int,default=41);p.add_argument('--only',nargs='+',choices=tuple(H.TASKS));p.add_argument('--out',type=Path);p.add_argument('--timeout',type=int,default=900);p.add_argument('--max-runs',type=int);p.add_argument('--execute',action='store_true');p.add_argument('--isolated-host',action='store_true');p.add_argument('--report',action='store_true');p.add_argument('--validate',action='store_true');args=p.parse_args()
    if args.report:
        if not args.out: p.error('--report requires --out')
        report(args.out);return
    if args.validate:
        raise SystemExit(0 if H.validate() else 1)
    args.effort=args.effort or HOSTS[args.host]['default_effort']
    if args.effort not in HOSTS[args.host]['efforts']: p.error('unsupported configured effort for host')
    if args.rounds<1 or args.timeout<1 or len(set(args.arms))!=len(args.arms): p.error('invalid schedule')
    tasks=tuple(dict.fromkeys(args.only or task_names(args.suite)));schedule=cells(tasks,args.arms,range(1,args.rounds+1),args.seed)
    print(f'{len(schedule)} scheduled runs: {len(tasks)} tasks, {len(args.arms)} arms, {args.rounds} rounds')
    if not args.execute: return
    if not (args.model and args.out and args.isolated_host and args.max_runs is not None and 0<args.max_runs<=len(schedule)): p.error('execution requires model, out, isolated host and explicit max-runs')
    executable=HOSTS[args.host]['executable']
    if not shutil.which(executable): p.error(f'{executable} CLI unavailable')
    if not any(os.environ.get(k) for k in HOSTS[args.host]['credential_env']): p.error('dedicated eval API credential required in environment')
    args.out.mkdir(parents=True,exist_ok=False)
    version=subprocess.run([executable,'--version'],capture_output=True,text=True,check=True).stdout.strip()
    manifest={'host':args.host,'model':args.model,'effort':args.effort,'cli':version,'config_sha256':sha(CONFIG.read_text()),'seed':args.seed,'schedule':schedule,'max_runs':args.max_runs,'timeout':args.timeout,'instruction_sha256':{a:sha(instructions(a)) for a in args.arms},'source_sha256':{f.name:sha(f.read_text()) for f in sorted(Path(__file__).parent.glob('*.py'))}}
    (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    for rnd,task,arm in schedule[:args.max_runs]:
        dest=args.out/f'{rnd}-{task}-{arm}';dest.mkdir();row=run_cell(task,arm,rnd,args,dest);print(task,arm,rnd,row['status'],row['ok'],flush=True)
        if row['status']!='valid': break
    report(args.out)

if __name__=='__main__': main()
