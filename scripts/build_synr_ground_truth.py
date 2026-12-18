import csv
from pathlib import Path

IMG_DIR = Path("data/raw/indicstr12_sample/images")
ANNOT = Path(r"E:\tamil-ocr-benchmark\downloads\synthetic_r_tamil\test\test_gt.txt")  # adjust path if different from the listing
OUT_DIR = Path("data/raw/synthetic_r_tamil_sample")
OUT_DIR.mkdir(parents=True, exist_ok=True)

sampled = {p.name.replace("synr_", "", 1) for p in IMG_DIR.glob("synr_*")}
print(f"{len(sampled)} sampled files found")

gt = {}
with open(ANNOT, encoding="utf-8-sig") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line: continue
        parts = line.split("\t")
        if len(parts) < 2: continue
        fname = Path(parts[0]).name
        if fname in sampled:
            gt[fname] = parts[1]

print(f"Matched {len(gt)} of {len(sampled)}")
with open(OUT_DIR / "ground_truth.tsv", "w", encoding="utf-8", newline="") as f:
    for fname, text in gt.items():
        f.write(f"{fname}\t{text}\n")
print(f"Wrote {OUT_DIR / 'ground_truth.tsv'}")
