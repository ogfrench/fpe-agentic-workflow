"""Portable, model-independent SymPy replication. See README before running."""
import hashlib,json,os,sys,subprocess,tempfile,tarfile,shutil,re
from pathlib import Path
base=Path(__file__).resolve().parent
cache=Path(os.environ.get('REPLICATION_CACHE',str(Path.home()/'.cache/maintenance-141'))).resolve()
spec=json.loads((base/'inputs.json').read_text())
pins=spec['pins']
def sha(b):return hashlib.sha256(b).hexdigest()
def get(name,url):
    f=cache/name
    if not f.exists():
        subprocess.run(['curl','-fsSL','--max-time','180',url,'-o',str(f)+'.partial'],check=True)
        Path(str(f)+'.partial').rename(f)
    if sha(f.read_bytes())!=pins[name]:raise ValueError('Bad SHA256 for '+name)
    return f
def load():
    import duckdb
    archive=get('base.tgz','https://api.github.com/repos/sympy/sympy/tarball/'+pins['base'])
    data=get('lite.parquet','https://huggingface.co/datasets/SWE-bench/SWE-bench_Lite/resolve/'+pins['dataset']+'/data/test-00000-of-00001.parquet')
    row=duckdb.read_parquet(str(data)).filter("instance_id='sympy__sympy-20049'")
    record,=row.fetchall()
    case=dict(zip(row.columns,record))
    if case['base_commit']!=pins['base']:raise ValueError('Wrong case')
    return archive,case
def unpack(archive,dest):
    with tarfile.open(archive) as tf:tf.extractall(dest,filter='data')
    tree,=dest.iterdir()
    return tree
def git(w,*args,data=None):
    return subprocess.run(['git',*args],cwd=w,input=data,capture_output=True,check=True,env={'PATH':'/usr/bin:/bin'}).stdout
def prepare(archive,case,arm,treatment,out):
    expected=spec['trees'][arm+'-'+treatment]
    out=Path(out).resolve()
    if out.exists() or out.is_relative_to(cache) or out.is_relative_to(base):raise ValueError('Use a new, external path')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        w=unpack(archive,Path(tmp))
        for name,val in {'ISSUE.md':case['problem_statement']+'\n',**{k:spec['texts'][h] for k,h in spec['arms'][arm][treatment].items()}}.items():
            f=w/name;f.parent.mkdir(exist_ok=True,parents=True)
            with f.open('xb') as fd:fd.write(val.encode())
        git(w,'init','-q');git(w,'add','-f','.')
        if git(w,'write-tree').decode().strip()!=expected:raise ValueError('Starting tree mismatch')
        git(w,'-c','user.name=Benchmark','-c','user.email=bench@example.invalid','commit','-qm','base')
        w.rename(out)
    print(spec['prompt'])
    print('Tree',expected)
def grade(archive,case,patch):
    with tempfile.TemporaryDirectory() as tmp:
        w=unpack(archive,Path(tmp))
        if patch:
            git(w,'init','-q');git(w,'add','-f','.')
            original_tree=git(w,'write-tree').decode().strip()
            git(w,'apply','--index','-',data=patch)
            paths=git(w,'diff','--cached','--name-only','-z',original_tree).decode().split('\0')
            if any(f and not f.startswith('sympy/physics/vector/') and f!='doc/src/modules/physics/vector/kinematics.rst' for f in paths):raise ValueError('Review out-of-scope change')
            # Only production changes in the target module enter independent grading.
            filtered=git(w,'diff','--cached',original_tree,'--','sympy/physics/vector/',':(exclude)**/tests/**')
            with tempfile.TemporaryDirectory() as clean:
                return evaluate(unpack(archive,Path(clean)),case,filtered)
        return evaluate(w,case,b'')
