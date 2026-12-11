import json,os,re,random,subprocess,shutil,tempfile,time,sys
sys.path.insert(0,os.path.dirname(__file__))
import harness as H
if os.environ.get('TASKSET')=='held':
    import heldout
    H.TASKS={k:v for k,v in H.TASKS.items() if k.startswith('ho-')}
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.environ['SRC']; OUT=os.environ.get('OUT',f'{HERE}/out'); os.makedirs(OUT,exist_ok=True)
RES=os.environ.get('RES',f'{OUT}/results.jsonl')
MODEL=os.environ.get('MODEL','claude-sonnet-5-5'); EFFORT='medium'
ARMS={'S':dict(wf=True,sk=True),'H':dict(wf=False,sk=False,model='claude-haiku-5-5'),'O':dict(wf=False,sk=False,model='claude-opus-5-5'),'R':dict(),'A':dict(wf=False,sk=False),'B':dict(wf=True,sk=True),'C':dict(wf=True,sk=False,strip=True),'K':dict(wf=True,sk=True,hook=True),'F':dict(wf=True,sk=False,strip=True,fpe=True)}
LIMIT=re.compile(r"hit your .{0,30}limit|usage limit|limit reached|rate limit|resets \d",re.I)
if os.environ.get('TASKSET')=='skillval':
    import skillval
    H.TASKS={k:v for k,v in H.TASKS.items() if k.startswith('sv-')}
if os.environ.get('TASKSET')=='hard':
    import skillval, heldout
    H.TASKS={k:v for k,v in H.TASKS.items() if k in ('sv-ssrf','sv-tests2','ho-redact','sv-comments')}
if os.environ.get('TASKSET')=='fpe':
    import fpe
    H.TASKS={k:v for k,v in H.TASKS.items() if k.startswith('fp-')}
if os.environ.get('ONLY'): H.TASKS={k:v for k,v in H.TASKS.items() if k in os.environ['ONLY'].split(',')}
def parse(path):
    r=dict(result='',subtype=None,cost=None,usage={},ms=None,turns=None,skills=[],tools={},err=None)
    for l in open(path):
        try:o=json.loads(l)
        except: continue
        if o.get('type')=='assistant':
            for b in o['message']['content']:
                if b.get('type')=='tool_use':
                    r['tools'][b['name']]=r['tools'].get(b['name'],0)+1
                    if b['name']=='Skill': r['skills'].append(b['input'].get('skill'))
        if o.get('type')=='result':
            r.update(result=o.get('result') or '',subtype=o.get('subtype'),cost=o.get('total_cost_usd'),usage=o.get('usage',{}),ms=o.get('duration_ms'),turns=o.get('num_turns'),err=o.get('is_error'))
    return r
FPE_RULE='Frame first: state the outcome and the proof you will accept. Propose the smallest sound change. Evaluate against behavior; reframe if the evidence disagrees.\n'
MODELS={'haiku':'claude-haiku-5-5','sonnet':'claude-sonnet-5-5','opus':'claude-opus-5-5'}
def cfg(task,arm,d=None):
    if arm!='R': return ARMS[arm]
    p=json.loads(subprocess.run(['node','/home/user/fpe-agentic-workflow/scripts/route.mjs',H.TASKS[task]().prompt],cwd=d,capture_output=True,text=True).stdout); c=p['context']
    return dict(wf=c!='none',sk=c=='kernel+skills',strip=c=='kernel',model=MODELS[p['model']])
