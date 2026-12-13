import json,os,re,shutil
from pathlib import Path
from harness import sh,task

PATCH='/tmp/aw-sympy.patch'
PROMPT=json.loads(Path(__file__).with_name('sympy_treatments.json').read_text())['prompt']

def apply_patch(d,text):
    Path(PATCH).write_text(text)
    sh(f'git apply --whitespace=nowarn {PATCH}',d)

def outcomes(output):
    return dict(re.findall(r'^(test_\w+) (ok|E|F)\b',output,re.M))

def names(value): return value if isinstance(value,list) else json.loads(value)

def test_files(row):
    return re.findall(r'^diff --git a/(\S+)',row['test_patch'],re.M)

def register(name,instance,source):
    def load(): return json.loads(Path(instance).read_text())
    @task(name)
    class SympyInstance:
        @property
        def prompt(s): return PROMPT
        def setup(s,d):
            row=load()
            shutil.copytree(source,d,ignore=shutil.ignore_patterns('.git'),dirs_exist_ok=True)
            (Path(d)/'ISSUE.md').write_text(row['problem_statement']+'\n')
            sh('git init -q -b main && git add -A && git commit -q -m base',d)
            return {'base':sh('git rev-parse HEAD',d).stdout.strip(),'test_patch':row['test_patch'],'files':test_files(row),
                    'fail_to_pass':names(row['FAIL_TO_PASS']),'pass_to_pass':names(row['PASS_TO_PASS'])}
        def check(s,d,ans,m):
            for name_ in m['files']: sh(f'git checkout -q {m["base"]} -- {name_}',d)
            apply_patch(d,m['test_patch'])
            seen={}
            for name_ in m['files']: seen.update(outcomes(sh(f'/usr/bin/python3 bin/test -v {name_}',d,check=False).stdout))
            why=[f'issue test failed: {n}' for n in m['fail_to_pass'] if seen.get(n)!='ok']
            why+=[f'protected test failed: {n}' for n in m['pass_to_pass'] if seen.get(n)!='ok']
            return not why,why
        def good(s,d,m):
            apply_patch(d,load()['patch'])
            return 'Applied the reference change.'
        def bad(s,d,m): return 'No change.'

if os.environ.get('AW_SYMPY_INSTANCE') and os.environ.get('AW_SYMPY_SOURCE'):
    register('lite-sympy-20049',os.environ['AW_SYMPY_INSTANCE'],os.environ['AW_SYMPY_SOURCE'])
if os.environ.get('AW_SYMPY_DIR'):
    root=Path(os.environ['AW_SYMPY_DIR'])
    ids=[i for i in os.environ.get('AW_SYMPY_IDS','').split(',') if i] or sorted(f.name for f in root.iterdir() if (f/'instance.json').is_file())
    for i in ids:
        register('lite-'+i.replace('__','-').replace('sympy-sympy','sympy'),root/i/'instance.json',root/i/'src')
