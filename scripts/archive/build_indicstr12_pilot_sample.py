r"""
Builds a standalone, indicstr12_sample-ONLY pilot sample for the F4/DAEP hand-adjudication
gate -- separate from run_asis_daep.py's combined pilot sample, which (as of the three-dataset
run on 2026-09-25) pools candidates across all three datasets and isn't guaranteed to give
indicstr12_sample enough of its own stratified representation.

Run from the project root (E:\tamil-ocr-benchmark), same folder as run_asis_daep.py:

    python scripts\build_indicstr12_pilot_sample.py

Reuses every scoring function from run_asis_daep.py unchanged (imported, not copy-pasted) --
same akshara segmentation, same classify() rules, same catastrophic-CER exclusion -- so the
predicted_category values in this pilot sample are directly comparable to indicstr12_sample's
row in asis_daep_summary_indicstr12_sample.csv. Only the sampling scope is different: this
script restricts DATASETS to just indicstr12_sample before building the stratified sample,
instead of pooling across all three.

Writes asis_daep_pilot_sample_indicstr12_sample.csv with the same columns as the main script's
pilot sample (id, dataset, engine, image, op_type, ref_akshara, hyp_akshara, predicted_category,
human_category) -- human_category blank, ready for hand adjudication exactly like before.
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_asis_daep as base

PILOT_SAMPLE_SIZE = base.PILOT_SAMPLE_SIZE
PILOT_RANDOM_SEED = base.PILOT_RANDOM_SEED


def main():
    dataset_name = "indicstr12_sample"
    if dataset_name not in base.DATASETS:
        print(f"ERROR: {dataset_name!r} is not in run_asis_daep.py's DATASETS -- "
              f"nothing to sample from.", flush=True)
        return
    dataset_dir = base.DATASETS[dataset_name]

    gt_path = dataset_dir / "ground_truth.tsv"
    if not gt_path.exists():
        print(f"ERROR: {gt_path} not found.", flush=True)
        return
    gt_raw = base.load_ground_truth(gt_path)
    gt = {stem: val for stem, val in gt_raw.items() if val.strip()}
    print(f"{dataset_name}: {len(gt)} ground-truth entries", flush=True)

    candidates = []  # (dataset, engine, image, op_type, ref, hyp, predicted_category)
    for engine, dirname in base.ENGINES.items():
        out_dir = dataset_dir / dirname
        if not out_dir.exists():
            continue
        n_used = 0
        n_catastrophic = 0
        for stem, ref_text in gt.items():
            txt_path = out_dir / f"{stem}.txt"
            if not txt_path.exists():
                continue
            hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
            cer_g = base.grapheme_cer(ref_text, hyp_text)
            if cer_g >= base.CATASTROPHIC_CER_THRESHOLD:
                n_catastrophic += 1
                continue
            r = base.score_asis_daep(ref_text, hyp_text)
            n_used += 1
            for op_type, ref_piece, hyp_piece, cat in r["pilot_rows"]:
                candidates.append((dataset_name, engine, stem, op_type, ref_piece, hyp_piece, cat))
        print(f"  {engine}: {n_used} images scored, {n_catastrophic} catastrophic excluded, "
              f"{sum(1 for c in candidates if c[1] == engine)} pilot candidates so far", flush=True)

    if not candidates:
        print("No non-intact aksharas found -- nothing to sample.", flush=True)
        return

    # Same stratified-across-predicted-categories sampling as run_asis_daep.py's main pilot
    # sample, just scoped to this one dataset's candidates.
    rng = random.Random(PILOT_RANDOM_SEED)
    by_category = {}
    for row in candidates:
        by_category.setdefault(row[6], []).append(row)
    for cat_rows in by_category.values():
        rng.shuffle(cat_rows)

    cats = list(by_category.keys())
    pilot_sample = []
    idx_per_cat = {c: 0 for c in cats}
    while len(pilot_sample) < min(PILOT_SAMPLE_SIZE, len(candidates)):
        progressed = False
        for c in cats:
            if idx_per_cat[c] < len(by_category[c]) and len(pilot_sample) < PILOT_SAMPLE_SIZE:
                pilot_sample.append(by_category[c][idx_per_cat[c]])
                idx_per_cat[c] += 1
                progressed = True
        if not progressed:
            break

    pilot_path = Path("asis_daep_pilot_sample_indicstr12_sample.csv")
    try:
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    except PermissionError:
        import datetime
        pilot_path = Path(f"asis_daep_pilot_sample_indicstr12_sample_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
        print(f"  NOTE: default filename is locked -- writing to {pilot_path} instead.", flush=True)
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    with f:
        writer = csv.writer(f)
        writer.writerow(["id", "dataset", "engine", "image", "op_type",
                          "ref_akshara", "hyp_akshara", "predicted_category", "human_category"])
        for i, (ds, eng, img, op_type, ref_p, hyp_p, cat) in enumerate(pilot_sample, start=1):
            writer.writerow([i, ds, eng, img, op_type, ref_p, hyp_p, cat, ""])
    print(f"\nWrote {len(pilot_sample)}-row pilot sample to {pilot_path} "
          f"(category mix: {dict(Counter(r[6] for r in pilot_sample))})", flush=True)


if __name__ == "__main__":
    main()