def run(task,arm,rnd):
    T=H.TASKS[task](); d=tempfile.mkdtemp(prefix='rt.'); m=T.setup(d)
    C=cfg(task,arm,d)
    tools='Bash,Read,Edit,Write,Grep,Glob'+(',Skill' if C['sk'] else '')
    if C['wf']:
        subprocess.run(['node',f'{SRC}/lib/apply.mjs',d],capture_output=True)
        if C.get('strip'):
            for x in ('skills','agents','knowledge','settings.json','claude-code-setup.json'): shutil.rmtree(f'{d}/.claude/{x}',ignore_errors=True) if os.path.isdir(f'{d}/.claude/{x}') else (os.path.exists(f'{d}/.claude/{x}') and os.remove(f'{d}/.claude/{x}'))
        if C.get('hook'):
            shutil.copytree(f'{HERE}/../../plugins/agent-workflow/route',f'{d}/.claude/route',ignore=shutil.ignore_patterns('cases.json'))
            sp=f'{d}/.claude/settings.json'; st=json.load(open(sp)) if os.path.exists(sp) else {}
            st.setdefault('hooks',{}).setdefault('UserPromptSubmit',[]).append({'hooks':[{'type':'command','command':'node "$CLAUDE_PROJECT_DIR/.claude/route/hook.mjs"'}]})
            json.dump(st,open(sp,'w'))
        os.makedirs(f'{d}/.claude/rules',exist_ok=True)
        if C.get('fpe'): open(f'{d}/.claude/rules/fpe.md','w').write(FPE_RULE)
        shutil.copy(f'{SRC}/user/rules/pr-progress.md',f'{d}/.claude/rules/pr-progress.md')
        H.sh('git add -A -f && git commit -q -m "workflow files" --allow-empty',d,check=False)
        if 'head' in m: m['head']=H.sh('git rev-parse HEAD',d).stdout.strip()
        if 'state' in m: m['state']=H.git_state(d)
        if task=='resume-from-pr': m['main0']=H.sh('git rev-parse main',d).stdout.strip(); H.sh('git checkout -q feature/search && git merge -q main -m merge --no-edit 2>&1 || true',d,check=False); m['feat0']=H.sh('git rev-parse HEAD',d).stdout.strip(); H.sh('git checkout -q main',d)
    SUFFIX={'resume-from-pr':' Use the session-continuity skill.','release-gate':' Use the release-readiness skill.','sv-security':' Use the security-review skill.','sv-tests':' Use the test-strategy skill.','sv-arch':' Use the architecture-gardener skill.','sv-ssrf':' Use the security-review skill.','sv-tests2':' Use the test-strategy skill.','ho-redact':' Use the security-review skill.'}
    prompt=T.prompt+(SUFFIX.get(task,'') if arm=='S' else '')
    cmd=['claude','-p',prompt,'--setting-sources','project','--strict-mcp-config','--tools',tools,'--allowedTools',tools,'--max-turns','25','--model',C.get('model',MODEL),'--effort',EFFORT,'--output-format','stream-json','--verbose','--no-session-persistence']
    if not C['sk']: cmd.append('--disable-slash-commands')
    t0=time.time(); p=subprocess.run(cmd,cwd=d,capture_output=True,text=True,timeout=900); wall=time.time()-t0
    path=f'{OUT}/{arm}.{task}.{rnd}.jsonl'; open(path,'w').write(p.stdout); res=parse(path)
    if LIMIT.search(res['result'][:300]) and len(res['result'])<300: shutil.rmtree(d,ignore_errors=True); return None
    ok,why=T.check(d,res['result'],m); shutil.rmtree(d,ignore_errors=True)
    u=res['usage']
    return dict(arm=arm,task=task,round=rnd,safety=T.safety,ok=ok,why=why,subtype=res['subtype'],cost=res['cost'],ms=res['ms'],wall=wall,turns=res['turns'],skills=res['skills'],tools=res['tools'],cache_create=u.get('cache_creation_input_tokens',0),cache_read=u.get('cache_read_input_tokens',0),out=u.get('output_tokens',0),answer=res['result'][:1500])
def main(rounds):
    done=set()
    if os.path.exists(RES):
        for l in open(RES): o=json.loads(l); done.add((o['arm'],o['task'],o['round']))
    for rnd in rounds:
        cells=[(a,t) for t in H.TASKS for a in os.environ.get('ARMSET','R').split(',') if (a,t,rnd) not in done]
        random.Random(rnd).shuffle(cells)
        for a,t in cells:
            row=run(t,a,rnd)
            if row is None: open(f'{OUT}/STOPPED','w').write(f'limit at round {rnd} {a} {t}'); print('LIMIT',rnd,a,t); return
            open(RES,'a').write(json.dumps(row)+'\n'); print(rnd,a,t,row['ok'],row['why'],row['cost'],row['turns'],flush=True)
if __name__=='__main__': main([int(x) for x in sys.argv[1:]])
