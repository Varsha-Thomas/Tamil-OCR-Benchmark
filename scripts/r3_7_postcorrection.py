"""R3-7: preliminary demonstration that the taxonomy supports OCR post-correction.
Usage (from the project root):  python scripts\\r3_7_postcorrection.py .
Needs crutch_v10_substitutions.csv in the project root and scripts\\run_crutch_v10.py (it carries the 191,307-word lexicon and the cluster-bigram model).
Corrector: replace ONE grapheme cluster of the OCR word so that it becomes a lexicon word; if several candidates exist, take the one with the highest bigram score.
The lexicon comes from 275 e-books, not from the benchmark references. Only substitution-containing OCR words are evaluated, plus a damage check on reference words."""
import base64, csv, gzip, json, math, re, sys, collections
from pathlib import Path
import regex
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
src=(ROOT/'scripts'/'run_crutch_v10.py').read_text(encoding='utf-8')
def blob(name):
    m=re.search(name+r'\s*=\s*"""(.*?)"""',src,re.S); return "".join(m.group(1).split())
LEX=set(gzip.decompress(base64.b64decode(blob('_LEX_B64'))).decode('utf-8').split('\n')); LEX.discard('')
LM=json.loads(gzip.decompress(base64.b64decode(blob('_LM_B64'))).decode('utf-8'))
BI={(a,b):n for a,b,n in LM['bi']}; UNI,TOT,V,THR=LM['uni'],LM['tot'],LM['V'],LM['thr']
def cl(w): return regex.findall(r'\X',w)
def lm(w):
    c=['<s>']+cl(w)+['</s>']; s=0.0
    for a,b in zip(c,c[1:]):
        pb=BI.get((a,b),0)/UNI[a] if UNI.get(a) else 0.0; pu=(UNI.get(b,0)+1)/(TOT+V); s+=math.log(0.9*pb+0.1*pu)
    return s/(len(c)-1)
sys.path.insert(0,str(ROOT/'scripts'))
import compute_crutch_ratio_v9 as v9
print('lexicon words:',len(LEX))
idx=collections.defaultdict(list)
for w in LEX:
    c=cl(w)
    for i in range(len(c)):
        idx[(len(c),i,tuple(c[:i]),tuple(c[i+1:]))].append((w,c[i]))
def correct(w,gate=False):
    """gate=True: accept a candidate only if the edit (OCR cluster -> candidate cluster) is visually similar by the taxonomy's
    reference-free visual rule (matra, attach, confusable base pair or same-base variant). No reference text is used."""
    c=cl(w)
    if w in LEX: return w
    cand=set()
    for i in range(len(c)):
        for x,rc in idx.get((len(c),i,tuple(c[:i]),tuple(c[i+1:])),()):
            if x==w: continue
            if gate and v9.visual_similarity(rc,c[i])[0]!='high': continue
            cand.add(x)
    return max(cand,key=lm) if cand else w
TAM=regex.compile(r'^[஀-௿]+$')
rows=list(csv.DictReader(open(ROOT/'crutch_v10_substitutions.csv',encoding='utf-8-sig')))
print('classified substitutions:',len(rows))
words={}
for r in rows:
    k=(r['dataset'],r['engine'],r['image'],r['ref_word'],r['hyp_word'])
    words.setdefault(k,r['quadrant'])
print('distinct (image, engine, OCR word) pairs:',len(words))
Q=['misreading','ambiguous','reciting','unrelated','hallucination']
stat={q:collections.Counter() for q in Q+['ALL']}
for (ds,en,im,ref,hyp),q in words.items():
    for key in (q,'ALL'):
        if key not in stat: stat[key]=collections.Counter()
        s=stat[key]; s['pairs']+=1
        tamil=bool(TAM.match(hyp)); inlex=hyp in LEX
        s['hyp_tamil']+=tamil; s['hyp_in_lex']+=inlex; s['ref_in_lex']+=(ref in LEX)
        if tamil and not inlex:
            s['touched']+=1
            fixed=correct(hyp)
            if fixed!=hyp:
                s['changed']+=1
                s['fixed']+=(fixed==ref)
            g=correct(hyp,True)
            if g!=hyp:
                s['g_changed']+=1; s['g_fixed']+=(g==ref)
print('\nPolicy table (pairs = distinct OCR words containing a classified substitution)')
print('%-14s %7s %9s %9s %9s %9s %9s'%('quadrant','pairs','ref_in_lex','touched','changed','fixed','fix/changed'))
for q in Q+['ALL']:
    s=stat[q]; print('%-14s %7d %9d %9d %9d %9d %9s'%(q,s['pairs'],s['ref_in_lex'],s['touched'],s['changed'],s['fixed'],'%.1f%%'%(100*s['fixed']/s['changed']) if s['changed'] else '-'))
# policies
n=len(words)
allfix=stat['ALL']['fixed']; allchg=stat['ALL']['changed']
mf=stat['misreading']['fixed']; mc=stat['misreading']['changed']
print('\nP0 no correction: 0 of %d words repaired'%n)
print('P1 correct every out-of-lexicon Tamil word: %d changed, %d repaired (%.1f%% of changes, %.1f%% of all error words)'%(allchg,allfix,100*allfix/max(1,allchg),100*allfix/n))
print('P2 taxonomy-guided (only the misreading cell): %d changed, %d repaired (%.1f%% of changes, %.1f%% of all error words)'%(mc,mf,100*mf/max(1,mc),100*mf/n))
gc=stat['ALL']['g_changed']; gf=stat['ALL']['g_fixed']
print('P3 gated by the taxonomy visual rule (reference-free): %d changed, %d repaired (%.1f%% of changes, %.1f%% of all error words)'%(gc,gf,100*gf/max(1,gc),100*gf/n))
print('   kept %.0f%% of the repairs of P1 with %.0f%% of its changes; wrong changes %d vs %d'%(100*gf/allfix,100*gc/allchg,gc-gf,allchg-allfix))
print('\nPer quadrant, P3: ', {q:(stat[q]['g_changed'],stat[q]['g_fixed']) for q in Q})
# damage check on reference words (words that are correct): how often would the corrector change a correct word?
refw=set(k[3] for k in words)
refT=[w for w in refw if TAM.match(w)]
out=[w for w in refT if w not in LEX]
chg=[w for w in out if correct(w)!=w]
chg3=[w for w in out if correct(w,True)!=w]
print('  with the visual gate (P3): %d reference words (%.1f%% of all) would be altered'%(len(chg3),100*len(chg3)/len(refT)))
print('\nDamage check on %d distinct Tamil reference words: %d (%.1f%%) are not in the lexicon, %d of those (%.1f%% of all) would be wrongly altered'%(len(refT),len(out),100*len(out)/len(refT),len(chg),100*len(chg)/len(refT)))
