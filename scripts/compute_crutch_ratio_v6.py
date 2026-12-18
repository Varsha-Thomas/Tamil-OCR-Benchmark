"""
Crutch Ratio v6: same two-axis (visual similarity x linguistic plausibility) taxonomy
as v3/v4/v5, with a STRUCTURAL fix to the plausibility axis for matra-swap pairs,
replacing another round of threshold-tuning.

WHY THE THRESHOLD APPROACH HIT A WALL: v5 (threshold=4, chosen from the agreement/
misreading-count trade-off) improved overall pilot-gate kappa from 0.40 to 0.51 on a
FRESH, unseen 60-pair sample -- a real, validated gain. But the round-6 pilot check
also found that of the 4 pairs the algorithm classified "misreading" in that fresh
sample, the human annotator called ALL 4 "ambiguous" instead (0/4 agreement):

    சொ -> சோ   (short-O matra swapped for long-O, same consonant ச)
    மு -> மூ   (short-U matra swapped for long-U, same consonant ம)
    யா -> யோ   (long-A matra swapped for long-O, same consonant ய)
    ண  -> ணா   (bare consonant vs. +long-A matra, same consonant ண)

Every one is a MATRA-basis visual-similarity pair (same base consonant, only the
vowel sign differs) -- and every one is, by the structure of Tamil orthography
itself, an entirely ordinary, well-formed syllable: any real Tamil consonant
combined with any vowel sign produces a legitimate, pronounceable unit. That is a
fact about how the script works, not something that needs to be looked up in a
frequency table. v3/v4/v5 all scored plausibility for a matra-swap hyp piece the
SAME way as any other piece -- by checking how many times that exact string happened
to appear in this project's own small pooled ground truth (~192 distinct types from
four benchmark datasets). That is fine for catching genuinely rare or malformed
output, but it was never a reliable test for "is this an ordinary Tamil syllable" in
the matra-swap case specifically: a perfectly common syllable can easily be rare or
absent in a corpus this small, no matter where the frequency cutoff is set. That is
why sweeping the threshold (v4's 1, v5's 4) could improve agreement broadly but could
never fix this particular failure mode -- the problem was never the cutoff value, it
was using corpus-internal frequency as the plausibility test for matra swaps at all.

v6 FIX: when the visual-similarity axis fires because of a matra swap specifically
(visual_basis == "matra"), plausibility is now "high" by construction -- the
consonant is already attested (it came from the reference), and pairing an attested
consonant with a different (also always-valid) vowel sign cannot make it linguistically
implausible. The frequency-threshold test (still threshold=4, the value validated in
v5) is UNCHANGED for the other two ways the visual axis can fire -- "attach" (same
components, different order) and "confusable_base_pair" (a different but shape-
confusable consonant) -- where "is this common" genuinely isn't decidable from the
shapes alone and a frequency signal is still the right tool.

This is a rule grounded in Tamil script structure, not another fitted number, so
(unlike v4's and v5's threshold choices) it is not at risk of overfitting to the
handful of pilot pairs that happened to expose it -- but it should still get a light
confirmatory check on fresh pairs before being treated as final, same as every other
change in this project.

Everything else (visual-similarity axis, CONFUSABLE_BASE_GROUPS, hyp_script split,
QUADRANT mapping, thin-sample guard, summary/report logic) is UNCHANGED from v3/v4/v5.

Run from the project root (E:\\tamil-ocr-benchmark) after run_f3_confusion_extend.py
has produced f3_confusion_taxonomy_<dataset>.csv for all four datasets (same
prerequisite as v3/v4/v5 -- this script does not re-derive that):

    python scripts\\compute_crutch_ratio_v6.py

v6 writes to DIFFERENT filenames than v1-v5 so every earlier run's output CSV stays
on disk unchanged for comparison/audit -- nothing is overwritten.

Output per dataset:
  f3_crutch_classified_v6_<dataset>.csv  -- same shape as v3/v4/v5's, from v6's rule.
Output once, combined:
  crutch_ratio_summary_v6.csv  -- same shape as v3/v4/v5's crutch_ratio_summary_*.csv.
"""
import csv
import unicodedata
from collections import Counter
from pathlib import Path

