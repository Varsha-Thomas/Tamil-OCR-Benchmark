r"""
F4 v2 -- a refined DAEP classify() rule, proposed and validated in response to the moderate
(kappa=0.45 / 0.575) inter-annotator agreement found in the two v1 pilot checks.

Run from the project root (E:\tamil-ocr-benchmark), same folder as run_asis_daep.py:

    python scripts\run_asis_daep_v2.py

DOES NOT MODIFY OR RE-RUN v1. Imports every low-level piece unchanged from run_asis_daep.py
(segmentation, alignment, ground-truth loading, catastrophic-CER exclusion) -- only the
classify() rule differs. Writes its own separate output files (asis_daep_results_v2_<dataset>.csv,
asis_daep_summary_v2_<dataset>.csv, asis_daep_catastrophic_v2_<dataset>.csv), so v1's numbers,
already reported as final in the paper, are untouched and stay directly comparable.

WHAT CHANGED AND WHY (designed from the qualitative disagreement pattern in both v1 pilot
checks, fixed BEFORE looking at any fresh validation data -- NOT fit to the exact rows that
revealed the pattern, which would be circular):

  1. Virama-drop => matra, not base. Both v1 pilot rounds independently flagged the same
     specific case (ref ends in virama, hyp is the identical consonant chain minus the
     virama, or vice versa) as feeling like a vowel-quality change rather than a consonant
     change -- round 1 flagged it in Claude's own draft notes, round 2's real independent
     annotator hit the identical pattern (ref் -> ref) and called it matra too.

  2. Before accepting a "base" classification (base differs, matra sides trivially equal),
     two structural-severity checks now run first:
       a. Does the hypothesis's base component contain ANY Tamil-block character
          (U+0B80-U+0BFF)? If not, the OCR output isn't Tamil script at all here (a digit,
          Latin, Tibetan, Telugu, ...) -- reclassify as compound. This is the majority
          driver of round 2's 16/17 same-direction disagreement (predicted base, human
          compound): non-Tamil vowel marks aren't in MATRA_CODEPOINTS, so matra_diff comes
          out False by construction whenever the reference itself had no matra to begin
          with, silently hiding a total, unrelated substitution behind a "base differs"
          label.
       b. Does the grapheme-cluster count of the hypothesis's base component match the
          reference's? A single-cluster reference base replaced by a multi-cluster
          hypothesis base (or vice versa) is a structural size mismatch, not a same-slot
          letter swap -- reclassify as compound.
     Neither check fires on a clean single-Tamil-letter-for-another swap (e.g. \u0bb5 -> \u0baf,
     both a single Tamil consonant, one cluster each) -- that stays "base", same as v1.

  KNOWN, ACKNOWLEDGED LIMIT: human annotation itself was not perfectly consistent on this
  exact boundary in the v1 data (one row -- \u0ba4->f -- was called compound, a structurally
  identical row -- \u0ba8->c -- was called base, both single-Tamil-consonant-replaced-by-
  single-Latin-letter). No rule can achieve perfect agreement against an annotator who
  wasn't perfectly self-consistent on this exact point. The goal here is shifting the
  majority pattern, not eliminating disagreement -- which is exactly why this needs a FRESH
  blind pilot check rather than being declared "fixed" from the v1 data alone.

EXTENSION (2026-09-25): adds hw_words_tamil_sample and synthetic_indicstr_tamil_sample --
the same two datasets F3's confusion taxonomy was just extended to -- which F4/DAEP had
never covered. Added here, in EXTRA_DATASETS below, rather than by editing run_asis_daep.py's
DATASETS constant, so v1 (base.py) stays completely untouched, exactly as its own docstring
promises. synthetic_indicstr_tamil_sample needs the identical two fixes F3's extension
needed, for the identical reason (it shares indicstr12_sample's engine-output pool, keyed by
its own ground-truth stems, which are bare numeric IDs with an embedded dot, e.g.
"0_27.0_27497" -- NOT a filename with a real extension): ENGINE_ROOT_OVERRIDE (pool files are
named "sit_<stem>.txt") and a raw-stem ground-truth loader (Path(...).stem truncates "0_27.
0_27497" to "0_27" otherwise, corrupting every lookup). hw_words_tamil_sample needs neither --
its ground_truth.tsv stems have real extensions, same as the original three datasets.

IMPORTANT: these two new datasets are DELIBERATELY EXCLUDED from the pooled fresh-pilot-
sample draw at the bottom of this script. The existing asis_daep_pilot_sample_v2.csv already
underwent its own independent blind check (kappa=0.90, reported in the delivered writeup) --
regenerating that file to include rows from datasets that weren't part of that check would
silently invalidate a result that's already been reported as final. The two new datasets'
DAEP numbers are therefore preliminary/NOT pilot-gated until a separate check is run for them
specifically -- same precedent as indicstr12_sample, which was scored first and flagged
unvalidated, then got its own dedicated pilot-gate script and run afterward.
"""
import csv
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_asis_daep as base

