"""R3-7 (part 2): cross-validated, confusion-weighted corrector.
Usage (project root):  python scripts\\r3_7b_cv_corrector.py .
For each dataset, confusion counts (OCR unit -> true unit) are learned ONLY from the other three datasets and then used to rank and gate one-cluster repairs."""
import base64, csv, gzip, json, math, re, sys, collections
from pathlib import Path
import regex
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
src=(ROOT/'scripts'/'run_crutch_v10.py').read_text(encoding='utf-8')
def blob(n): return "".join(re.search(n+r'\s*=\s*"""(.*?)"""',src,re.S).group(1).split())
LEX=set(gzip.decompress(base64.b64decode(blob('_LEX_B64'))).decode('utf-8').split('\n')); LEX.discard('')
LM=json.loads(gzip.decompress(base64.b64decode(blob('_LM_B64'))).decode('utf-8'))
BI={(a,b):n for a,b,n in LM['bi']}; UNI,TOT,V=LM['uni'],LM['tot'],LM['V']
sys.path.insert(0,str(ROOT/'scripts')); import compute_crutch_ratio_v9 as v9
cl=lambda w: regex.findall(r'\X',w)
def lm(w):
    c=['<s>']+cl(w)+['</s>']; s=0.0
    for a,b in zip(c,c[1:]):
        pb=BI.get((a,b),0)/UNI[a] if UNI.get(a) else 0.0; pu=(UNI.get(b,0)+1)/(TOT+V); s+=math.log(0.9*pb+0.1*pu)
    return s/(len(c)-1)
idx=collections.defaultdict(list)
for w in LEX:
    c=cl(w)
    for i in range(len(c)): idx[(len(c),i,tuple(c[:i]),tuple(c[i+1:]))].append((w,c[i]))
TAM=regex.compile(r'^[஀-௿]+$'); strip=lambda s: s.replace('‌','').replace('‍','')
rows=list(csv.DictReader(open(ROOT/'crutch_v10_substitutions.csv',encoding='utf-8-sig')))
DSN=sorted(set(r['dataset'] for r in rows))
conf={d:collections.Counter() for d in DSN}
for r in rows:
    h,u=strip(r['hyp_unit']),strip(r['ref_unit'])
    if TAM.match(h) and TAM.match(u): conf[r['dataset']][(h,u)]+=1
def train(target):
    c=collections.Counter()
    for d in DSN:
        if d!=target: c.update(conf[d])
    return c
TR={d:train(d) for d in DSN}
def correct(w,mode,C):
    """mode: 'any' (lm only), 'visual' (v9 visual rule gate), 'learned' (confusion seen in training, ranked by it), 'both'"""
    c=cl(w)
    if w in LEX: return w
    cand=[]
    for i in range(len(c)):
        for x,rc in idx.get((len(c),i,tuple(c[:i]),tuple(c[i+1:])),()):
            if x==w: continue
            n=C.get((strip(c[i]),strip(rc)),0)
            vis=v9.visual_similarity(rc,c[i])[0]=='high'
            if mode=='visual' and not vis: continue
            if mode=='learned' and n==0: continue
            if mode=='both' and not (vis and n>0): continue
            cand.append((n,lm(x),x))
    if not cand: return w
    return max(cand)[2] if mode in('learned','both') else max(cand,key=lambda t:t[1])[2]
pairs={}
for r in rows: pairs.setdefault((r['dataset'],r['engine'],r['image'],r['ref_word'],r['hyp_word']),r['quadrant'])
print('error words:',len(pairs))
modes=['any','visual','learned','both']
res={m:collections.Counter() for m in modes}
for (ds,en,im,ref,hyp),q in pairs.items():
    if not TAM.match(hyp) or hyp in LEX: continue
    for m in modes:
        f=correct(hyp,m,TR[ds])
        if f!=hyp: res[m]['changed']+=1; res[m]['fixed']+=(f==ref)
refw=set((k[0],k[3]) for k in pairs if TAM.match(k[3]))
dmg={m:0 for m in modes}; outl=0
for ds,w in refw:
    if w in LEX: continue
    outl+=1
    for m in modes: dmg[m]+=(correct(w,m,TR[ds])!=w)
n=len(pairs)
print('%-22s %8s %9s %10s %10s'%('policy','changed','repaired','rep/chg','damage'))
names={'any':'P1 any edit','visual':'P3 visual rule','learned':'P4 learned confusion','both':'P5 visual and learned'}
for m in modes:
    s=res[m]; print('%-22s %8d %9d %9.1f%% %9.1f%%'%(names[m],s['changed'],s['fixed'],100*s['fixed']/max(1,s['changed']),100*dmg[m]/len(refw)))
print('reference words checked for damage:',len(refw),' not in lexicon:',outl,' repaired share of all error words (P4): %.2f%%'%(100*res['learned']['fixed']/n))
