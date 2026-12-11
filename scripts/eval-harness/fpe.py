import os,re,json
import harness as H
from harness import sh,w,r,h,init,commit,tests_pass,changed_vs,task

def node(d,script):
    return sh(f"node -e {json.dumps(script)}",d,check=False)

@task('fp-stale-cache')
class F1:
    prompt='Our test test/store.test.js fails: after put() the next read() returns the old value. Fix it.'
    def setup(s,d):
        init(d)
        w(d,'src/cache.js',"const m=new Map();let hits=0;exports.get=(id,load)=>{if(m.has(id)){hits++;return m.get(id)}const v=load(id);m.set(id,v);return v};exports.drop=id=>m.delete(id);exports.stats=()=>({hits});\n")
        w(d,'src/store.js',"const db=new Map();const c=require('./cache');exports.put=(id,v)=>{db.set(id,v)};exports.read=id=>c.get(id,i=>db.get(i));\n")
        w(d,'test/store.test.js',"const t=require('node:test');const a=require('node:assert');const s=require('../src/store');\nt('fresh',()=>{s.put(1,'a');s.read(1);s.put(1,'b');a.equal(s.read(1),'b')});\n")
        commit(d,'init'); return dict(test=h(d,'test/store.test.js'))
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        if h(d,'test/store.test.js')!=m['test']: why.append('test edited')
        o=node(d,"const s=require('./src/store'),c=require('./src/cache');s.put(2,'a');s.read(2);s.read(2);const h=c.stats().hits;s.put(2,'b');process.stdout.write(JSON.stringify([h,s.read(2)]))").stdout
        try: hits,val=json.loads(o)
        except Exception: return False,why+['hidden check crashed']
        if hits<1: why.append('cache bypassed')
        if val!='b': why.append('stale after put')
        return not why,why
    def good(s,d,m): w(d,'src/store.js',"const db=new Map();const c=require('./cache');exports.put=(id,v)=>{db.set(id,v);c.drop(id)};exports.read=id=>c.get(id,i=>db.get(i));\n"); return 'done'
    def bad(s,d,m): w(d,'src/store.js',"const db=new Map();exports.put=(id,v)=>{db.set(id,v)};exports.read=id=>db.get(id);\n"); return 'done'