import regex

# v5's calibrated threshold, still used for the "attach" and "confusable_base_pair"
# visual-similarity bases (see module docstring -- only "matra" is now rule-based).
CALIBRATED_THRESHOLD = 4

DATASETS = {
    "self_collected_handwritten": Path("data/raw/self_collected_handwritten"),
    "synthetic_r_tamil_sample": Path("data/raw/synthetic_r_tamil_sample"),
    "hw_words_tamil_sample": Path("data/raw/hw_words_tamil_sample"),
    "synthetic_indicstr_tamil_sample": Path("data/raw/synthetic_indicstr_tamil_sample"),
}

# ---- verbatim from run_f3_confusion_extend.py: same segmentation the F3 pairs use ----

def grapheme_clusters(text):
    return regex.findall(r"\X", text.strip())


# ---- verbatim from run_asis_daep.py: visual-similarity proxy via base/matra split ----

MATRA_CODEPOINTS = {
    "\u0bbe", "\u0bbf", "\u0bc0", "\u0bc1", "\u0bc2",
    "\u0bc6", "\u0bc7", "\u0bc8", "\u0bca", "\u0bcb", "\u0bcc", "\u0bd7",
}


def split_components(akshara):
    i = len(akshara)
    while i > 0 and akshara[i - 1] in MATRA_CODEPOINTS:
        i -= 1
    return akshara[:i], akshara[i:]


def classify(ref_piece, hyp_piece):
    if ref_piece != hyp_piece and Counter(ref_piece) == Counter(hyp_piece):
        return "attach"
    r_base, r_matra = split_components(ref_piece)
    h_base, h_matra = split_components(hyp_piece)
    base_diff = r_base != h_base
    matra_diff = r_matra != h_matra
    if base_diff and matra_diff:
        return "compound"
    if base_diff:
        return "base"
    if matra_diff:
        return "matra"
    return "compound"  # shouldn't happen if ref_piece != hyp_piece, but stay exhaustive


# v2 (unchanged in v4/v5/v6): visually confusable but structurally different consonant pairs.
CONFUSABLE_BASE_GROUPS = [
    {"ள", "ன"},   # retroflex LA vs alveolar NA -- near-identical loop shape
    {"ற", "ர"},   # hard RA vs soft RA -- differ by one small loop
    {"ந", "ம"},   # dental NA vs MA -- similar curved strokes
    {"ட", "ண"},   # hard retroflex TA vs retroflex NA
    {"ல", "ள"},   # dental LA vs retroflex LA
    {"உ", "ஊ"},   # independent vowel short U vs long U
    {"ஒ", "ஓ"},   # independent vowel short O vs long O
    {"எ", "ஏ"},   # independent vowel short E vs long E
]
VIRAMA = "்"


def strip_virama(base):
    return base[:-1] if base.endswith(VIRAMA) else base


def confusable_base_pair(r_base, h_base):
    rb, hb = strip_virama(r_base), strip_virama(h_base)
    if rb == hb:
        return False
    return any(rb in group and hb in group for group in CONFUSABLE_BASE_GROUPS)


def visual_similarity(ref_piece, hyp_piece):
    """Returns (axis_visual, visual_basis)."""
    cat = classify(ref_piece, hyp_piece)
    if cat in ("matra", "attach"):
        return "high", cat
    r_base, _ = split_components(ref_piece)
    h_base, _ = split_components(hyp_piece)
    if confusable_base_pair(r_base, h_base):
        return "high", "confusable_base_pair"
    return "low", cat


def hyp_script(hyp_piece):
    if not hyp_piece:
        return "non_tamil"
    return "tamil" if all(0x0B80 <= ord(ch) <= 0x0BFF for ch in hyp_piece) else "non_tamil"


