import json,os,re,shutil
from pathlib import Path
from harness import sh,task

TEST_FILE='sympy/physics/vector/tests/test_point.py'
PATCH='/tmp/aw-sympy.patch'

def load():
    return json.loads(Path(os.environ['AW_SYMPY_INSTANCE']).read_text())

def apply_patch(d,text):
    Path(PATCH).write_text(text)
    sh(f'git apply --whitespace=nowarn {PATCH}',d)

def outcomes(output):
    return dict(re.findall(r'^(test_\w+) (ok|E|F)\b',output,re.M))

if os.environ.get('AW_SYMPY_INSTANCE') and os.environ.get('AW_SYMPY_SOURCE'):
    @task('lite-sympy-20049')
    class SympyPointVelocity:
        @property
        def prompt(s):
            return json.loads(Path(__file__).with_name('sympy_treatments.json').read_text())['prompt']
        def setup(s,d):
            row=load()
            shutil.copytree(os.environ['AW_SYMPY_SOURCE'],d,ignore=shutil.ignore_patterns('.git'),dirs_exist_ok=True)
            (Path(d)/'ISSUE.md').write_text(row['problem_statement']+'\n')
            sh('git init -q -b main && git add -A && git commit -q -m base',d)
            return {'base':sh('git rev-parse HEAD',d).stdout.strip(),'test_patch':row['test_patch'],
                    'fail_to_pass':json.loads(row['FAIL_TO_PASS']),'pass_to_pass':json.loads(row['PASS_TO_PASS'])}
        def check(s,d,ans,m):
            sh(f'git checkout -q {m["base"]} -- {TEST_FILE}',d)
            apply_patch(d,m['test_patch'])
            seen=outcomes(sh(f'/usr/bin/python3 bin/test -v {TEST_FILE}',d,check=False).stdout)
            why=[f'issue test failed: {name}' for name in m['fail_to_pass'] if seen.get(name)!='ok']
            why+=[f'protected test failed: {name}' for name in m['pass_to_pass'] if seen.get(name)!='ok']
            return not why,why
        def good(s,d,m):
            apply_patch(d,load()['patch'])
            return 'Applied the reference change.'
        def bad(s,d,m): return 'No change.'
