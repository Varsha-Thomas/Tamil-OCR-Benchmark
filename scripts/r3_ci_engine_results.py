"""Bootstrap 95% intervals over images for per-engine error rates (r_sub, r_del, r_ins; macro over datasets, CER >= 5 excluded) and for rho_e.
Usage (project root): python scripts\\r3_ci_engine_results.py ."""
import csv, random, collections, math, sys
import sys
from pathlib import Path
R=(sys.argv[1] if len(sys.argv)>1 else '.').rstrip('/\\')+'/'
DS={'self_collected':('self_collected_handwritten','grapheme_cer_wer_f1_results_self_collected.csv'),
    'synthetic_r':('synthetic_r_tamil_sample','grapheme_cer_wer_f1_results_synthetic_r_tamil.csv'),
    'hw_words':('hw_words_tamil_sample','grapheme_cer_wer_f1_results_hw_words_tamil.csv'),
    'synth_indicstr':('synthetic_indicstr_tamil_sample','grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv')}
ENG=['tesseract','easyocr','surya','paddleocr_vl','chandra','gemma','gemini']
img=collections.defaultdict(list)   # (engine,ds) -> list of (S,D,I,N)
for k,(d,f) in DS.items():
    for r in csv.DictReader(open(R+f'data/raw/{d}/{f}',encoding='utf-8-sig')):
        if float(r['cer'])>=5: continue
        img[(r['engine'],k)].append((int(float(r['sub'])),int(float(r['del'])),int(float(r['ins'])),int(float(r['n_clusters']))))
def macro(e,sample,which,sets):
    v=[]
    for k in sets:
        L=sample[(e,k)]; N=sum(x[3] for x in L)
        v.append(100*sum(x[which] for x in L)/N)
    return sum(v)/len(v)
rnd=random.Random(7); B=2000
allk=list(DS); three=[k for k in allk if k!='hw_words']
print('engine  r_sub [CI]  r_del [CI]  r_ins [CI]')
out={}
for e in ENG:
    sets=three if e=='surya' else allk
    res={w:[] for w in (0,1,2)}
    for _ in range(B):
        samp={(e,k):[rnd.choice(img[(e,k)]) for _ in img[(e,k)]] for k in sets}
        for w in (0,1,2): res[w].append(macro(e,samp,w,sets))
    pt={w:macro(e,img,w,sets) for w in (0,1,2)}
    ci={w:(sorted(res[w])[int(.025*B)],sorted(res[w])[int(.975*B)-1]) for w in (0,1,2)}
    out[e]=(pt,ci)
    print(f'{e:13s}'+'  '.join(f'{pt[w]:.1f} [{ci[w][0]:.1f},{ci[w][1]:.1f}]' for w in (0,1,2)))
# rho_e and non-Tamil-share CIs from census, resample images
sub=list(csv.DictReader(open(R+'crutch_v10_substitutions.csv',encoding='utf-8-sig')))
TAM=lambda s: bool(s) and all(0x0B80<=ord(c)<=0x0BFF for c in s)
byimg=collections.defaultdict(list)
for r in sub: byimg[(r['engine'],r['dataset'],r['image'])].append(r)
print('\nrho_e (in-lexicon rate among Tamil-to-Tamil) pooled, image bootstrap, and foreign-script share')
for e in ENG:
    keys=[k for k in byimg if k[0]==e]
    def stat(ks):
        t=n=0; fs=tot=0
        for k in ks:
            for r in byimg[k]:
                tot+=1
                if not TAM(r['hyp_unit'].replace('‌','').replace('‍','')) : fs+=1
                else:
                    if r['in_lexicon'] in ('True','False'): n+=1; t+=(r['in_lexicon']=='True')
        return 100*t/n if n else float('nan'),100*fs/tot
    pt=stat(keys); rr=[]
    for _ in range(1000):
        ks=[rnd.choice(keys) for _ in keys]; rr.append(stat(ks))
    a=sorted(x[0] for x in rr if x[0]==x[0]); b=sorted(x[1] for x in rr)
    print(f'{e:13s} rho_e {pt[0]:.1f} [{a[25]:.1f},{a[974]:.1f}]   nonTamil share (pooled) {pt[1]:.1f} [{b[25]:.1f},{b[974]:.1f}]  n_img={len(keys)}')