def evaluate(w,case,patch):
    for diff in (patch,case['test_patch'].encode()):
        if diff:git(w,'apply','-',data=diff)
    status,log=run(w,'python3 bin/test -C --verbose sympy/physics/vector/tests/test_point.py',True)
    rows=dict(re.findall(r'^(test_\w+) (ok|E|F)\b',log,re.M))
    required=set(case['FAIL_TO_PASS']+case['PASS_TO_PASS'])
    if len(rows)!=14 or not required.issubset(rows):raise RuntimeError('Invalid grader output '+log[-500:])
    return {k:[t for t in case[k] if rows[t]!='ok'] for k in ('FAIL_TO_PASS','PASS_TO_PASS')}

def run(tree,command,grade=False):
    tree=tree.resolve(strict=True)
    args=['/usr/bin/bwrap','--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv',
          '--setenv','PATH','/usr/bin:/bin','--setenv','HOME','/tmp','--setenv','LANG','C.UTF-8',
          '--setenv','PYTHONPATH','/deps','--ro-bind','/usr','/usr','--symlink','usr/bin','/bin',
          '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--proc','/proc','--dev','/dev',
          '--ro-bind',str(Path(__import__('importlib.util').util.find_spec('setuptools').origin).parent/'_distutils'),'/deps/distutils',
          '--tmpfs','/tmp','--ro-bind',str(Path(__import__('importlib.util').util.find_spec('mpmath').origin).parent),'/deps/mpmath',
          '--ro-bind' if grade else '--bind',str(tree),'/task','--chdir','/task']
    for name in ['.git','.agents','AGENTS.md','ISSUE.md']:
        if (tree/name).exists():
            args.extend(['--ro-bind',str(tree/name),'/task/'+name])
    args+=['/bin/bash','--noprofile','--norc','-c',command]
    with tempfile.TemporaryFile() as f:
        p=subprocess.run(args,env={},stdin=subprocess.DEVNULL,stdout=f,stderr=f,timeout=90 if grade else 35,close_fds=True)
        f.seek(0)
        return p.returncode,f.read(64000).decode(errors='replace')

def main(tree):
    for line in sys.stdin:
        r=json.loads(line)
        if 'id' not in r:continue
        m=r['method']
        out={'jsonrpc':'2.0','id':r['id']}
        if m=='initialize':
            result=dict(protocolVersion=r['params']['protocolVersion'],capabilities={'tools':{}},serverInfo=dict(name='offline',version='1'))
        elif m=='tools/list':
            result={'tools':[dict(name='command',description='Run Bash in /task in the offline maintenance workspace. Use this tool for inspecting, editing and testing files. Shell state resets each call.',inputSchema={'type':'object','properties':{'cmd':{'type':'string'}},'required':['cmd'],'additionalProperties':False})]}
        elif m=='tools/call' and r['params']['name']=='command':
            try:
                code,text=run(tree,r['params']['arguments']['cmd'])
            except subprocess.TimeoutExpired:
                code,text=124,'Command timed out'
            result=dict(content=[{'type':'text','text':f'Exit {code}\n{text}'}],isError=code!=0)
        elif m=='ping':result={}
        else:
            out['error']=dict(code=-32601,message='Unsupported method')
        if 'error' not in out:out['result']=result
        print(json.dumps(out),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    action,*args=sys.argv[1:]
    if action=='mcp':
        main(Path(args[0]));sys.exit()
    cache.mkdir(parents=True,exist_ok=True)
    archive,case=load()
    if action=='prepare':prepare(archive,case,*args)
    elif action=='controls':
        for name,patch in [('noop',b''),('reference',case['patch'].encode())]:
            failed=grade(archive,case,patch)
            if failed['PASS_TO_PASS'] or failed['FAIL_TO_PASS']!=(case['FAIL_TO_PASS'] if not patch else []):raise RuntimeError('Control failure')
            print(name,failed)
    elif action=='grade':
        patch=Path(args[0]).read_bytes()
        failures=grade(archive,case,patch)
        print(json.dumps(dict(sha256=sha(patch),failed=failures,passed=not any(failures.values()))))
    else:raise ValueError(action)
