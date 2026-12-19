r"""
FRESH pilot-gate sample for Crutch Ratio v4 -- validates the recalibrated plausibility
threshold (freq >= 1, see compute_crutch_ratio_v4.py's docstring) on UNSEEN pairs.

WHY A SECOND PILOT SAMPLE: the threshold=1 recalibration was chosen by
calibrate_plausibility_threshold.py using the SAME 60 pairs that exposed the v3
miscalibration (crutch_ratio_pilot_sample_ADJUDICATED.csv). Scoring threshold=1
against those same 60 pairs (90% agreement, kappa not yet recomputed but agreement
jumped from 75%->90%) tells you it reproduces what you already found -- it does NOT
tell you the fix generalizes. This script draws a NEW 60-row sample from v4's own
classified output (f3_crutch_classified_v4_<dataset>.csv) with a seed distinct from
every prior pilot draw in this project, so the recalibrated threshold can be checked
against pairs nobody has looked at yet before anyone cites a v4 kappa.

Identical sampling/output logic to build_crutch_ratio_pilot_sample.py (round-robin
stratified across predicted quadrant, excluding deletion/insertion rows -- see that
script's docstring for the full two-axis-not-one-label rationale, unchanged here) --
only the source dataset (v4's classified CSVs), the random seed, and the output
filename differ.

Run from the project root (E:\tamil-ocr-benchmark), same folder as
compute_crutch_ratio_v4.py, AFTER running that script:

    python scripts\build_crutch_ratio_pilot_sample_v4.py

Writes crutch_ratio_pilot_sample_v4.csv -- same columns as the v3 pilot sample file,
ready for the same blind-annotation xlsx treatment
(build_blind_crutch_pilot_xlsx_v4.py).
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compute_crutch_ratio_v4 as crutch

PILOT_SAMPLE_SIZE = 60
# distinct from v1(seed), v2(seed+1), F4-extension(seed+2), v3 crutch pilot(seed+3)
PILOT_RANDOM_SEED = 42 + 4

QUADRANTS_TO_SAMPLE = (
    "reciting", "misreading", "ambiguous",
    "structural_breakdown_hallucination", "structural_breakdown_unrelated",
)


def main():
    candidates = []  # (dataset, engine, ref, hyp, predicted_quadrant)

    for dataset_name, dataset_dir in crutch.DATASETS.items():
        in_csv = dataset_dir / f"f3_crutch_classified_v4_{dataset_name}.csv"
        if not in_csv.exists():
            print(f"{dataset_name}: {in_csv} not found -- run compute_crutch_ratio_v4.py "
                  f"first, skipping", flush=True)
            continue
        n_used = 0
        with open(in_csv, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                quad = row["quadrant"]
                if quad not in QUADRANTS_TO_SAMPLE:
                    continue
                candidates.append((dataset_name, row["engine"], row["ref"], row["hyp"], quad))
                n_used += 1
        print(f"{dataset_name}: {n_used} adjudicable (non-deletion/insertion) confusion pairs", flush=True)

    if not candidates:
        print("\nNo candidates found -- nothing to sample.", flush=True)
        return

    print(f"\nTotal pool: {len(candidates)} pairs across {len(crutch.DATASETS)} datasets "
          f"(quadrant mix: {dict(Counter(c[4] for c in candidates))})", flush=True)

    rng = random.Random(PILOT_RANDOM_SEED)
    by_quad = {}
    for row in candidates:
        by_quad.setdefault(row[4], []).append(row)
    for rows in by_quad.values():
        rng.shuffle(rows)

    quads = list(by_quad.keys())
    pilot_sample = []
    idx = {q: 0 for q in quads}
    while len(pilot_sample) < min(PILOT_SAMPLE_SIZE, len(candidates)):
        progressed = False
        for q in quads:
            if idx[q] < len(by_quad[q]) and len(pilot_sample) < PILOT_SAMPLE_SIZE:
                pilot_sample.append(by_quad[q][idx[q]])
                idx[q] += 1
                progressed = True
        if not progressed:
            break

    pilot_path = Path("crutch_ratio_pilot_sample_v4.csv")
    try:
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    except PermissionError:
        import datetime
        pilot_path = Path(f"crutch_ratio_pilot_sample_v4_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
        print(f"  NOTE: default filename locked -- writing to {pilot_path} instead.", flush=True)
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    with f:
        writer = csv.writer(f)
        writer.writerow(["id", "dataset", "engine", "ref_piece", "hyp_piece",
                          "predicted_quadrant", "human_visually_similar",
                          "human_plausible_common_unit", "human_is_tamil_script",
                          "human_derived_quadrant", "notes"])
        for i, (ds, eng, ref, hyp, quad) in enumerate(pilot_sample, start=1):
            writer.writerow([i, ds, eng, ref, hyp, quad, "", "", "", "", ""])
    print(f"\nWrote {len(pilot_sample)}-row pilot sample to {pilot_path} "
          f"(quadrant mix: {dict(Counter(r[4] for r in pilot_sample))})", flush=True)


if __name__ == "__main__":
    main()
