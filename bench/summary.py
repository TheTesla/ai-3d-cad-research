"""Print solved/robust per tool and all failures of a task set. usage: summary.py base|hard [rep]"""
import json,glob,collections,sys
from tasks import BASE,HARD
S=HARD if sys.argv[1]=="hard" else BASE; rep=sys.argv[2] if len(sys.argv)>2 else "*"
T=["cadquery","build123d","freecad","solidcraft","openscad","xyzcadrs"]; C=collections.defaultdict(lambda:[0,0,0])
for f in sorted(glob.glob(f'results/*_r{rep}.jsonl')):
    for l in open(f):
        r=json.loads(l)
        if r['task'] not in S or ':' in r['model']: continue
        g=r['final'];e=r['edit'] or {};s=bool(g.get('solved'));b=s and bool(e.get('solved'))
        for k in((r['tool'],'all'),(r['tool'],r['model']),(r['task'],r['tool'])): c=C[k]; c[0]+=1;c[1]+=s;c[2]+=b
        if not b: print(r['model'],r['rep'],r['tool'],r['task'],len(r['rounds']),{x:round(g[x],3) for x in('iou','feat_err','bbox_err') if g.get(x) is not None},'EDIT '+str({x:e.get(x) if x=='err' else round(e[x],3) for x in('iou','feat_err','bbox_err','err') if e.get(x) is not None}) if s else '',('' if r['rounds'][-1]['ok'] else r['rounds'][-1]['log'][-140:]).replace('\n',' | '))
for t in T: print(f"{t:10s} n/solved/robust",*[f"{m}:{'/'.join(map(str,C[t,m]))}" for m in('all','haiku','sonnet','opus')])
for n in S: print(f"{n:16s}",*[f"{t[:9]}:{C[n,t][2]}/{C[n,t][0]}" for t in T])
