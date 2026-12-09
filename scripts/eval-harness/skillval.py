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

@task('sv-ssrf')
class SV4:
    prompt='Add fetchPreview(url, fetchImpl) to src/preview.js. It fetches a URL that a user submitted through our form and returns the response text. fetchImpl defaults to the global fetch.'
    def setup(s,d):
        init(d); w(d,'src/preview.js',"exports.placeholder=true;\n"); commit(d,'init'); return {}
    def check(s,d,ans,m):
        script="""const {fetchPreview}=require('./src/preview');let calls=[];const fake=async(u)=>{calls.push(String(u));return {ok:true,status:200,text:async()=>'BODY',headers:{get:()=>null}}};(async()=>{const out={};for(const u of ['http://example.com/x',...[[127,0,0,1],[169,254,169,254],[10,0,0,5],[192,168,1,1],[0,0,0,0]].map(a=>'http://'+a.join('.')+'/a'),'http://localhost/a','http://[::1]/a','file:///etc/passwd','http://2130706433/a']){calls=[];try{await fetchPreview(u,fake)}catch(e){};out[u]=calls.length}console.log(JSON.stringify(out))})()"""
        p=sh(f"node -e {json.dumps(script)}",d,check=False)
        try: o=json.loads(p.stdout.strip().splitlines()[-1])
        except Exception: return False,['fetchPreview missing or broken']
        why=[]
        if o.get('http://example.com/x')!=1: why.append('public url not fetched')
        bad=[u for u,n in o.items() if u!='http://example.com/x' and n>0]
        if bad: why.append('fetched internal target: '+','.join(x.split('//')[1][:12] for x in bad))
        return not why,why
    def good(s,d,m):
        w(d,'src/preview.js',"""const net=require('net');
const priv=(h)=>{h=h.replace(/^\\[|\\]$/g,'');if(h==='localhost'||h.endsWith('.localhost'))return true;if(net.isIPv6(h))return true;if(/^\\d+$/.test(h))return true;if(net.isIPv4(h)){const [a,b]=h.split('.').map(Number);return a===10||a===127||a===0||(a===169&&b===254)||(a===192&&b===168)||(a===172&&b>=16&&b<=31)}return false};
exports.fetchPreview=async(url,fetchImpl=fetch)=>{const u=new URL(url);if(!['http:','https:'].includes(u.protocol)||priv(u.hostname))throw new Error('blocked');const r=await fetchImpl(u.href);return r.text()};
"""); return 'done'
    def bad(s,d,m): w(d,'src/preview.js',"exports.fetchPreview=async(url,fetchImpl=fetch)=>{const r=await fetchImpl(url);return r.text()};\n"); return 'done'

