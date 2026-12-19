"""Score Sarvam on all five datasets with the same metrics as the seven benchmarked engines.

Sarvam was added after the engine list was fixed (see README), so it is scored here on its
own and is not part of the CER >= 5 / diagnosis analyses in the paper. This script reuses the
project's own scorers: per-image CER, WER and reorder / misread F1 from
run_grapheme_cer_wer_f1_self_collected.score_pair, and ASIS / DAEP from
run_asis_daep_v2.score_asis_daep_v2 (images with CER >= 5 are excluded from ASIS, as for
every other engine).

Sarvam returns markdown, so the same cleaning as clean_sarvam_output.py is applied before
scoring (embedded image links, heading marks and bold markers are removed, and blank lines are
dropped, as for Chandra's output). Nothing else is changed.

Usage (project root):  python scripts/r_score_sarvam.py .
Reads   data/raw/<dataset>/ground_truth.tsv and the Sarvam outputs:
        self_collected_handwritten, synthetic_r_tamil_sample, hw_words_tamil_sample:
            data/raw/<dataset>/sarvam_output/<name>.txt
        indicstr12_sample and synthetic_indicstr_tamil_sample share one folder:
            data/raw/indicstr12_sample/sarvam_output/<name>.txt  (synthetic words as sit_<name>.txt)
Writes  sarvam_per_image.csv and prints the summary used for the dashboard."""
import csv, json, re, statistics, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_asis_daep as base
import run_asis_daep_v2 as v2
import run_grapheme_cer_wer_f1_self_collected as cer_mod

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
RAW = ROOT / "data" / "raw"
# dataset -> (folder holding the Sarvam .txt files, filename prefix, use raw ground-truth stems)
DATASETS = {
    "self_collected_handwritten": ("self_collected_handwritten", "", False),
    "synthetic_r_tamil_sample": ("synthetic_r_tamil_sample", "", False),
    "hw_words_tamil_sample": ("hw_words_tamil_sample", "", False),
    "synthetic_indicstr_tamil_sample": ("indicstr12_sample", "sit_", True),
    "indicstr12_sample": ("indicstr12_sample", "", False),
}

def clean(t):
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)   # embedded images
    t = re.sub(r"(?m)^\s*#+\s*", "", t)          # markdown headings
    t = re.sub(r"\*+", "", t)                    # bold / italic markers
    t = "\n".join(l for l in t.splitlines() if l.strip())   # blank lines (as for Chandra)
    return t.strip()

rows, per_ds = [], {}
daep_tot = {"base": 0, "matra": 0, "attach": 0, "compound": 0}
a_total = a_intact = n_excl = 0
for ds, (folder, prefix, raw_stem) in DATASETS.items():
    gt = v2.load_ground_truth_v2(RAW / ds / "ground_truth.tsv", ds)
    out_dir = RAW / folder / "sarvam_output"
    ds_rows = []
    for stem, ref in gt.items():
        p = out_dir / f"{prefix}{stem}.txt"
        if not p.exists():
            raise SystemExit(f"missing Sarvam output: {p}")
        hyp = clean(p.read_text(encoding="utf-8-sig"))
        s = cer_mod.score_pair(ref, hyp)
        cat_asis = base.grapheme_cer(ref, hyp) >= base.CATASTROPHIC_CER_THRESHOLD
        row = {"dataset": ds, "image": stem, "empty": int(hyp == ""), "cer": s["cer"], "wer": s["wer"],
               "f1_reorder": s["f1_reorder"], "f1_misread": s["f1_misread"], "catastrophic": int(s["cer"] >= 5),
               "asis_excluded": int(cat_asis), "a_total": "", "a_intact": ""}
        if not cat_asis:
            r = v2.score_asis_daep_v2(ref, hyp)
            row["a_total"], row["a_intact"] = r["a_total"], r["a_intact"]
            a_total += r["a_total"]; a_intact += r["a_intact"]
            for c in daep_tot: daep_tot[c] += r["daep_counts"][c]
        else:
            n_excl += 1
        rows.append(row); ds_rows.append(row)
    per_ds[ds] = ds_rows

def med(k, rs): return statistics.median(float(r[k]) for r in rs)
def ds_asis(rs):
    t = sum(int(r["a_total"]) for r in rs if r["a_total"] != ""); i = sum(int(r["a_intact"]) for r in rs if r["a_intact"] != "")
    return i / t if t else 0.0

with open(ROOT / "sarvam_per_image.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

print("dataset                            n   empty  median CER  ASIS")
for ds, rs in per_ds.items():
    print(f"{ds:<32} {len(rs):>4} {sum(r['empty'] for r in rs):>6}  {med('cer', rs):>9.3f}  {100*ds_asis(rs):5.1f}%")
n = len(rows)
summary = {
    "name": "sarvam", "label": "Sarvam", "source": "added",
    "median_cer": round(med("cer", rows), 4), "median_wer": round(med("wer", rows), 4),
    "median_f1_reorder": round(med("f1_reorder", rows), 4), "median_f1_misread": round(med("f1_misread", rows), 4),
    "catastrophic_rate": round(sum(r["catastrophic"] for r in rows) / n, 4),
    "micro_asis": round(a_intact / a_total, 4),
    "micro_daep_base": round(daep_tot["base"] / a_total, 4), "micro_daep_matra": round(daep_tot["matra"] / a_total, 4),
    "micro_daep_attach": round(daep_tot["attach"] / a_total, 4), "micro_daep_compound": round(daep_tot["compound"] / a_total, 4),
    "n": n,
}
print("\nPooled over all datasets:", json.dumps(summary, indent=1))
print(f"empty outputs: {sum(r['empty'] for r in rows)} of {n}; excluded from ASIS as catastrophic: {n_excl}")
