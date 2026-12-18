"""Builds a fresh, shuffled 60-item edit-type rating form for a non-author Tamil reader, plus a hidden answer key.
Run from the project root:  python scripts\\build_rater_form.py .
Items: Tamil-to-Tamil substitutions of the census (crutch_v10_substitutions.csv), 10 per engine for the six engines with enough such items (Gemini, Gemma, Chandra, Tesseract, EasyOCR, Surya/PaddleOCR-VL pooled),
excluding pairs already used in earlier rounds. The key (rule label) is saved separately and is never shown to the rater."""
import csv, random, sys, re, collections
from pathlib import Path
import regex, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
sys.path.insert(0,str(ROOT/'scripts')); import compute_crutch_ratio_v9 as v9
from collections import Counter
VIRAMA='\u0BCD'
def classify_v2(r,h):
    """Edit-type rule v2 (same logic as run_asis_daep_v2.classify_v2)."""
    if r!=h and Counter(r)==Counter(h): return 'attach'
    if r==h+VIRAMA or h==r+VIRAMA: return 'matra'
    rb,rm=v9.split_components(r); hb,hm=v9.split_components(h)
    bd,md=rb!=hb,rm!=hm
    if bd and md: return 'compound'
    if bd:
        if not any(0x0B80<=ord(c)<=0x0BFF for c in hb): return 'compound'
        if len(regex.findall(r'\X',rb))!=len(regex.findall(r'\X',hb)): return 'compound'
        return 'base'
    if md: return 'matra'
    return 'compound'
rows=list(csv.DictReader(open(ROOT/'crutch_v10_substitutions.csv',encoding='utf-8-sig')))
TAM=regex.compile(r'^[஀-௿]+$'); strip=lambda s: s.replace('‌','').replace('‍','')
used=set()
for f in ['asis_daep_pilot_sample_FINAL.csv','asis_daep_pilot_sample_indicstr12_sample_FINAL.csv']:
    p=ROOT/'results'/f
    if p.exists():
        for r in csv.DictReader(open(p,encoding='utf-8-sig')): used.add((r['ref_akshara'],r['hyp_akshara']))
pool=collections.defaultdict(list)
for r in rows:
    u,h=strip(r['ref_unit']),strip(r['hyp_unit'])
    if TAM.match(u) and TAM.match(h) and u!=h and (u,h) not in used:
        pool[r['engine']].append((r['dataset'],r['engine'],r['image'],u,h))
rnd=random.Random(2027)
groups=[['gemini'],['gemma'],['chandra'],['tesseract'],['easyocr'],['surya','paddleocr_vl']]
items=[]
for g in groups:
    cand=[x for e in g for x in pool[e]]; rnd.shuffle(cand)
    seen=set(); k=0
    for x in cand:
        if (x[3],x[4]) in seen: continue
        seen.add((x[3],x[4])); items.append(x); k+=1
        if k==10: break
rnd.shuffle(items); assert len(items)==60,len(items)
wb=openpyxl.Workbook(); ins=wb.active; ins.title='Instructions'
txt=["Tamil OCR check: 60 examples (independent rater)",
"Thank you for helping. This takes about an hour and needs no technical background, only that you read Tamil.",
"What you will see for each of the 60 rows: 'What it should say' (the correct Tamil letter-unit, an akshara, usually one consonant or a consonant plus a vowel sign) and 'What OCR guessed' (what the software produced instead).",
"Your job: for each row choose the ONE word that best describes what is wrong, and type it exactly (lowercase) in 'Your category':",
"base: the main consonant itself is wrong (a different letter was read). Example: should say ள், OCR guessed ச்.",
"matra: the consonant is right but the vowel sign attached to it is wrong, missing or extra. Example: should say ண, OCR guessed ணை.",
"attach: the right pieces are there but combined or ordered wrongly. Example: should say கை, OCR guessed ைக.",
"compound: more than one thing is wrong at once.",
"Please go with your first honest read, work alone, and do not look anything up. If the two sides look identical, leave the row blank and write 'look the same' in Notes. If unsure, still pick your best answer and add a short note.",
"Do not discuss the rows with anyone before sending the file back. Save the file and send it back as it is."]
for i,t in enumerate(txt,1):
    c=ins.cell(i,1,t); c.alignment=Alignment(wrap_text=True,vertical='top'); 
    if i==1: c.font=Font(bold=True,size=14)
ins.column_dimensions['A'].width=110
ws=wb.create_sheet('Rating'); ws.append(['id','What it should say','What OCR guessed','Your category','Notes (optional)'])
for c in ws[1]: c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='DDDDDD')
fill=PatternFill('solid',fgColor='FFF2CC')
for i,x in enumerate(items,1):
    ws.append([i,x[3],x[4],'',''])
    ws.cell(i+1,4).fill=fill
    for col in (2,3): ws.cell(i+1,col).font=Font(name='Latha',size=14)
for col,w in zip('ABCDE',(6,22,22,18,40)): ws.column_dimensions[col].width=w
wb.save(ROOT/'tamil_ocr_rater_form_independent.xlsx')
with open(ROOT/'tamil_ocr_rater_form_KEY_do_not_share.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['id','dataset','engine','image','ref_unit','hyp_unit','rule_label'])
    for i,x in enumerate(items,1): w.writerow([i,x[0],x[1],x[2],x[3],x[4],classify_v2(x[3],x[4])])
print('wrote form and key; label counts:',collections.Counter(classify_v2(x[3],x[4]) for x in items))
