r"""
Pilot-gate hand-adjudication sample for Crutch Ratio's own two axes (visual similarity,
plausibility) -- the one validation step this metric has been missing. Every DAEP category
(base/matra/attach/compound) went through this same kind of check and got kappa 0.90-0.975;
Crutch Ratio's reciting/misreading/ambiguous/structural_breakdown quadrant never has, which
means nobody has confirmed a human would actually call these pairs "reciting" vs "misreading"
the way the algorithm does.

WHY TWO AXES, NOT ONE LABEL: asking an annotator to pick directly from
{reciting, misreading, ambiguous, structural_breakdown} makes them reconstruct the algorithm's
internal reasoning from a label they've never seen defined. Instead this pilot asks the same two
yes/no questions the algorithm itself answers -- "does the wrong reading LOOK like the correct
one?" (visual similarity) and "is the wrong reading a common, ordinary Tamil unit on its own?"
(plausibility) -- plus a third yes/no for whether the wrong reading is even Tamil script. The
human's quadrant is then DERIVED from their two/three answers with the exact same QUADRANT
mapping compute_crutch_ratio_v3.py uses, so this pilot-gates the axes directly rather than a
label that hides which axis (if either) is the one that's wrong.

Run from the project root (E:\tamil-ocr-benchmark), same folder as compute_crutch_ratio_v3.py:

    python scripts\build_crutch_ratio_pilot_sample.py

Reuses compute_crutch_ratio_v3.py's own DATASETS dict and QUADRANT-equivalent logic (imported,
not copy-pasted) so this pilot sample is drawn from -- and directly comparable to -- the exact
rows crutch_ratio_summary_v3.csv was built from. Draws from f3_crutch_classified_v3_<dataset>.csv
(the output of compute_crutch_ratio_v3.py -- run that first if these don't exist yet), excluding
deletion/insertion rows (quadrant="n/a" there -- nothing on the visual/plausibility axes to
adjudicate).

Writes crutch_ratio_pilot_sample.csv: id, dataset, engine, ref_piece, hyp_piece,
predicted_quadrant, human_visually_similar, human_plausible_common_unit, human_is_tamil_script,
human_derived_quadrant (blank, computed after adjudication), notes.
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compute_crutch_ratio_v3 as crutch

PILOT_SAMPLE_SIZE = 60
PILOT_RANDOM_SEED = 42 + 3  # distinct from v1(seed), v2(seed+1), F4-extension(seed+2)

QUADRANTS_TO_SAMPLE = (
    "reciting", "misreading", "ambiguous",
    "structural_breakdown_hallucination", "structural_breakdown_unrelated",
)


def main():
    candidates = []  # (dataset, engine, ref, hyp, predicted_quadrant)

    for dataset_name, dataset_dir in crutch.DATASETS.items():
        in_csv = dataset_dir / f"f3_crutch_classified_v3_{dataset_name}.csv"
        if not in_csv.exists():
            print(f"{dataset_name}: {in_csv} not found -- run compute_crutch_ratio_v3.py "
                  f"first, skipping", flush=True)
            continue
        n_used = 0
        with open(in_csv, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                quad = row["quadrant"]
                if quad not in QUADRANTS_TO_SAMPLE:
                    continue  # skips deletion/insertion rows, n/a on both axes
                candidates.append((dataset_name, row["engine"], row["ref"], row["hyp"], quad))
                n_used += 1
        print(f"{dataset_name}: {n_used} adjudicable (non-deletion/insertion) confusion pairs", flush=True)

    if not candidates:
        print("\nNo candidates found -- nothing to sample.", flush=True)
        return

    print(f"\nTotal pool: {len(candidates)} pairs across {len(crutch.DATASETS)} datasets "
          f"(quadrant mix: {dict(Counter(c[4] for c in candidates))})", flush=True)

    # Same stratified-across-predicted-category sampling as every earlier pilot sample in
    # this project (ASIS-DAEP v1/v2, F4 extension): round-robin across quadrant buckets so
    # all five are represented, not just whichever is most common in the raw pool.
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

    pilot_path = Path("crutch_ratio_pilot_sample.csv")
    try:
        f = open(pilot_path, "w", newline="", encoding="utf-8")
    except PermissionError:
        import datetime
        pilot_path = Path(f"crutch_ratio_pilot_sample_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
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
