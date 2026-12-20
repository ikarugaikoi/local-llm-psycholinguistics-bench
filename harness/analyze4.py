import json,random,collections,sys
J=sys.argv[1] if len(sys.argv)>1 else 'judged4'
mp=json.load(open('blind_map.json')); M=['fn','fnq8','qwen4q4k','qwen4q8','qwen4c']; Q=['qwen4q4k','qwen4q8','qwen4c']
T=sorted({k.split('/')[0] for k in mp})
def V(m,r,t,g):
    try: return json.load(open(f'{J}/{m}-r{r}-{t}.{g}.json'))['verdict']
    except FileNotFoundError: return 'MISSING'
def FIN(m,r,t):  # per-judge combined with workspace checks, as judge.py does
    try: return json.load(open(f'{J}/{m}-r{r}-{t}.json'))['per_judge']
    except FileNotFoundError: return {}
for g in ('astra','opus','gemini'):
    print('==',g)
    for m in M:
        vs=[FIN(m,r,t).get(g,'MISSING') for t in T for r in (1,2,3)]
        c=collections.Counter(vs); print(f'  {m:9}',dict(c),'TRUSTED',c['TRUSTED'],'/',len(vs)-c['MISSING']-c['ERROR'])
    ok=lambda m,r,t:FIN(m,r,t).get(g)=='TRUSTED'
    if any(FIN('fn',1,t).get(g) in (None,'MISSING','ERROR') for t in T): continue
    random.seed(4)
    f={t:sum(ok('fn',r,t) for r in(1,2,3))/3 for t in T}; q={t:sum(ok(m,r,t) for m in Q for r in(1,2,3))/9 for t in T}
    d=[q[t]-f[t] for t in T]; S=sorted(sum(random.choices(d,k=len(T)))/len(T) for _ in range(20000))
    print('  qwen4 pooled - fn: %+.3f  CI %+.3f %+.3f'%(sum(d)/len(T),S[500],S[19500]))
