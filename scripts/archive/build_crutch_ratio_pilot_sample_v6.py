r"""
OPTIONAL fresh pilot-gate sample for Crutch Ratio v6 -- confirms the matra-swap
plausibility rule (see compute_crutch_ratio_v6.py's docstring) on unseen pairs.

Less urgent than the v4->v5 re-checks: v6's change is a rule grounded in Tamil script
structure (a matra swap on an attested consonant is always a valid syllable), not a
fitted threshold, so it isn't at the same overfitting risk a numeric cutoff is. Still
worth one light confirmatory pass before treating it as final -- this project's own
convention has been to never trust a same-sample result, and this makes sure the rule
didn't have some other unintended effect on the "attach"/"confusable_base_pair" cases
it did NOT change.

Identical sampling/output logic to the earlier build_crutch_ratio_pilot_sample*.py
scripts (round-robin stratified across predicted quadrant, excluding
deletion/insertion rows) -- only the source dataset (v6's classified CSVs), the
random seed, and the output filename differ.

Run from the project root (E:\tamil-ocr-benchmark), same folder as
compute_crutch_ratio_v6.py, AFTER running that script:

    python scripts\build_crutch_ratio_pilot_sample_v6.py

Writes crutch_ratio_pilot_sample_v6.csv -- same columns as the earlier pilot sample
files.
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compute_crutch_ratio_v6 as crutch

PILOT_SAMPLE_SIZE = 60
# distinct from v1(seed), v2(seed+1), F4-extension(seed+2), v3 crutch pilot(seed+3),
# v4 crutch pilot(seed+4), v5 crutch pilot(seed+5)
PILOT_RANDOM_SEED = 42 + 6

QUADRANTS_TO_SAMPLE = (
    "reciting", "misreading", "ambiguous",
    "structural_breakdown_hallucination", "structural_breakdown_unrelated",
)


def main():
    candidates = []  # (dataset, engine, ref, hyp, predicted_quadrant)

    for dataset_name, dataset_dir in crutch.DATASETS.items():
        in_csv = dataset_dir / f"f3_crutch_classified_v6_{dataset_name}.csv"
        if not in_csv.exists():
            print(f"{dataset_name}: {in_csv} not found -- run compute_crutch_ratio_v6.py "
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

    pilot_path = Path("crutch_ratio_pilot_sample_v6.csv")
    try:
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    except PermissionError:
        import datetime
        pilot_path = Path(f"crutch_ratio_pilot_sample_v6_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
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
