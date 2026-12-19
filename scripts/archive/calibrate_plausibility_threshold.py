r"""
Calibrates the Crutch Ratio plausibility threshold against real human judgment, instead of
using an arbitrary unsupervised statistic (the current "median of distinct-type frequency",
value=6.5 on this corpus). The round-5 pilot check (kappa=0.40 on the full quadrant label)
found that 14 of 15 plausibility-axis mismatches went the SAME direction -- the algorithm
called something "rare" that the human annotator called "ordinary" -- so the fix is not
noise-reduction, it is threshold recalibration: find the frequency cutoff that best
reproduces the 60 human yes/no plausibility judgments already collected, using the same
build_frequency_table() the metric itself uses (imported, not copy-pasted).

CAVEAT this script prints up front: calibrating and validating a threshold on the SAME 60
rows overstates how well it will generalize (this is standard train/test leakage) -- treat
the number this prints as "this threshold matches the pairs we've checked," not "this
threshold is now validated." The right next step after applying it is a FRESH pilot draw
(seed +4, following this project's own convention of never re-validating on the same rows
twice) to confirm the recalibrated threshold holds up on pairs it never saw.

Run from the project root (E:\tamil-ocr-benchmark), same folder as compute_crutch_ratio_v3.py.
Needs crutch_ratio_pilot_sample_ADJUDICATED.csv (the file Claude sent back after you filled in
the pilot check) in the same folder.

    python scripts\calibrate_plausibility_threshold.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compute_crutch_ratio_v3 as crutch

ADJUDICATED_CSV = Path("crutch_ratio_pilot_sample_ADJUDICATED.csv")


def youden_j(tp, tn, fp, fn):
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return sens + spec - 1, sens, spec


def evaluate_threshold(rows, freq, threshold):
    tp = tn = fp = fn = 0
    for hyp, human_high in rows:
        algo_high = freq.get(hyp, 0) >= threshold
        if algo_high and human_high: tp += 1
        elif not algo_high and not human_high: tn += 1
        elif algo_high and not human_high: fp += 1
        else: fn += 1
    agree = tp + tn
    j, sens, spec = youden_j(tp, tn, fp, fn)
    return agree, j, sens, spec, (tp, tn, fp, fn)


def main():
    if not ADJUDICATED_CSV.exists():
        print(f"ERROR: {ADJUDICATED_CSV} not found next to this script.")
        return

    rows = []
    with open(ADJUDICATED_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            hyp = r["hyp_piece"]
            human_high = r["human_plausible_common_unit"].strip().lower() == "yes"
            rows.append((hyp, human_high))
    n = len(rows)
    print(f"Loaded {n} human-adjudicated pairs from {ADJUDICATED_CSV}", flush=True)

    print("\nBuilding the same pooled akshara-frequency table the metric itself uses...", flush=True)
    freq = crutch.build_frequency_table()
    current_threshold = crutch.plausibility_threshold(freq)
    print(f"  {len(freq)} distinct types, current (median-based) threshold = {current_threshold}", flush=True)

    agree0, j0, sens0, spec0, conf0 = evaluate_threshold(rows, freq, current_threshold)
    print(f"\nCurrent threshold ({current_threshold}) vs human plausibility judgments: "
          f"{agree0}/{n} agree ({agree0/n:.1%}), Youden's J={j0:.3f} "
          f"(sensitivity={sens0:.3f}, specificity={spec0:.3f})", flush=True)
    print(f"  confusion (tp,tn,fp,fn) = {conf0}  "
          f"[fp = algo said common, human said rare; fn = algo said rare, human said common]", flush=True)

    # Sweep every distinct frequency value actually observed as a candidate cutoff --
    # the optimum threshold, if one exists, is always exactly at one of these boundaries.
    candidates = sorted(set(freq.values())) or [0]
    results = []
    for t in candidates:
        agree, j, sens, spec, conf = evaluate_threshold(rows, freq, t)
        results.append((t, agree, j, sens, spec, conf))

    best_by_agree = max(results, key=lambda x: x[1])
    best_by_j = max(results, key=lambda x: x[2])

    print(f"\nSwept {len(candidates)} candidate thresholds (every distinct frequency value in the table).")
    print(f"\nBest by raw agreement: threshold={best_by_agree[0]}  "
          f"{best_by_agree[1]}/{n} agree ({best_by_agree[1]/n:.1%})  J={best_by_agree[2]:.3f}")
    print(f"Best by Youden's J (balances both error directions, not just raw count): "
          f"threshold={best_by_j[0]}  {best_by_j[1]}/{n} agree ({best_by_j[1]/n:.1%})  J={best_by_j[2]:.3f}")

    print("\nCAVEAT: this is calibrated AND evaluated on the same 60 rows -- treat this as "
          "'this threshold reproduces the pairs we've already checked', not as validated on "
          "unseen data. Re-run the pilot-gate check on a FRESH sample (new seed) after applying "
          "whichever threshold you pick, before trusting the improved kappa.")


if __name__ == "__main__":
    main()