VIRAMA = base.VIRAMA
TAMIL_BLOCK = range(0x0B80, 0x0C00)

# ---- extension: two datasets F4 never covered (see module docstring) ----
EXTRA_DATASETS = {
    "hw_words_tamil_sample": Path("data/raw/hw_words_tamil_sample"),
    "synthetic_indicstr_tamil_sample": Path("data/raw/synthetic_indicstr_tamil_sample"),
}
ENGINE_ROOT_OVERRIDE = {
    "synthetic_indicstr_tamil_sample": Path("data/raw/indicstr12_sample"),
}
STEM_PREFIX_OVERRIDE = {
    "synthetic_indicstr_tamil_sample": "sit_",
}
RAW_STEM_DATASETS = {"synthetic_indicstr_tamil_sample"}
PILOT_POOL_DATASETS = set(base.DATASETS.keys())  # unchanged -- keeps the already-gated
                                                   # v2 pilot sample reproducible as-is


def load_ground_truth_v2(gt_path, dataset_name):
    """Same as base.load_ground_truth(), except datasets in RAW_STEM_DATASETS use the
    raw stem string instead of Path(...).stem, which truncates bare numeric-ID stems
    containing an embedded dot (see module docstring)."""
    if dataset_name not in RAW_STEM_DATASETS:
        return base.load_ground_truth(gt_path)
    gt = {}
    with open(gt_path, encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter="\t")
        for row in reader:
            if len(row) < 2:
                continue
            gt[row[0].strip()] = row[1].strip()
    return gt


def is_tamil_char(ch):
    return ord(ch) in TAMIL_BLOCK


def has_any_tamil_char(text):
    return any(is_tamil_char(ch) for ch in text)


def cluster_count(text):
    import regex
    return len(regex.findall(r"\X", text)) if text else 0


def classify_v2(ref_akshara, hyp_akshara):
    # unchanged: anagram/reorder check first
    if ref_akshara != hyp_akshara and Counter(ref_akshara) == Counter(hyp_akshara):
        return "attach"

    # NEW: virama-drop is a matra-type change, not a base-type one.
    if ref_akshara == hyp_akshara + VIRAMA or hyp_akshara == ref_akshara + VIRAMA:
        return "matra"

    r_base, r_matra = base.split_components(ref_akshara)
    h_base, h_matra = base.split_components(hyp_akshara)
    base_diff = r_base != h_base
    matra_diff = r_matra != h_matra

    if base_diff and matra_diff:
        return "compound"
    if base_diff:
        # NEW: two structural-severity checks before accepting a plain "base" label
        if not has_any_tamil_char(h_base):
            return "compound"
        if cluster_count(r_base) != cluster_count(h_base):
            return "compound"
        return "base"
    if matra_diff:
        return "matra"
    return "compound"  # shouldn't happen if ref_akshara != hyp_akshara, but stay exhaustive


def score_asis_daep_v2(ref_text, hyp_text):
    ref_a = base.akshara_segments(ref_text)
    hyp_a = base.akshara_segments(hyp_text)
    ops = base.levenshtein_ops(ref_a, hyp_a)
    a_total = len(ref_a)
    a_intact = 0
    categories = Counter()
    pilot_rows = []
    for op in ops:
        if op[0] == "match":
            a_intact += 1
        elif op[0] == "sub":
            _, ri, hi = op
            cat = classify_v2(ref_a[ri], hyp_a[hi])
            categories[cat] += 1
            pilot_rows.append(("sub", ref_a[ri], hyp_a[hi], cat))
        elif op[0] == "del":
            _, ri, _ = op
            categories["compound"] += 1
            pilot_rows.append(("del", ref_a[ri], "", "compound"))
    asis = a_intact / a_total if a_total else 1.0
    daep = {c: categories.get(c, 0) for c in ("base", "matra", "attach", "compound")}
    return {"a_total": a_total, "a_intact": a_intact, "asis": asis,
            "daep_counts": daep, "pilot_rows": pilot_rows}


