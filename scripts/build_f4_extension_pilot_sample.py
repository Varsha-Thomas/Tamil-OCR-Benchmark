r"""
Builds a standalone pilot sample for the F4/DAEP hand-adjudication gate, scoped to ONLY
the two datasets run_asis_daep_v2.py's extension added (hw_words_tamil_sample and
synthetic_indicstr_tamil_sample) -- neither has ever been pilot-gated. Pools the two
together in one 60-row stratified draw (one blind-annotation round instead of two),
which follows run_asis_daep_v2.py's OWN established convention (it already pools all of
base.DATASETS together for its one pilot draw) rather than indicstr12_sample's older,
one-dataset-per-script precedent from before v2 existed.

Run from the project root (E:\tamil-ocr-benchmark), same folder as run_asis_daep_v2.py:

    python scripts\build_f4_extension_pilot_sample.py

Scores with classify_v2 (run_asis_daep_v2.py's refined rule, validated by the round-3
kappa=0.90 check) -- NOT v1's classify() -- since v2 is the rule these two datasets were
extended and reported under; predicted_category values here are directly comparable to
asis_daep_summary_v2_<dataset>.csv. Reuses run_asis_daep.py and run_asis_daep_v2.py's
functions unchanged (imported, not copy-pasted): same akshara segmentation, same
catastrophic-CER exclusion, same ENGINE_ROOT_OVERRIDE/STEM_PREFIX_OVERRIDE/raw-stem
handling synthetic_indicstr_tamil_sample needs for its shared indicstr12_sample pool.

Writes asis_daep_pilot_sample_f4_extension.csv with the same columns as every earlier
pilot sample (id, dataset, engine, image, op_type, ref_akshara, hyp_akshara,
predicted_category, human_category) -- human_category blank, ready for hand
adjudication exactly like before.
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_asis_daep as base
import run_asis_daep_v2 as v2

PILOT_SAMPLE_SIZE = base.PILOT_SAMPLE_SIZE
PILOT_RANDOM_SEED = base.PILOT_RANDOM_SEED + 2  # distinct from both v1 (seed) and v2 (seed+1)

DATASETS = v2.EXTRA_DATASETS  # hw_words_tamil_sample, synthetic_indicstr_tamil_sample


def main():
    candidates = []  # (dataset, engine, image, op_type, ref, hyp, predicted_category)

    for dataset_name, dataset_dir in DATASETS.items():
        gt_path = dataset_dir / "ground_truth.tsv"
        if not gt_path.exists():
            print(f"{dataset_name}: {gt_path} not found, skipping", flush=True)
            continue
        gt_raw = v2.load_ground_truth_v2(gt_path, dataset_name)
        gt = {stem: val for stem, val in gt_raw.items() if val.strip()}
        print(f"\n{dataset_name}: {len(gt)} ground-truth entries", flush=True)

        engine_root = v2.ENGINE_ROOT_OVERRIDE.get(dataset_name, dataset_dir)
        pool_prefix = v2.STEM_PREFIX_OVERRIDE.get(dataset_name, "")
        for engine, dirname in base.ENGINES.items():
            out_dir = engine_root / dirname
            if not out_dir.exists():
                continue
            n_used = n_catastrophic = 0
            n_before = len(candidates)
            for stem, ref_text in gt.items():
                txt_path = out_dir / f"{pool_prefix}{stem}.txt"
                if not txt_path.exists():
                    continue
                hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
                cer_g = base.grapheme_cer(ref_text, hyp_text)
                if cer_g >= base.CATASTROPHIC_CER_THRESHOLD:
                    n_catastrophic += 1
                    continue
                r = v2.score_asis_daep_v2(ref_text, hyp_text)
                n_used += 1
                for op_type, ref_piece, hyp_piece, cat in r["pilot_rows"]:
                    candidates.append((dataset_name, engine, stem, op_type, ref_piece, hyp_piece, cat))
            print(f"  {engine}: {n_used} images scored, {n_catastrophic} catastrophic excluded, "
                  f"{len(candidates) - n_before} pilot candidates", flush=True)

    if not candidates:
        print("\nNo non-intact aksharas found -- nothing to sample.", flush=True)
        return

    # Same stratified-across-predicted-categories sampling as every earlier pilot sample.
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

    pilot_path = Path("asis_daep_pilot_sample_f4_extension.csv")
    try:
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    except PermissionError:
        import datetime
        pilot_path = Path(f"asis_daep_pilot_sample_f4_extension_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
        print(f"  NOTE: default filename is locked -- writing to {pilot_path} instead.", flush=True)
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    with f:
        writer = csv.writer(f)
        writer.writerow(["id", "dataset", "engine", "image", "op_type",
                          "ref_akshara", "hyp_akshara", "predicted_category", "human_category"])
        for i, (ds, eng, img, op_type, ref_p, hyp_p, cat) in enumerate(pilot_sample, start=1):
            writer.writerow([i, ds, eng, img, op_type, ref_p, hyp_p, cat, ""])
    print(f"\nWrote {len(pilot_sample)}-row pilot sample to {pilot_path} "
          f"(category mix: {dict(Counter(r[6] for r in pilot_sample))}, "
          f"dataset mix: {dict(Counter(r[0] for r in pilot_sample))})", flush=True)


if __name__ == "__main__":
    main()
