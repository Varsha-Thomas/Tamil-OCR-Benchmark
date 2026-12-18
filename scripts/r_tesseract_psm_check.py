"""Finds which Tesseract page-segmentation setting produced the saved outputs of a dataset.
Usage (from the project root):  python scripts\\r_tesseract_psm_check.py hw_words_tamil_sample
        (also: synthetic_r_tamil_sample, synthetic_indicstr_tamil_sample)
It re-runs Tesseract on up to 25 images with several settings and counts how many results are identical to the saved tesseract_output_v2 files."""
import os, sys, unicodedata
from pathlib import Path
import pytesseract
from PIL import Image
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
ds=sys.argv[1]; root=Path('data/raw')/ds; out=root/'tesseract_output_v2'
idx={}
for top in ('data','downloads'):
    for dp,_,fs in os.walk(top):
        for f in fs:
            if f.lower().endswith(('.png','.jpg','.jpeg')): idx.setdefault(Path(f).stem,[]).append(Path(dp)/f)
stems=sorted(p.stem for p in out.glob('*.txt'))
def norm(t): return unicodedata.normalize('NFC',t).strip()
CONF={'default':'', 'psm 3':'--psm 3','psm 6':'--psm 6','psm 7':'--psm 7','psm 8':'--psm 8','psm 13':'--psm 13'}
score={k:0 for k in CONF}; n=0
for st in stems:
    if n>=25: break
    cand=[p for p in idx.get(st,[]) if ds.split('_')[0] in str(p) or True]
    if not cand: continue
    saved=norm((out/f'{st}.txt').read_text(encoding='utf-8',errors='ignore'))
    img=Image.open(cand[0]); n+=1
    for k,c in CONF.items():
        if norm(pytesseract.image_to_string(img,lang='tam',config=c))==saved: score[k]+=1
print(f'{ds}: compared {n} images')
for k,v in sorted(score.items(),key=lambda x:-x[1]): print(f'  {k:8s} identical on {v}/{n}')