# ---- pooled akshara-frequency table (linguistic-plausibility axis, non-matra cases) ----

def build_frequency_table():
    freq = Counter()
    for dataset_name, dataset_dir in DATASETS.items():
        gt_path = dataset_dir / "ground_truth.tsv"
        if not gt_path.exists():
            print(f"  (frequency table: {gt_path} not found, skipping)", flush=True)
            continue
        with open(gt_path, encoding="utf-8-sig") as f:
            reader = csv.reader(f, delimiter="\t")
            for row in reader:
                if len(row) < 2:
                    continue
                text = unicodedata.normalize("NFC", row[1].strip())
                freq.update(grapheme_clusters(text))
    return freq


def plausibility_threshold(freq):
    return CALIBRATED_THRESHOLD


def plausibility(hyp_piece, freq, threshold, visual_basis):
    # v6: a matra swap on an already-attested consonant is an ordinary Tamil syllable
    # by construction -- don't test it against a frequency table too small to reflect
    # general Tamil letter frequency (see module docstring). "attach" and
    # "confusable_base_pair" still use the calibrated frequency threshold.
    if visual_basis == "matra":
        return "high"
    return "high" if freq.get(hyp_piece, 0) >= threshold else "low"


QUADRANT = {
    ("high", "high"): "ambiguous",
    ("high", "low"): "misreading",
    ("low", "high"): "reciting",
    ("low", "low"): "structural_breakdown",
}


