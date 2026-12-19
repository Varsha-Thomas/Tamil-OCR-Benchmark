import csv
from pathlib import Path
import numpy as np
import pandas as pd
import regex
import Levenshtein

BASE = Path("data/raw/indicstr12_sample")
GT_PATH = BASE / "ground_truth.tsv"
ENGINES = {
    "tesseract": BASE / "tesseract_output_v2", "surya": BASE / "surya_output_v2",
    "paddleocr_vl": BASE / "paddleocr_output_v2", "gemini": BASE / "gemini_output_v2",
    "gemma": BASE / "gemma_output_v2", "chandra": BASE / "chandra_output_v2",
    "easyocr": BASE / "easyocr_output",
}

def grapheme_clusters(text):
    return regex.findall(r"\X", text)

def cer(ref_g, hyp_g):
    vocab = {}
    def enc(seq):
        out = []
        for g in seq:
            if g not in vocab:
                vocab[g] = chr(0xE000 + len(vocab))
            out.append(vocab[g])
        return "".join(out)
    ops = Levenshtein.editops(enc(ref_g), enc(hyp_g))
    return len(ops) / max(1, len(ref_g))

gt = {}
with open(GT_PATH, encoding="utf-8-sig") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line: continue
        parts = line.split("\t")
        if len(parts) >= 2: gt[parts[0]] = parts[1]

records = []
for engine, outdir in ENGINES.items():
    for fname, ref_text in gt.items():
        p = outdir / f"{Path(fname).stem}.txt"
        if not p.exists(): continue
        hyp_text = p.read_text(encoding="utf-8", errors="ignore").strip()
        c = cer(grapheme_clusters(ref_text), grapheme_clusters(hyp_text))
        records.append({"filename": fname, "engine": engine, "cer": c})

df = pd.DataFrame(records)
pivot = df.pivot_table(index="filename", columns="engine", values="cer")

print("="*70 + "\nInformal (continuous CER, Pearson) -- already in the doc\n" + "="*70)
print(pivot.corr(method="pearson").round(3))

binary = (pivot > 0).astype(int)  # SDD def: wrong/right at eps=0
print("\n" + "="*70 + "\nSDD-exact F2 -- Matthews phi coefficient on binarized wrong/right\n" + "="*70)
phi = binary.corr(method="pearson")  # Pearson on 0/1 == Matthews phi, exactly
print(phi.round(3))

phi.to_csv(BASE / "f2_matthews_phi_matrix.csv")
print(f"\nWrote {BASE / 'f2_matthews_phi_matrix.csv'}")

# also report raw agreement per pair (SDD says report this ALONGSIDE phi, not instead of it)
print("\n" + "="*70 + "\nRaw agreement (both-right + both-wrong, fraction of lines)\n" + "="*70)
engines_list = list(binary.columns)
agree_rows = []
for i, e1 in enumerate(engines_list):
    for e2 in engines_list[i+1:]:
        both = binary[[e1, e2]].dropna()
        raw_agree = (both[e1] == both[e2]).mean()
        agree_rows.append({"engine_1": e1, "engine_2": e2, "raw_agreement": round(raw_agree, 3), "phi": round(phi.loc[e1, e2], 3)})
agree_df = pd.DataFrame(agree_rows).sort_values("phi", ascending=False)
print(agree_df.to_string(index=False))
agree_df.to_csv(BASE / "f2_raw_agreement_vs_phi.csv", index=False)
print(f"Wrote {BASE / 'f2_raw_agreement_vs_phi.csv'}")