def main():
    # sanity check against the SDD's own worked example before touching real data
    r = score_asis_daep_v2("\u0b85\u0b95\u0bcd\u0bb7\u0bb0\u0bae\u0bcd", "\u0b85\u0b95\u0bcd\u0b9a\u0bb0\u0bae\u0bcd")
    assert abs(r["asis"] - 0.75) < 1e-9, f"SDD worked example ASIS mismatch: {r['asis']}"
    assert r["daep_counts"]["base"] == 1, f"SDD worked example DAEP_base mismatch: {r['daep_counts']}"
    print("SDD worked example check: PASS (ASIS=75.0%, DAEP_base=25.0%, v2 unchanged from v1 here)\n", flush=True)

    all_pilot_candidates = []
    all_datasets = {**base.DATASETS, **EXTRA_DATASETS}
    for dataset_name, dataset_dir in all_datasets.items():
        gt_path = dataset_dir / "ground_truth.tsv"
        if not gt_path.exists():
            print(f"{dataset_name}: {gt_path} not found, skipping", flush=True)
            continue
        gt_raw = load_ground_truth_v2(gt_path, dataset_name)
        gt = {stem: val for stem, val in gt_raw.items() if val.strip()}
        gated_note = "" if dataset_name in PILOT_POOL_DATASETS else \
            "  [NOT pilot-gated yet -- DAEP numbers preliminary, see module docstring]"
        print(f"\n=== {dataset_name}: {len(gt)} ground-truth entries ==={gated_note}", flush=True)

        per_image_rows = []
        catastrophic_rows = []
        summary_rows = []

        engine_root = ENGINE_ROOT_OVERRIDE.get(dataset_name, dataset_dir)
        pool_prefix = STEM_PREFIX_OVERRIDE.get(dataset_name, "")
        for engine, dirname in base.ENGINES.items():
            out_dir = engine_root / dirname
            if not out_dir.exists():
                continue
            engine_cers, engine_asis = [], []
            engine_daep_sum = Counter()
            n_used = n_catastrophic = 0

            for stem, ref_text in gt.items():
                txt_path = out_dir / f"{pool_prefix}{stem}.txt"
                if not txt_path.exists():
                    continue
                hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
                cer_g = base.grapheme_cer(ref_text, hyp_text)
                engine_cers.append(cer_g)
                if cer_g >= base.CATASTROPHIC_CER_THRESHOLD:
                    n_catastrophic += 1
                    catastrophic_rows.append({"dataset": dataset_name, "engine": engine,
                                               "image": stem, "cer_g": round(cer_g, 4)})
                    continue
                r = score_asis_daep_v2(ref_text, hyp_text)
                n_used += 1
                engine_asis.append(r["asis"])
                for cat, cnt in r["daep_counts"].items():
                    engine_daep_sum[cat] += cnt
                per_image_rows.append({
                    "dataset": dataset_name, "engine": engine, "image": stem,
                    "cer_g": round(cer_g, 4), "a_total": r["a_total"], "a_intact": r["a_intact"],
                    "asis": round(r["asis"], 4),
                    "daep_base": r["daep_counts"]["base"], "daep_matra": r["daep_counts"]["matra"],
                    "daep_attach": r["daep_counts"]["attach"], "daep_compound": r["daep_counts"]["compound"],
                })
                if dataset_name in PILOT_POOL_DATASETS:
                    for op_type, ref_piece, hyp_piece, cat in r["pilot_rows"]:
                        all_pilot_candidates.append((dataset_name, engine, stem, op_type, ref_piece, hyp_piece, cat))

            if not engine_cers:
                continue
            median_cer = round(statistics.median(engine_cers), 4)
            total_a = sum(row["a_total"] for row in per_image_rows
                          if row["dataset"] == dataset_name and row["engine"] == engine)
            total_intact = sum(row["a_intact"] for row in per_image_rows
                                if row["dataset"] == dataset_name and row["engine"] == engine)
            micro_asis = round(total_intact / total_a, 4) if total_a else 0.0
            micro_daep = {c: round(engine_daep_sum[c] / total_a, 4) if total_a else 0.0
                          for c in ("base", "matra", "attach", "compound")}
            print(f"  {engine}: {n_used} images scored ({n_catastrophic} catastrophic excluded), "
                  f"median CER={median_cer}", flush=True)
            print(f"    ASIS (micro): {micro_asis*100:.1f}%   DAEP (v2, micro): "
                  f"base={micro_daep['base']*100:.1f}% matra={micro_daep['matra']*100:.1f}% "
                  f"attach={micro_daep['attach']*100:.1f}% compound={micro_daep['compound']*100:.1f}%",
                  flush=True)
            summary_rows.append({
                "dataset": dataset_name, "engine": engine, "n_images_used": n_used,
                "catastrophic_excluded": n_catastrophic, "median_cer": median_cer,
                "micro_asis": micro_asis,
                "micro_daep_base": micro_daep["base"], "micro_daep_matra": micro_daep["matra"],
                "micro_daep_attach": micro_daep["attach"], "micro_daep_compound": micro_daep["compound"],
                "pilot_gated": dataset_name in PILOT_POOL_DATASETS,
            })

        if per_image_rows:
            out_csv = dataset_dir / f"asis_daep_results_v2_{dataset_name}.csv"
            with open(out_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(per_image_rows[0].keys()))
                writer.writeheader(); writer.writerows(per_image_rows)
            print(f"  Wrote {len(per_image_rows)} rows to {out_csv}", flush=True)
        if summary_rows:
            sum_csv = dataset_dir / f"asis_daep_summary_v2_{dataset_name}.csv"
            with open(sum_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
                writer.writeheader(); writer.writerows(summary_rows)
            print(f"  Wrote {len(summary_rows)} rows to {sum_csv}", flush=True)
        if catastrophic_rows:
            cat_csv = dataset_dir / f"asis_daep_catastrophic_v2_{dataset_name}.csv"
            with open(cat_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(catastrophic_rows[0].keys()))
                writer.writeheader(); writer.writerows(catastrophic_rows)

    # ---- FRESH pilot sample: exclude every (dataset, engine, image) already used in either
    # v1 pilot check, so the validation is on genuinely unseen rows, not the same 120 that
    # revealed the pattern this rule was designed to fix. ----
    #
    # GUARD (added 2026-09-25, ground-truth-correction re-run): this block used to write
    # asis_daep_pilot_sample_v2.csv UNCONDITIONALLY every time this script ran -- fine the
    # first time, but this script now also needs to be re-run whenever a ground-truth fix
    # changes a dataset's scores (e.g. the self_collected_handwritten GT correction), and an
    # unconditional overwrite would silently wipe the human_category column of the ALREADY-
    # COMPLETED, ALREADY-VALIDATED 60-row blind check (kappa=0.90, reported as final) with a
    # freshly-blank version -- destroying real annotator work with no warning. Skip entirely
    # if that file already exists; delete it yourself first if you deliberately want a new
    # fresh-pilot draw (and only after saving a copy of the completed, annotated version).
    existing_pilot = Path("asis_daep_pilot_sample_v2.csv")
    if existing_pilot.exists():
        print(f"\n  SKIPPING fresh-pilot-sample regeneration: {existing_pilot} already exists "
              f"(this is the completed, kappa=0.90-validated file -- regenerating it would "
              f"overwrite real human annotations with blanks). Delete it yourself first if you "
              f"deliberately want a new draw.", flush=True)
        return

    seen_images = set()
    for fname in ("asis_daep_pilot_sample_FINAL.csv", "asis_daep_pilot_sample_indicstr12_sample_FINAL.csv"):
        p = Path(fname)
        if not p.exists():
            print(f"\n  NOTE: {fname} not found next to this script -- can't exclude its rows "
                  f"from the fresh v2 pilot sample. Copy it here from your earlier download if "
                  f"you want a strictly non-overlapping validation set.", flush=True)
            continue
        with open(p, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                seen_images.add((row["dataset"], row["engine"], row["image"]))
    print(f"\nExcluding {len(seen_images)} already-reviewed (dataset, engine, image) combos "
          f"from the fresh v2 pilot sample.", flush=True)

    fresh_candidates = [c for c in all_pilot_candidates if (c[0], c[1], c[2]) not in seen_images]

    if fresh_candidates:
        rng = random.Random(base.PILOT_RANDOM_SEED + 1)  # different seed from v1, deliberately
        by_category = {}
        for row in fresh_candidates:
            by_category.setdefault(row[6], []).append(row)
        for cat_rows in by_category.values():
            rng.shuffle(cat_rows)
        cats = list(by_category.keys())
        pilot_sample = []
        idx_per_cat = {c: 0 for c in cats}
        while len(pilot_sample) < min(base.PILOT_SAMPLE_SIZE, len(fresh_candidates)):
            progressed = False
            for c in cats:
                if idx_per_cat[c] < len(by_category[c]) and len(pilot_sample) < base.PILOT_SAMPLE_SIZE:
                    pilot_sample.append(by_category[c][idx_per_cat[c]])
                    idx_per_cat[c] += 1
                    progressed = True
            if not progressed:
                break

        pilot_path = Path("asis_daep_pilot_sample_v2.csv")
        try:
            f = open(pilot_path, "w", newline="", encoding="utf-8")
        except PermissionError:
            import datetime
            pilot_path = Path(f"asis_daep_pilot_sample_v2_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
            print(f"  NOTE: default filename locked -- writing to {pilot_path} instead.", flush=True)
            f = open(pilot_path, "w", newline="", encoding="utf-8")
        with f:
            writer = csv.writer(f)
            writer.writerow(["id", "dataset", "engine", "image", "op_type",
                              "ref_akshara", "hyp_akshara", "predicted_category", "human_category"])
            for i, (ds, eng, img, op_type, ref_p, hyp_p, cat) in enumerate(pilot_sample, start=1):
                writer.writerow([i, ds, eng, img, op_type, ref_p, hyp_p, cat, ""])
        print(f"\nWrote {len(pilot_sample)}-row FRESH pilot sample to {pilot_path} "
              f"(category mix: {dict(Counter(r[6] for r in pilot_sample))})", flush=True)


if __name__ == "__main__":
    main()
