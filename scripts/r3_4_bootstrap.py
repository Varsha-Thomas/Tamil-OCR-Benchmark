"""R3-4: bootstrap 95% CIs for agreement. Usage: python r3_4_bootstrap.py <csv> <colA> <colB> [ordinal]
Default demo: rule-predicted vs human edit-type labels (results/asis_daep_pilot_sample_FINAL.csv)."""
import csv, sys, random
from collections import Counter
def kappa(a,b):
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n
    ca,cb=Counter(a),Counter(b); pe=sum(ca[c]*cb[c] for c in set(ca)|set(cb))/n/n
    return (po-pe)/(1-pe) if pe<1 else float('nan')
def wkappa(a,b,levels):
    idx={l:i for i,l in enumerate(levels)}; K=len(levels); n=len(a)
    O=[[0]*K for _ in range(K)]
    for x,y in zip(a,b): O[idx[x]][idx[y]]+=1
    ra=[sum(r) for r in O]; cb=[sum(O[i][j] for i in range(K)) for j in range(K)]
    num=den=0
    for i in range(K):
        for j in range(K):
            w=(i-j)**2/(K-1)**2; num+=w*O[i][j]; den+=w*ra[i]*cb[j]/n
    return 1-num/den if den else float('nan')
def boot(fn,a,b,B=2000,seed=1):
    rnd=random.Random(seed); n=len(a); v=[]
    for _ in range(B):
        ix=[rnd.randrange(n) for _ in range(n)]
        r=fn([a[i] for i in ix],[b[i] for i in ix])
        if r==r: v.append(r)
    v.sort(); return v[int(.025*len(v))],v[int(.975*len(v))-1]
if __name__=='__main__':
    p=sys.argv[1] if len(sys.argv)>1 else 'results/asis_daep_pilot_sample_FINAL.csv'
    ca=sys.argv[2] if len(sys.argv)>2 else 'predicted_category'; cb=sys.argv[3] if len(sys.argv)>3 else 'human_category'
    rows=[r for r in csv.DictReader(open(p,encoding='utf-8-sig')) if r[ca] and r[cb]]
    a=[r[ca] for r in rows]; b=[r[cb] for r in rows]
    k=kappa(a,b); lo,hi=boot(kappa,a,b)
    print(f'n={len(a)}  agreement={sum(x==y for x,y in zip(a,b))/len(a):.3f}  kappa={k:.3f}  95% CI [{lo:.2f}, {hi:.2f}]')
