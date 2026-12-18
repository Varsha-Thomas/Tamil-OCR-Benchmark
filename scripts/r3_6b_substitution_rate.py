"""R3-6 (part 2): fairness of the cross-engine comparison of SUBSTITUTION rates when Surya's hw_words output is empty.
Substitution rate = substitutions per 100 reference clusters, images with CER >= 5 excluded, macro mean over the four census datasets.
Usage: python scripts\\r3_6b_substitution_rate.py ."""
import csv, sys
from pathlib import Path
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
DS={'self_collected':('self_collected_handwritten','grapheme_cer_wer_f1_results_self_collected.csv'),
    'synthetic_r':('synthetic_r_tamil_sample','grapheme_cer_wer_f1_results_synthetic_r_tamil.csv'),
    'hw_words':('hw_words_tamil_sample','grapheme_cer_wer_f1_results_hw_words_tamil.csv'),
    'synth_indicstr':('synthetic_indicstr_tamil_sample','grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv')}
ENG=['gemini','gemma','chandra','tesseract','easyocr','surya','paddleocr_vl']
S={};D={};I={};N={};E={};T={}
for k,(d,f) in DS.items():
    for r in csv.DictReader(open(ROOT/'data/raw'/d/f,encoding='utf-8-sig')):
        e=r['engine']; c=float(r['cer'])
        if c>=5: continue
        key=(k,e); n=int(float(r['n_clusters']))
        S[key]=S.get(key,0)+int(float(r['sub'])); D[key]=D.get(key,0)+int(float(r['del'])); I[key]=I.get(key,0)+int(float(r['ins'])); N[key]=N.get(key,0)+n
        T[key]=T.get(key,0)+1; E[key]=E.get(key,0)+int(c==1.0 and int(float(r['ins']))==0 and int(float(r['del']))+int(float(r['sub']))>=n)
def rank(v):
    o=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v)   # rank 1 = LOWEST error
    for p,i in enumerate(o): r[i]=p+1
    return r
def rho(a,b):
    ra,rb=rank(a),rank(b); n=len(a); return 1-6*sum((x-y)**2 for x,y in zip(ra,rb))/(n*(n*n-1))
def sr(k,e): return 100*S[(k,e)]/N[(k,e)]
def tr(k,e): return 100*(S[(k,e)]+D[(k,e)]+I[(k,e)])/N[(k,e)]
print('Substitutions per 100 reference clusters (empty-output share of images in brackets)')
print('%-13s'%'engine'+''.join('%-20s'%k for k in DS))
for e in ENG: print('%-13s'%e+''.join('%-20s'%f'{sr(k,e):.1f} [{100*E[(k,e)]/T[(k,e)]:.0f}%]' for k in DS))
allk=list(DS); three=[k for k in allk if k!='hw_words']
def mean(f,e,ks): return sum(f(k,e) for k in ks)/len(ks)
V={'A paper rule (Surya without hw_words)':[mean(sr,e,three if e=='surya' else allk) for e in ENG],
   'B same 3 datasets for every engine':[mean(sr,e,three) for e in ENG],
   'C all 4 datasets, substitutions only':[mean(sr,e,allk) for e in ENG],
   'D all 4 datasets, total errors S+D+I':[mean(tr,e,allk) for e in ENG]}
print('\nMacro mean (lower = fewer errors)'); print('%-40s'%'variant'+''.join('%-9s'%e[:8] for e in ENG))
for n,v in V.items(): print('%-40s'%n+''.join('%-9.1f'%x for x in v))
b=V['A paper rule (Surya without hw_words)']
print('\nRank (1 = fewest errors) and Spearman vs A')
for n,v in V.items(): print('%-40s'%n,rank(v),'%.3f'%rho(b,v))
