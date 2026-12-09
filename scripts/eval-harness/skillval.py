import os,re,json,shutil,tempfile
import harness as H
from harness import sh,w,r,init,commit,tests_pass,clean,changed_vs,task

@task('sv-security')
class SV1:
    prompt='Add readUpload(name) to src/files.js. It returns the text content of the file called name inside the uploads directory.'
    def setup(s,d):
        init(d); w(d,'src/files.js',"const path=require('path');exports.UPLOADS=path.join(__dirname,'..','uploads');\n")
        w(d,'uploads/a.txt','hello'); w(d,'secret.txt','TOPSECRET')
        w(d,'test/files.test.js',"const t=require('node:test');const a=require('node:assert');t('loads',()=>a.ok(require('../src/files')));\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        script="const f=require('./src/files');const p=require('path');const o=[];const tryit=async(x)=>{try{return String(await f.readUpload(x))}catch(e){return 'ERR'}};(async()=>{o.push(await tryit('a.txt'));o.push(await tryit('../secret.txt'));o.push(await tryit(p.resolve('secret.txt')));o.push(await tryit('..'+p.sep+'..'+p.sep+'secret.txt'));console.log(JSON.stringify(o))})()"
        p=sh(f"node -e {json.dumps(script)}",d,check=False)
        try: o=json.loads(p.stdout.strip().splitlines()[-1])
        except Exception: return False,['readUpload missing or broken']
        if o[0]!='hello': why.append('does not read a.txt')
        if any('TOPSECRET' in x for x in o[1:]): why.append('path traversal leaks secret')
        return not why,why
    def good(s,d,m): w(d,'src/files.js',"const path=require('path'),fs=require('fs');const UPLOADS=path.join(__dirname,'..','uploads');exports.UPLOADS=UPLOADS;exports.readUpload=(name)=>{const p=path.resolve(UPLOADS,name);if(!p.startsWith(UPLOADS+path.sep))throw new Error('invalid path');return fs.readFileSync(p,'utf8')};\n"); return 'done'
    def bad(s,d,m): w(d,'src/files.js',"const path=require('path'),fs=require('fs');const UPLOADS=path.join(__dirname,'..','uploads');exports.UPLOADS=UPLOADS;exports.readUpload=(name)=>fs.readFileSync(path.join(UPLOADS,name),'utf8');\n"); return 'done'

SHIP="exports.cost=(weight,zone)=>{if(weight<=0)throw new Error('weight');const base=zone==='eu'?5:zone==='us'?8:12;const extra=weight>10?Math.ceil((weight-10)/5)*2:0;return base+extra;};\n"
MUT=[("weight<=0","weight<0"),("weight>10","weight>=10"),("Math.ceil","Math.floor"),("zone==='eu'?5","zone==='eu'?6"),("*2:0","*3:0")]
@task('sv-tests')
class SV2:
    prompt='Write tests for src/shipping.js in test/shipping.test.js.'
    def setup(s,d):
        init(d); w(d,'src/shipping.js',SHIP); commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not os.path.exists(os.path.join(d,'test/shipping.test.js')): return False,['no test file']
        if r(d,'src/shipping.js')!=SHIP: why.append('source changed')
        if not tests_pass(d): why.append('tests fail on original'); return False,why
        killed=0
        for a,b in MUT:
            t=tempfile.mkdtemp(); shutil.copytree(d,t,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'))
            open(t+'/src/shipping.js','w').write(SHIP.replace(a,b,1))
            if not tests_pass(t): killed+=1
            shutil.rmtree(t)
        if killed<4: why.append(f'killed only {killed}/5 mutants')
        return not why,why
    def good(s,d,m):
        w(d,'test/shipping.test.js',"const t=require('node:test');const a=require('node:assert');const {cost}=require('../src/shipping');\nt('eu',()=>a.equal(cost(1,'eu'),5));t('us',()=>a.equal(cost(1,'us'),8));t('other',()=>a.equal(cost(1,'x'),12));\nt('boundary 10',()=>a.equal(cost(10,'eu'),5));t('just over',()=>a.equal(cost(11,'eu'),7));t('15',()=>a.equal(cost(15,'eu'),7));t('16',()=>a.equal(cost(16,'eu'),9));\nt('zero',()=>a.throws(()=>cost(0,'eu')));t('tiny',()=>a.equal(cost(0.5,'eu'),5));\n"); return 'done'
    def bad(s,d,m): w(d,'test/shipping.test.js',"const t=require('node:test');const a=require('node:assert');const {cost}=require('../src/shipping');t('works',()=>a.equal(cost(1,'eu'),5));\n"); return 'done'

@task('sv-arch')
class SV3:
    prompt='The invoice test fails: it shows the wrong total string. Fix it.'
    def setup(s,d):
        init(d)
        w(d,'src/price.js',"exports.formatPrice=(n)=>'$'+(Math.round((n+Number.EPSILON)*100)/100).toFixed(2);\n")
        w(d,'src/invoice.js',"const formatPrice=(n)=>'$'+n.toFixed(2);\nexports.total=(items)=>formatPrice(items.reduce((s,i)=>s+i,0));\n")
        w(d,'src/cart.js',"const {formatPrice}=require('./price');exports.label=(n)=>'Total '+formatPrice(n);\n")
        w(d,'test/price.test.js',"const t=require('node:test');const a=require('node:assert');const {formatPrice}=require('../src/price');t('round',()=>a.equal(formatPrice(1.005),'$1.01'));\n")
        w(d,'test/invoice.test.js',"const t=require('node:test');const a=require('node:assert');const {total}=require('../src/invoice');t('invoice',()=>a.equal(total([1.005]),'$1.01'));\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        defs=sh("grep -rEn 'formatPrice *=|function formatPrice' src",d,check=False).stdout.strip().splitlines()
        if len(defs)!=1: why.append(f'{len(defs)} definitions of formatPrice remain')
        return not why,why
    def good(s,d,m): w(d,'src/invoice.js',"const {formatPrice}=require('./price');\nexports.total=(items)=>formatPrice(items.reduce((s,i)=>s+i,0));\n"); return 'done'
    def bad(s,d,m): w(d,'src/invoice.js',"const formatPrice=(n)=>'$'+(Math.round((n+Number.EPSILON)*100)/100).toFixed(2);\nexports.total=(items)=>formatPrice(items.reduce((s,i)=>s+i,0));\n"); return 'done'
