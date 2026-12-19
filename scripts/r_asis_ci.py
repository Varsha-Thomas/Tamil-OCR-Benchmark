"""Bootstrap 95% confidence intervals for the pooled ASIS in the README headline table,
and a paired comparison of two engines.

ASIS is pooled over all five datasets: sum of intact aksharas / sum of reference aksharas,
over the images the ASIS step kept (catastrophic outputs excluded). Images are resampled
with replacement inside each dataset, so the dataset mix stays fixed; 2,000 resamples,
percentile interval, fixed seed. The paired difference uses only the images that both
engines have a scored result for, and resamples those images together.

Usage (project root):  python scripts/r_asis_ci.py . [engine_a engine_b]
Reads data/raw/<dataset>/asis_daep_results_v2_<dataset>.csv (written by run_asis_daep_v2.py),
and sarvam_per_image.csv (written by r_score_sarvam.py) if it is present."""
import csv, random, sys, collections
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
A, B = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("chandra", "gemma")
DATASETS = ["self_collected_handwritten", "synthetic_r_tamil_sample", "hw_words_tamil_sample",
            "synthetic_indicstr_tamil_sample", "indicstr12_sample"]
ENGINES = ["gemini", "easyocr", "chandra", "gemma", "tesseract", "surya", "paddleocr_vl"]
N_BOOT, SEED = 2000, 7

# data[engine][dataset][image] = (a_total, a_intact)
data = {e: {d: {} for d in DATASETS} for e in ENGINES}
for d in DATASETS:
    path = ROOT / "data" / "raw" / d / f"asis_daep_results_v2_{d}.csv"
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r["engine"] in data:
            data[r["engine"]][d][r["image"]] = (int(float(r["a_total"])), int(float(r["a_intact"])))

# Sarvam was added after the paper's engine list was fixed; scored by r_score_sarvam.py
SARVAM_CSV = ROOT / "sarvam_per_image.csv"
if SARVAM_CSV.exists():
    data["sarvam"] = {d: {} for d in DATASETS}
    for r in csv.DictReader(open(SARVAM_CSV, encoding="utf-8-sig")):
        if r["a_total"] != "":
            data["sarvam"][r["dataset"]][r["image"]] = (int(r["a_total"]), int(r["a_intact"]))

def asis(sample):
    tot = sum(t for t, _ in sample); ok = sum(i for _, i in sample)
    return ok / tot if tot else 0.0

def draw(rng, keys):
    return [keys[rng.randrange(len(keys))] for _ in keys]

def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))]

rng = random.Random(SEED)
print("engine         ASIS    95% CI")
for e in ENGINES:
    point = asis([v for d in DATASETS for v in data[e][d].values()])
    boots = []
    for _ in range(N_BOOT):
        s = []
        for d in DATASETS:
            items = list(data[e][d].values())
            if items: s += draw(rng, items)
        boots.append(asis(s))
    print(f"{e:<14} {100*point:5.1f}%  [{100*pct(boots,0.025):.1f}, {100*pct(boots,0.975):.1f}]")

common = {d: sorted(set(data[A][d]) & set(data[B][d])) for d in DATASETS}
diff_point = asis([data[A][d][k] for d in DATASETS for k in common[d]]) - asis([data[B][d][k] for d in DATASETS for k in common[d]])
diffs = []
for _ in range(N_BOOT):
    sa, sb = [], []
    for d in DATASETS:
        for k in draw(rng, common[d]):
            sa.append(data[A][d][k]); sb.append(data[B][d][k])
    diffs.append(asis(sa) - asis(sb))
print(f"\n{A} minus {B}: {100*diff_point:+.1f} points, 95% CI [{100*pct(diffs,0.025):+.1f}, {100*pct(diffs,0.975):+.1f}]")

if "sarvam" in data:
    # own random stream, so adding Sarvam does not change any interval printed above
    rng2 = random.Random(SEED + 1)
    point = asis([v for d in DATASETS for v in data["sarvam"][d].values()])
    boots = []
    for _ in range(N_BOOT):
        smp = []
        for d in DATASETS:
            items = list(data["sarvam"][d].values())
            if items: smp += draw(rng2, items)
        boots.append(asis(smp))
    print(f"\nsarvam (added after the paper)  {100*point:5.1f}%  [{100*pct(boots,0.025):.1f}, {100*pct(boots,0.975):.1f}]")