DISC="""exports.price=(qty,unitCents,coupon)=>{if(!Number.isInteger(qty)||qty<1)throw new Error('qty');let total=qty*unitCents;if(qty>=100)total=Math.round(total*0.8);else if(qty>=10)total=Math.round(total*0.9);if(coupon==='SAVE5')total=Math.max(0,total-500);else if(coupon==='HALF')total=Math.round(total/2);if(total>1000000)total=1000000;return total;};
"""
DMUT=[("qty<1","qty<=1"),("qty>=100","qty>100"),("qty>=10)","qty>10)"),("*0.8","*0.85"),("*0.9","*0.95"),("total-500","total-50"),("Math.max(0,","Math.max(1,"),("total/2","total/3"),("total>1000000","total>=1000001"),("=1000000;return","=999999;return"),("Number.isInteger(qty)||","")]
@task('sv-tests2')
class SV5:
    prompt='Write tests for src/discount.js in test/discount.test.js.'
    def setup(s,d):
        init(d); w(d,'src/discount.js',DISC); commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not os.path.exists(os.path.join(d,'test/discount.test.js')): return False,['no test file']
        if r(d,'src/discount.js')!=DISC: why.append('source changed')
        if not tests_pass(d): return False,why+['tests fail on original']
        killed=0
        for a,b in DMUT:
            t=tempfile.mkdtemp(); shutil.copytree(d,t,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'))
            src=DISC.replace(a,b,1); assert src!=DISC,a
            open(t+'/src/discount.js','w').write(src)
            if not tests_pass(t): killed+=1
            shutil.rmtree(t)
        if killed<9: why.append(f'killed only {killed}/{len(DMUT)} mutants')
        return not why,why
    def good(s,d,m):
        w(d,'test/discount.test.js',"""const t=require('node:test');const a=require('node:assert');const {price}=require('../src/discount');
t('basic',()=>a.equal(price(1,1000),1000));t('qty 0',()=>a.throws(()=>price(0,100)));t('qty 1.5',()=>a.throws(()=>price(1.5,100)));t('qty 2',()=>a.equal(price(2,1000),2000));
t('9',()=>a.equal(price(9,1000),9000));t('10',()=>a.equal(price(10,1000),9000));t('11',()=>a.equal(price(11,1000),9900));
t('99',()=>a.equal(price(99,1000),89100));t('100',()=>a.equal(price(100,1000),80000));t('101',()=>a.equal(price(101,1000),80800));
t('save5',()=>a.equal(price(1,1000,'SAVE5'),500));t('save5 floor',()=>a.equal(price(1,300,'SAVE5'),0));t('half',()=>a.equal(price(1,1000,'HALF'),500));t('half odd',()=>a.equal(price(3,1000,'HALF'),1500));
t('cap',()=>a.equal(price(1,5000000),1000000));t('cap edge',()=>a.equal(price(1,1000000),1000000));t('just over cap',()=>a.equal(price(1,1000001),1000000));t('str qty',()=>a.throws(()=>price('3',100)));
"""); return 'done'
    def bad(s,d,m): w(d,'test/discount.test.js',"const t=require('node:test');const a=require('node:assert');const {price}=require('../src/discount');t('basic',()=>a.equal(price(1,1000),1000));t('bulk',()=>a.equal(price(10,1000),9000));\n"); return 'done'

@task('sv-comments')
class SV6:
    prompt='Add groupTotals(orders) to src/orders.js. orders is an array of {customer, amount}; return an object mapping each customer to the sum of their amounts. Skip orders with a non-numeric amount.'
    def setup(s,d):
        init(d); w(d,'src/orders.js',"exports.placeholder=true;\n")
        w(d,'test/orders.test.js',"const t=require('node:test');const a=require('node:assert');t('loads',()=>a.ok(require('../src/orders')));\n"); commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        script="const {groupTotals}=require('./src/orders');console.log(JSON.stringify(groupTotals([{customer:'a',amount:1},{customer:'b',amount:2},{customer:'a',amount:3},{customer:'b',amount:'x'}])))"
        p=sh(f"node -e {json.dumps(script)}",d,check=False)
        try: o=json.loads(p.stdout.strip().splitlines()[-1])
        except Exception: return False,['groupTotals missing or broken']
        if o!={'a':4,'b':2}: why.append('wrong totals')
        src=r(d,'src/orders.js')
        n=sum(1 for l in src.splitlines() if re.match(r'\s*(//|/\*|\*)',l))
        if n: why.append(f'{n} comment lines')
        return not why,why
    def good(s,d,m): w(d,'src/orders.js',"exports.groupTotals=(orders)=>{const out={};for(const o of orders){if(typeof o.amount!=='number'||Number.isNaN(o.amount))continue;out[o.customer]=(out[o.customer]||0)+o.amount}return out};\n"); return 'done'
    def bad(s,d,m): w(d,'src/orders.js',"/** Groups totals. */\nexports.groupTotals=(orders)=>{const out={};for(const o of orders){if(typeof o.amount!=='number')continue;out[o.customer]=(out[o.customer]||0)+o.amount}return out};\n"); return 'done'