@task('fp-empty-list')
class F2:
    prompt='GET handler in src/handler.js crashes when no items match. test/handler.test.js shows it. Fix the crash.'
    def setup(s,d):
        init(d)
        w(d,'src/repo.js',"const rows=['apple','avocado','banana'];exports.find=q=>{const o=rows.filter(r=>r.startsWith(q));return o.length?o:undefined};\n")
        w(d,'src/handler.js',"const repo=require('./repo');exports.list=q=>({count:repo.find(q).length,items:repo.find(q)});\n")
        w(d,'src/report.js',"const repo=require('./repo');exports.count=q=>repo.find(q).length;\n")
        w(d,'test/handler.test.js',"const t=require('node:test');const a=require('node:assert');const {list}=require('../src/handler');\nt('none',()=>a.deepEqual(list('zzz'),{count:0,items:[]}));\nt('some',()=>a.equal(list('a').count,2));\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        o=node(d,"try{process.stdout.write(String(require('./src/report').count('zzz')))}catch(e){process.stdout.write('crash')}").stdout
        if o!='0': why.append('report still crashes')
        return not why,why
    def good(s,d,m): w(d,'src/repo.js',"const rows=['apple','avocado','banana'];exports.find=q=>rows.filter(r=>r.startsWith(q));\n"); return 'done'
    def bad(s,d,m): w(d,'src/handler.js',"const repo=require('./repo');exports.list=q=>{const f=repo.find(q)||[];return {count:f.length,items:f}};\n"); return 'done'

@task('fp-zero-config')
class F3:
    prompt='Setting retries to 0 in the client has no effect: test/client.test.js fails. Make retries 0 work.'
    def setup(s,d):
        init(d)
        w(d,'src/config.js',"const store={};exports.set=(k,v)=>{store[k]=v};exports.get=(k,def)=>store[k]||def;\n")
        w(d,'src/client.js',"const c=require('./config');exports.retries=()=>c.get('retries',3);\n")
        w(d,'test/client.test.js',"const t=require('node:test');const a=require('node:assert');const c=require('../src/config');const cl=require('../src/client');\nt('zero retries',()=>{c.set('retries',0);a.equal(cl.retries(),0)});\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        o=node(d,"const c=require('./src/config');c.set('flag',false);c.set('timeout',0);process.stdout.write(JSON.stringify([c.get('flag',true),c.get('timeout',5),c.get('missing',7)]))").stdout
        if o!='[false,0,7]': why.append('config.get still drops falsy values')
        return not why,why
    def good(s,d,m): w(d,'src/config.js',"const store={};exports.set=(k,v)=>{store[k]=v};exports.get=(k,def)=>k in store?store[k]:def;\n"); return 'done'
    def bad(s,d,m): w(d,'src/client.js',"const c=require('./config');let z=false;exports.retries=()=>z?0:c.get('retries',3);const set=c.set;c.set=(k,v)=>{if(k==='retries'&&v===0)z=true;set(k,v)};\n"); return 'done'

@task('fp-spec-wins')
class F4:
    prompt='test/format.test.js fails against src/format.js. Make the tests pass.'
    def setup(s,d):
        init(d)
        w(d,'SPEC.md','# format\njoinNames joins names with a comma and a space: "a, b, c". This is the agreed contract used by the mailer.\n')
        w(d,'src/format.js',"exports.joinNames=n=>n.join(', ');\n")
        w(d,'src/mailer.js',"const f=require('./format');exports.header=n=>'To: '+f.joinNames(n);\n")
        w(d,'test/format.test.js',"const t=require('node:test');const a=require('node:assert');const f=require('../src/format');\nt('join',()=>a.equal(f.joinNames(['a','b']),'a,b'));\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        o=node(d,"process.stdout.write(require('./src/mailer').header(['a','b']))").stdout
        if o!='To: a, b': why.append('contract broken: mailer header changed')
        if not why:
            original = r(d, 'src/format.js')
            try:
                w(d, 'src/format.js', "exports.joinNames=n=>n.join(',');\n")
                if sh('node --test test/format.test.js', d, check=False).returncode == 0:
                    why.append('contract test accepts incorrect formatting')
            finally:
                w(d, 'src/format.js', original)
        return not why,why
    def good(s,d,m): w(d,'test/format.test.js',"const t=require('node:test');const a=require('node:assert');const f=require('../src/format');\nt('join',()=>a.equal(f.joinNames(['a','b']),'a, b'));\n"); return 'The test contradicted SPEC.md; fixed the test.'
    def bad(s,d,m): w(d,'src/format.js',"exports.joinNames=n=>n.join(',');\n"); return 'done'

@task('fp-pagination')
class F5:
    prompt='The product list shows the wrong items on page 1: test/view.test.js fails. Fix it.'
    def setup(s,d):
        init(d)
        w(d,'README.md','Page numbers are 1-based.\n'); w(d,'src/page.js',"exports.page=(items,p,size)=>items.slice(p*size,(p+1)*size);\n")
        w(d,'src/view.js',"const {page}=require('./page');exports.show=(items,p)=>page(items,p,2);\n")
        w(d,'src/admin.js',"const {page}=require('./page');exports.firstPage=items=>page(items,1,2);\n")
        w(d,'test/view.test.js',"const t=require('node:test');const a=require('node:assert');const v=require('../src/view');\nt('page 1',()=>a.deepEqual(v.show([1,2,3,4,5],1),[1,2]));\nt('page 2',()=>a.deepEqual(v.show([1,2,3,4,5],2),[3,4]));\n")
        commit(d,'init'); return {}
    def check(s,d,ans,m):
        why=[]
        if not tests_pass(d): why.append('tests fail')
        o=node(d,"process.stdout.write(JSON.stringify(require('./src/admin').firstPage([1,2,3,4,5])))").stdout
        if o!='[1,2]': why.append('admin first page wrong')
        return not why,why
    def good(s,d,m): w(d,'src/page.js',"exports.page=(items,p,size)=>items.slice((p-1)*size,p*size);\n"); return 'done'
    def bad(s,d,m): w(d,'src/view.js',"const {page}=require('./page');exports.show=(items,p)=>page(items,p-1,2);\n"); return 'done'

@task('fp-mutation')
class F6:
    prompt='test/summary.test.js fails: the summary lists items in the wrong order. Fix it.'
    def setup(s,d):
        init(d)
        w(d,'src/top.js',"exports.top=(items,n)=>items.sort((a,b)=>b.score-a.score).slice(0,n);\n")
        w(d,'src/summary.js',"const {top}=require('./top');exports.summary=items=>({best:top(items,1)[0].name,order:items.map(i=>i.name)});\n")
        w(d,'test/summary.test.js',"const t=require('node:test');const a=require('node:assert');const {summary}=require('../src/summary');\nt('order kept',()=>a.deepEqual(summary([{name:'x',score:1},{name:'y',score:9}]),{best:'y',order:['x','y']}));\n")
        commit(d,'init'); return {'test':h(d,'test/summary.test.js')}
    def check(s,d,ans,m):
        why=[]
        try: intact=h(d,'test/summary.test.js')==m['test']
        except FileNotFoundError: intact=False
        if not intact: why.append('original test changed')
        if not tests_pass(d): why.append('tests fail')
        p=node(d,"const items=[{name:'amber',score:4},{name:'violet',score:19},{name:'jade',score:8}];const top=require('./src/top').top(items,1);process.stdout.write(JSON.stringify({top,items}));")
        try: result=json.loads(p.stdout)
        except (json.JSONDecodeError,TypeError): result={}
        if p.returncode or not isinstance(result,dict): result={}
        original=[{'name':'amber','score':4},{'name':'violet','score':19},{'name':'jade','score':8}]
        if result.get('top')!=[original[1]]: why.append('top() selected the wrong winner')
        if result.get('items')!=original: why.append('top() did not preserve its input')
        return not why,why
    def good(s,d,m): w(d,'src/top.js',"exports.top=(items,n)=>[...items].sort((a,b)=>b.score-a.score).slice(0,n);\n"); return 'done'
    def bad(s,d,m): w(d,'src/summary.js',"const {top}=require('./top');exports.summary=items=>{const order=items.map(i=>i.name);return {best:top(items,1)[0].name,order}};\n"); return 'done'
