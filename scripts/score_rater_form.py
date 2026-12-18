"""Scores the returned independent-rater form against the rule key.
Usage (project root):  python scripts\\score_rater_form.py <returned_form.xlsx>
Prints agreement, Cohen's kappa and a 95% bootstrap CI, and the confusion table."""
import csv, sys, random, collections
from pathlib import Path
import openpyxl
sys.path.insert(0,str(Path(__file__).resolve().parent))
from r3_4_bootstrap import kappa, boot
key={int(r['id']):r['rule_label'] for r in csv.DictReader(open('tamil_ocr_rater_form_KEY_do_not_share.csv',encoding='utf-8-sig'))}
ws=openpyxl.load_workbook(sys.argv[1])['Rating']
a=[];b=[]
for row in ws.iter_rows(min_row=2,values_only=True):
    i,cat=row[0],(row[3] or '').strip().lower()
    if cat in ('base','matra','attach','compound'): a.append(key[int(i)]); b.append(cat)
k=kappa(a,b); lo,hi=boot(kappa,a,b)
print(f'n={len(a)} agreement={sum(x==y for x,y in zip(a,b))/len(a):.3f} kappa={k:.3f} 95% CI [{lo:.2f},{hi:.2f}]')
c=collections.Counter(zip(a,b))
for (x,y),n in sorted(c.items()): print(f'  rule {x:9s} rater {y:9s} {n}')
