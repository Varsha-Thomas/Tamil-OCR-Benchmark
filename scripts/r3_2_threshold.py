"""R3-2: sensitivity of the catastrophic-error threshold (CER >= T).
Run from the project root (E:\\tamil-ocr-benchmark). Reads the per-image grapheme CER files of the five datasets.
Usage: python r3_2_threshold.py"""
import csv, sys, statistics
from pathlib import Path
from collections import defaultdict
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
FILES={
 'self_collected':'data/raw/self_collected_handwritten/grapheme_cer_wer_f1_results_self_collected.csv',
 'synthetic_r':'data/raw/synthetic_r_tamil_sample/grapheme_cer_wer_f1_results_synthetic_r_tamil.csv',
 'hw_words':'data/raw/hw_words_tamil_sample/grapheme_cer_wer_f1_results_hw_words_tamil.csv',
 'synth_indicstr':'data/raw/synthetic_indicstr_tamil_sample/grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv',
 'indicstr12':'data/raw/indicstr12_sample/grapheme_cer_wer_f1_results_final.csv'}
ORDER=['gemini','gemma','chandra','tesseract','easyocr','surya','paddleocr_vl']
rows=[]
for ds,p in FILES.items():
    with open(ROOT/p,encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            rows.append(dict(ds=ds,engine=r['engine'],image=r['image'],cer=float(r['cer']),sub=int(float(r['sub'])),n=int(float(r['n_clusters']))))
print('image-engine pairs:',len(rows))
# distribution of CER above 1
bands=[(1,1.0001),(1.0001,2),(2,3),(3,5),(5,10),(10,100),(100,1e9)]
print('\nImages by CER band (all engines pooled)')
for lo,hi in bands:
    c=sum(1 for r in rows if lo<=r['cer']<hi if lo>1) if lo>1 else sum(1 for r in rows if r['cer']==1.0 and lo==1)
    print(f'  [{lo:g},{hi:g}) : {c}') if lo>1 else print(f'  CER exactly 1.0 : {c}')
above1=sorted(r['cer'] for r in rows if r['cer']>1)
print('  CER>1 total:',len(above1))
below5=[c for c in above1 if c<5]; above5=[c for c in above1 if c>=5]
print('  largest CER below 5: %.3f ; smallest CER at or above 5: %.3f'%(max(below5),min(above5)))
print('  number with CER in [3,5):',sum(1 for c in above1 if 3<=c<5),' in [5,8):',sum(1 for c in above1 if 5<=c<8))
print('\nThreshold sensitivity (substitutions kept / images excluded)')
tot_sub=sum(r['sub'] for r in rows)
print('total substitutions with no exclusion:',tot_sub)
print('T      excl_images  excl_pct  subs_kept  subs_removed_pct   per-engine excluded images')
for T in (2,3,4,5,8,10,20):
    ex=[r for r in rows if r['cer']>=T]
    kept=sum(r['sub'] for r in rows if r['cer']<T)
    per=defaultdict(int)
    for r in ex: per[r['engine']]+=1
    print(f'{T:<6} {len(ex):<12} {100*len(ex)/len(rows):<9.2f} {kept:<10} {100*(tot_sub-kept)/tot_sub:<17.2f}'+' '.join(f'{e[:4]}={per[e]}' for e in ORDER))
print('\nSubstitutions per engine at T=5 vs others (kept)')
for T in (3,5,10):
    k=defaultdict(int)
    for r in rows:
        if r['cer']<T: k[r['engine']]+=r['sub']
    print(f'  T={T}:',{e:k[e] for e in ORDER})
