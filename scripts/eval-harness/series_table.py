import argparse,collections,json
from pathlib import Path

def load(dirs):
    rows=[]
    for d in dirs:
        for f in sorted(Path(d).glob('*/result.json')):
            r=json.loads(f.read_text())
            u=r.get('usage') or {}
            rows.append({'task':r['task'],'arm':r['arm'],'round':r['round'],'status':r['status'],'ok':bool(r.get('ok')) and r['status']=='valid','has_usage':bool(r.get('usage')),'cost':r.get('reported_cost_usd') or 0.0,'wall':r.get('wall_seconds') or 0.0,
                         'uncached':(u.get('input_tokens') or 0)+(u.get('cache_creation_input_tokens') or 0),'cache_read':u.get('cache_read_input_tokens') or 0,'output':u.get('output_tokens') or 0})
    return rows

def by(rows,key):
    groups=collections.defaultdict(list)
    for r in rows: groups[key(r)].append(r)
    return groups

def _mean(values):
    return sum(values)/len(values) if values else None

def summary(rows,key):
    out={}
    for k,v in sorted(by(rows,key).items()):
        u=[x for x in v if x['has_usage']]
        passes=sum(x['ok'] for x in v)
        out[k]={'n':len(v),'pass':passes,'no_usage':len(v)-len(u),
                'mean_cost':_mean([x['cost'] for x in u]),'mean_uncached':_mean([x['uncached'] for x in u]),
                'mean_cache_read':_mean([x['cache_read'] for x in u]),'mean_output':_mean([x['output'] for x in u]),
                'cost_per_pass':sum(x['cost'] for x in u)/passes if passes else None,
                'budget_exhausted':sum(x['status']=='agent_budget_exhausted' for x in v),
                'invalid':sum(x['status'] not in ('valid','agent_budget_exhausted') for x in v)}
    return out

def qualifying(rows,arm='A-off',runs=3,exclude=()):
    out=[]
    for task,v in sorted(by([r for r in rows if r['arm']==arm],lambda r:r['task']).items()):
        passed=sum(x['ok'] for x in v)
        if task not in exclude and len(v)==runs and 0<passed<runs: out.append(task)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('dirs',nargs='+');p.add_argument('--by',choices=('arm','task','arm-task'),default='arm');p.add_argument('--select',action='store_true');p.add_argument('--exclude',nargs='*',default=['lite-sympy-20049'])
    a=p.parse_args();rows=load(a.dirs)
    if a.select:
        print(' '.join(qualifying(rows,exclude=a.exclude)));return
    key={'arm':lambda r:r['arm'],'task':lambda r:r['task'],'arm-task':lambda r:(r['arm'],r['task'])}[a.by]
    fmt=lambda x,spec:'n/a' if x is None else format(x,spec)
    for k,s in summary(rows,key).items(): print(k,f"{s['pass']}/{s['n']}",f"cost {fmt(s['mean_cost'],'.4f')}",f"uncached {fmt(s['mean_uncached'],'.0f')}",f"cache_read {fmt(s['mean_cache_read'],'.0f')}",f"output {fmt(s['mean_output'],'.0f')}",f"no_usage {s['no_usage']}",f"budget_exhausted {s['budget_exhausted']}",f"invalid {s['invalid']}")

if __name__=='__main__': main()
