"""R3-6: does excluding datasets/images with empty outputs change the cross-engine ASIS comparison?
Usage: python r3_6_fairness.py <project_root>"""
import csv, sys
from pathlib import Path
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
DS={'self_collected':('self_collected_handwritten','grapheme_cer_wer_f1_results_self_collected.csv'),
    'synthetic_r':('synthetic_r_tamil_sample','grapheme_cer_wer_f1_results_synthetic_r_tamil.csv'),
    'hw_words':('hw_words_tamil_sample','grapheme_cer_wer_f1_results_hw_words_tamil.csv'),
    'synth_indicstr':('synthetic_indicstr_tamil_sample','grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv'),
    'indicstr12':('indicstr12_sample','grapheme_cer_wer_f1_results_final.csv')}
ENG=['gemini','gemma','chandra','tesseract','easyocr','surya','paddleocr_vl']
def rank(v):
    o=sorted(range(len(v)),key=lambda i:-v[i]); r=[0]*len(v)
    i=0
    while i<len(o):
        j=i
        while j+1<len(o) and v[o[j+1]]==v[o[i]]: j+=1
        for k in range(i,j+1): r[o[k]]=(i+j)/2+1
        i=j+1
    return r
def spearman(a,b):
    ra,rb=rank(a),rank(b); n=len(a); ma=sum(ra)/n; mb=sum(rb)/n
    num=sum((x-ma)*(y-mb) for x,y in zip(ra,rb))
    den=(sum((x-ma)**2 for x in ra)*sum((y-mb)**2 for y in rb))**.5
    return num/den
asis={}; used={}; excl={}
for k,(d,_) in DS.items():
    p=ROOT/'data/raw'/d/f'asis_daep_summary_v2_{d}.csv'
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        asis[(k,r['engine'])]=float(r['micro_asis']) if r['micro_asis'] not in ('','nan') else None
        used[(k,r['engine'])]=int(r['n_images_used']); excl[(k,r['engine'])]=int(r['catastrophic_excluded'])
atot={}
for k,(d,_) in DS.items():
    for r in csv.DictReader(open(ROOT/'data/raw'/d/f'asis_daep_results_v2_{d}.csv',encoding='utf-8-sig')):
        atot[(k,r['engine'])]=atot.get((k,r['engine']),0)+int(float(r['a_total']))
MIN_ITEMS=30   # a dataset counts for an engine only if >= 30 classified aksharas exist
for key in list(asis):
    if atot.get(key,0)<MIN_ITEMS: asis[key]=None
print('Classified aksharas (a_total) per engine x dataset:')
for e in ['gemini','gemma','chandra','tesseract','easyocr','surya','paddleocr_vl']:
    print(' ',e,{k:atot.get((k,e),0) for k in DS})
# empty-output rate from per-image CER files
empty={}; tot={}
for k,(d,f) in DS.items():
    for r in csv.DictReader(open(ROOT/'data/raw'/d/f,encoding='utf-8-sig')):
        e=r['engine']; n=int(float(r['n_clusters']))
        isempty = float(r['cer'])==1.0 and int(float(r['ins']))==0 and int(float(r['del']))+int(float(r['sub']))>=n
        tot[(k,e)]=tot.get((k,e),0)+1; empty[(k,e)]=empty.get((k,e),0)+int(isempty)
print('Per-dataset micro-ASIS (rows=engine) | empty-output rate in brackets')
print('%-13s'%'engine'+''.join('%-22s'%k for k in DS))
for e in ENG:
    print('%-13s'%e+''.join('%-22s'%(f"{asis[(k,e)]:.3f} [{100*empty[(k,e)]/tot[(k,e)]:.0f}%] n={used[(k,e)]}" if asis.get((k,e)) is not None else 'NA') for k in DS))
def macro(e,sets,pen=False):
    v=[]
    for k in sets:
        a=asis.get((k,e))
        if a is None or used[(k,e)]==0:
            if pen: v.append(0.0)
        else: v.append(a)
    return sum(v)/len(v) if v else float('nan')
allk=list(DS)
common=[k for k in allk if all(asis.get((k,e)) is not None and used[(k,e)]>0 for e in ENG)]
print('\nDatasets with classified items for all 7 engines:',common)
V={'A paper rule (datasets with items)':[macro(e,allk) for e in ENG],
   'B common datasets only':[macro(e,common) for e in ENG],
   'C missing = 0 (penalised)':[macro(e,allk,True) for e in ENG],
   'D drop self_collected':[macro(e,[k for k in allk if k!='self_collected']) for e in ENG],
   'E tie-weighted by images used':[sum(asis[(k,e)]*used[(k,e)] for k in allk if asis.get((k,e)) is not None)/max(1,sum(used[(k,e)] for k in allk if asis.get((k,e)) is not None)) for e in ENG]}
print('\nMacro-mean ASIS by variant')
print('%-36s'%'variant'+''.join('%-9s'%e[:8] for e in ENG))
for n,v in V.items(): print('%-36s'%n+''.join('%-9.3f'%x for x in v))
def macroF(e):
    v=[asis[(k,e)] for k in allk if asis.get((k,e)) is not None and empty[(k,e)]/tot[(k,e)]<0.5]
    return sum(v)/len(v)
V['F cells with >=50% empty output dropped']=[macroF(e) for e in ENG]
base=V['A paper rule (datasets with items)']
print('\nRank vectors (1=highest ASIS):')
for n,v in V.items(): print('%-36s'%n,[int(x) for x in rank(v)], ' Spearman vs A: %.3f'%spearman(base,v))
print('\nEmpty-output rate pooled per engine:')
for e in ENG: print(' ',e,'%.1f%%'%(100*sum(empty[(k,e)] for k in allk)/sum(tot[(k,e)] for k in allk)))