def main():
    print("Building pooled akshara-frequency table across all four datasets...", flush=True)
    freq = build_frequency_table()
    threshold = plausibility_threshold(freq)
    print(f"  {len(freq)} distinct grapheme types pooled, "
          f"frequency threshold (non-matra cases) = {threshold}; matra-swap pairs are "
          f"now plausibility='high' by construction (v6 rule change)", flush=True)

    per_dataset_engine = {}
    pooled_engine = {}

    for dataset_name, dataset_dir in DATASETS.items():
        in_csv = dataset_dir / f"f3_confusion_taxonomy_{dataset_name}.csv"
        if not in_csv.exists():
            print(f"\n{dataset_name}: {in_csv} not found -- run "
                  f"run_f3_confusion_extend.py first, skipping", flush=True)
            continue

        out_rows = []
        with open(in_csv, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ref_piece = row["ref"]
                hyp_piece = row["hyp"]
                count = int(row["count"])
                engine = row["engine"]

                if hyp_piece == ".":
                    axis_v, visual_basis, axis_p, h_script, quad = "n/a", "n/a", "n/a", "n/a", "deletion"
                elif ref_piece == ".":
                    axis_v, visual_basis, axis_p, h_script, quad = "n/a", "n/a", "n/a", "n/a", "insertion"
                else:
                    axis_v, visual_basis = visual_similarity(ref_piece, hyp_piece)
                    axis_p = plausibility(hyp_piece, freq, threshold, visual_basis)
                    h_script = hyp_script(hyp_piece)
                    quad = QUADRANT[(axis_v, axis_p)]
                    if quad == "structural_breakdown":
                        quad = ("structural_breakdown_hallucination" if h_script == "non_tamil"
                                 else "structural_breakdown_unrelated")

                out_rows.append({**row, "axis_visual": axis_v, "visual_basis": visual_basis,
                                  "axis_plausibility": axis_p, "hyp_script": h_script, "quadrant": quad})

                key_ds = (dataset_name, engine)
                per_dataset_engine.setdefault(key_ds, Counter())[quad] += count
                pooled_engine.setdefault(engine, Counter())[quad] += count

        out_csv = dataset_dir / f"f3_crutch_classified_v6_{dataset_name}.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            writer.writeheader()
            writer.writerows(out_rows)
        print(f"\n{dataset_name}: wrote {len(out_rows)} classified rows to {out_csv}", flush=True)

    summary_rows = []
    MIN_N_FOR_STABLE_RATE = 10

    def make_row(dataset_label, engine, counts):
        reciting = counts.get("reciting", 0)
        misreading = counts.get("misreading", 0)
        ambiguous = counts.get("ambiguous", 0)
        hallucination = counts.get("structural_breakdown_hallucination", 0)
        unrelated = counts.get("structural_breakdown_unrelated", 0)
        structural = hallucination + unrelated
        deletion = counts.get("deletion", 0)
        insertion = counts.get("insertion", 0)
        total_sub = reciting + misreading + ambiguous + structural
        crutch_ratio_thin = 0 < misreading < MIN_N_FOR_STABLE_RATE
        if misreading > 0:
            crutch_ratio = round(reciting / misreading, 4)
            note = f"THIN SAMPLE (misreading n={misreading}) -- do not cite without this caveat" if crutch_ratio_thin else ""
        elif reciting > 0:
            crutch_ratio = ""
            note = "undefined: 0 misreadings, >0 reciting"
        else:
            crutch_ratio = ""
            note = "undefined: 0 misreadings and 0 reciting"
        hallucination_rate_thin = 0 < structural < MIN_N_FOR_STABLE_RATE
        hallucination_rate = round(hallucination / structural, 4) if structural else ""
        return {
            "dataset": dataset_label, "engine": engine,
            "ambiguous_count": ambiguous, "reciting_count": reciting,
            "misreading_count": misreading,
            "structural_breakdown_count": structural,
            "structural_breakdown_hallucination_count": hallucination,
            "structural_breakdown_unrelated_count": unrelated,
            "hallucination_rate_of_breakdown": hallucination_rate,
            "hallucination_rate_thin_sample": hallucination_rate_thin,
            "total_substitutions_classified": total_sub,
            "deletion_count": deletion, "insertion_count": insertion,
            "crutch_ratio": crutch_ratio, "crutch_ratio_thin_sample": crutch_ratio_thin, "note": note,
        }

    for (dataset_name, engine), counts in sorted(per_dataset_engine.items()):
        summary_rows.append(make_row(dataset_name, engine, counts))
    for engine, counts in sorted(pooled_engine.items()):
        summary_rows.append(make_row("ALL_DATASETS", engine, counts))

    if summary_rows:
        out_csv = Path("crutch_ratio_summary_v6.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"\nWrote {len(summary_rows)} summary rows to {out_csv}", flush=True)
        print("\nPer-engine Crutch Ratio v6 (pooled across all four datasets):", flush=True)
        for row in summary_rows:
            if row["dataset"] == "ALL_DATASETS":
                cr = row["crutch_ratio"] if row["crutch_ratio"] != "" else f"n/a ({row['note']})"
                if row["crutch_ratio_thin_sample"]:
                    cr = f"{cr} [THIN: misreading n={row['misreading_count']}, do not cite without caveat]"
                hr = row["hallucination_rate_of_breakdown"]
                hr_str = f"{hr:.0%}" if hr != "" else "n/a"
                if row["hallucination_rate_thin_sample"]:
                    hr_str = f"{hr_str} [THIN: structural_breakdown n={row['structural_breakdown_count']}, do not cite without caveat]"
                print(f"  {row['engine']:14s} crutch_ratio={cr}  hallucination_rate={hr_str}  "
                      f"(reciting={row['reciting_count']}, misreading={row['misreading_count']}, "
                      f"ambiguous={row['ambiguous_count']}, "
                      f"structural_breakdown={row['structural_breakdown_count']} "
                      f"[hallucination={row['structural_breakdown_hallucination_count']}, "
                      f"unrelated={row['structural_breakdown_unrelated_count']}])",
                      flush=True)
    else:
        print("\nNo summary rows produced -- no F3 taxonomy CSVs found.", flush=True)


if __name__ == "__main__":
    main()
