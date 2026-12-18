import csv
import re
from pathlib import Path
import sys
sys.path.insert(0, "scripts")
from ocr_output_classifier import classify_output, DATASETS

def load_gt(dataset_name):
    cfg = DATASETS[dataset_name]
    # ground truth lives next to the dataset's own CSV
    gt_dir = cfg["csv"].parent
    gt_path = gt_dir / "ground_truth.tsv"
    gt = {}
    if not gt_path.exists():
        return gt
    with open(gt_path, encoding="utf-8-sig") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) >= 2:
                stem = row[0].strip()
                # handle the "sit_" prefix used by synthetic_indicstr_tamil_sample
                gt[stem] = row[1].strip()
                gt[f"sit_{stem}"] = row[1].strip()
    return gt

TARGETS = ["hw_words_tamil_sample", "indicstr12_sample", "synthetic_indicstr_tamil_sample"]

for dsname in TARGETS:
    cfg = DATASETS[dsname]
    gt = load_gt(dsname)
    rows = list(csv.DictReader(open(cfg["csv"], encoding="utf-8")))
    prows = [r for r in rows if r["engine"] == "paddleocr_vl"]
    out_dir = cfg["sample_dir"] / "paddleocr_output_v2"

    mixed_examples = []
    for r in prows:
        stem = r["image"]
        p = out_dir / f"{stem}.txt"
        text = p.read_text(encoding="utf-8-sig") if p.exists() else ""
        if classify_output(text) == "mixed":
            mixed_examples.append((stem, text.strip()[:100], gt.get(stem, "?")[:60]))

    print(f"=== {dsname}: {len(mixed_examples)} 'mixed' paddleocr_vl outputs (showing up to 8) ===")
    for stem, hyp, ref in mixed_examples[:8]:
        print(f"  {stem}")
        print(f"    hyp: {hyp!r}")
        print(f"    ref: {ref!r}")
    print()
