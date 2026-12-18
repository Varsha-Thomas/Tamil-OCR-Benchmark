import csv
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import regex

try:
    import Levenshtein
except ImportError:
    raise SystemExit("Missing package. Run: pip install python-Levenshtein")

BASE = Path("data/raw/indicstr12_sample")
GT_PATH = BASE / "ground_truth.tsv"
STRATA_PATH = BASE / "strata_tags.tsv"

ENGINES = {
    "tesseract": BASE / "tesseract_output_v2",
    "surya": BASE / "surya_output_v2",
    "paddleocr_vl": BASE / "paddleocr_output_v2",
    "gemini": BASE / "gemini_output_v2",
    "gemma": BASE / "gemma_output_v2",
    "chandra": BASE / "chandra_output_v2",
    "easyocr": BASE / "easyocr_output",
}

def grapheme_clusters(text):
    return regex.findall(r"\X", text)

def edit_ops_and_subs(ref_g, hyp_g):
    vocab = {}
    def enc(seq):
        out = []
        for g in seq:
            if g not in vocab:
                vocab[g] = chr(0xE000 + len(vocab))
            out.append(vocab[g])
        return "".join(out)
    ref_s, hyp_s = enc(ref_g), enc(hyp_g)
    ops = Levenshtein.editops(ref_s, hyp_s)
    subs = [(ref_g[i], hyp_g[j]) for (tag, i, j) in ops if tag == "replace"]
    return len(ops), subs

# --- ground truth ---
gt = {}
with open(GT_PATH, encoding="utf-8-sig") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            gt[parts[0]] = parts[1]
print(f"Loaded {len(gt)} ground-truth entries")

# --- strata tags (auto-detect id column name) ---
strata = {}
if STRATA_PATH.exists():
    with open(STRATA_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fieldnames = reader.fieldnames
        id_col = fieldnames[0]
        for row in reader:
            strata[row[id_col]] = row
    print(f"Loaded strata tags for {len(strata)} images. Columns: {fieldnames}")
else:
    print("WARNING: strata_tags.tsv not found -- C3 will be skipped.")

# --- recompute per-image, per-engine CER + substitution pairs from raw outputs ---
records = []
for engine, outdir in ENGINES.items():
    if not outdir.exists():
        print(f"  {engine}: output dir not found, skipping")
        continue
    n_scored = 0
    for fname, ref_text in gt.items():
        stem = Path(fname).stem
        txt_path = outdir / f"{stem}.txt"
        if not txt_path.exists():
            continue
        hyp_text = txt_path.read_text(encoding="utf-8", errors="ignore").strip()
        ref_g = grapheme_clusters(ref_text)
        hyp_g = grapheme_clusters(hyp_text)
        n_ops, subs = edit_ops_and_subs(ref_g, hyp_g)
        cer = n_ops / max(1, len(ref_g))
        records.append({"filename": fname, "engine": engine, "cer": cer,
                         "ref_len": len(ref_g), "hyp_len": len(hyp_g), "subs": subs})
        n_scored += 1
    print(f"  {engine}: {n_scored} images scored")

df = pd.DataFrame(records)
print(f"\nTotal (image, engine) rows: {len(df)}")

# ================= C3: stratified CER =================
if strata:
    df["matra_present"] = df["filename"].map(lambda f: strata.get(f, {}).get("matra_present"))
    df["conjunct_density"] = df["filename"].map(lambda f: strata.get(f, {}).get("conjunct_density"))
    df["degradation_type"] = df["filename"].map(lambda f: strata.get(f, {}).get("degradation_type"))

    print("\n" + "="*70 + "\nC3 -- CER by engine x matra_present\n" + "="*70)
    print(df.groupby(["engine", "matra_present"])["cer"].mean().unstack().round(4))

    print("\n" + "="*70 + "\nC3 -- CER by engine x conjunct_density\n" + "="*70)
    print(df.groupby(["engine", "conjunct_density"])["cer"].mean().unstack().round(4))

    print("\n" + "="*70 + "\nC3 -- CER by engine x degradation_type\n" + "="*70)
    print(df.groupby(["engine", "degradation_type"])["cer"].mean().unstack().round(4))

    strat_out = BASE / "c3_stratified_cer.csv"
    df.groupby(["engine", "matra_present", "conjunct_density", "degradation_type"])["cer"].agg(["mean", "count"]).to_csv(strat_out)
    print(f"\nWrote {strat_out}")
else:
    print("\nSkipping C3 (no strata_tags.tsv)")

# ================= F2: cross-engine correlation matrix =================
print("\n" + "="*70 + "\nF2 -- cross-engine per-image CER correlation (Pearson)\n" + "="*70)
pivot = df.pivot_table(index="filename", columns="engine", values="cer")
corr = pivot.corr(method="pearson")
print(corr.round(3))
f2_out = BASE / "f2_engine_correlation_matrix.csv"
corr.to_csv(f2_out)
print(f"Wrote {f2_out}")

# ================= F3: confusion pairs =================
print("\n" + "="*70 + "\nF3 -- top character-level confusion pairs\n" + "="*70)
all_counter = Counter()
for subs in df["subs"]:
    for pair in subs:
        all_counter[pair] += 1
for (r, h), cnt in all_counter.most_common(20):
    print(f"  {r!r} -> {h!r}: {cnt}")
f3_out = BASE / "f3_confusion_pairs.csv"
with open(f3_out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ref_char", "hyp_char", "count"])
    for (r, h), cnt in all_counter.most_common():
        w.writerow([r, h, cnt])
print(f"Wrote {f3_out}")

if strata:
    print("\n-- confusion pairs by degradation_type (top 10 each) --")
    for deg_val in sorted(df["degradation_type"].dropna().unique()):
        sub_df = df[df["degradation_type"] == deg_val]
        c = Counter()
        for subs in sub_df["subs"]:
            for pair in subs:
                c[pair] += 1
        print(f"\n  degradation_type={deg_val}:")
        for (r, h), cnt in c.most_common(10):
            print(f"    {r!r} -> {h!r}: {cnt}")

# ================= Surya truncation heuristic =================
print("\n" + "="*70 + "\nSurya -- possible context-cap truncation flags\n" + "="*70)
surya_dir = ENGINES["surya"]
lengths = []
for fname in gt:
    stem = Path(fname).stem
    p = surya_dir / f"{stem}.txt"
    if p.exists():
        lengths.append((fname, len(p.read_text(encoding="utf-8", errors="ignore"))))
if lengths:
    lens_only = [l for _, l in lengths]
    print(f"{len(lengths)} Surya outputs. Median length {np.median(lens_only):.0f} chars, max {max(lens_only)} chars.")
    threshold = np.percentile(lens_only, 95)
    flagged = []
    for fname, ln in lengths:
        if ln >= threshold:
            stem = Path(fname).stem
            text = (surya_dir / f"{stem}.txt").read_text(encoding="utf-8", errors="ignore").strip()
            if text and text[-1] not in ".!?।ஃ\"'\n":
                flagged.append((fname, ln))
    print(f"Flagged {len(flagged)} image(s) (top-5% length AND no terminal punctuation -- heuristic, needs manual spot-check):")
    for fname, ln in flagged:
        print(f"  {fname}: {ln} chars")
    if not flagged:
        print("  None flagged.")
else:
    print("No Surya outputs found.")

print("\nDone.")
