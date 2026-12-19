"""
Crutch Ratio: a second, independent signal on top of the F3 confusion-pair taxonomy,
crossing every confusion pair on two axes instead of reading raw counts alone.

Rationale (ties to the SDD's own Risk Register, C4 -- data-scarcity vs. structural-
complexity confound): a raw F3 top-N confusion list can't tell you WHY an engine
produced a given wrong akshara. Two very different failure modes look identical in a
plain count table:
  (a) the engine genuinely misread the shape on the page (a vision-side error), or
  (b) the engine substituted something that "sounds right" / is common in Tamil
      generally, regardless of what was actually on the page (a language-model prior
      overriding the visual evidence -- "reciting" instead of "reading").
This script disentangles them by crossing every F3 substitution pair on two
deterministic, already-available axes:

  1. VISUAL SIMILARITY axis -- reuses split_components()/classify() VERBATIM from
     run_asis_daep.py (the same base/matra decomposition that powers the project's
     ASIS/DAEP categories). A pair classified "matra" or "attach" keeps the same base
     consonant/character set -- visually close -> HIGH. NOTE: this reuses the DAEP
     machinery only as a visual-similarity PROXY; it is a different axis from DAEP
     itself and is not reported as a DAEP category here.

     v2 ADDITION (2026-09-25, after the v1 run showed 0 "misreading" pairs for 4 of 7
     engines): the v1 same-base-only test couldn't tell a genuinely visually-confusable
     DIFFERENT base consonant (e.g. ள்/ன், ற/ர) from pure garbage -- both fell into
     "base"/"compound" -> LOW, which silently starved "misreading" and inflated
     "structural_breakdown". v2 adds CONFUSABLE_BASE_GROUPS, a short, commonly-cited
     list of Tamil consonant pairs that look alike but are structurally different
     letters. If classify() says "base"/"compound" but the two (virama-stripped) base
     letters fall in the same confusable group, visual similarity is now HIGH instead
     of LOW. This is a heuristic list, not a formal shape-similarity model -- treat it
     as a reasonable first pass, not a definitive one, and extend CONFUSABLE_BASE_GROUPS
     if closer inspection of real confusion pairs surfaces others. A new
     `visual_basis` column records WHICH rule produced the "high" verdict (matra /
     attach / confusable_base_pair) so this is auditable, not a black box.

  2. LINGUISTIC PLAUSIBILITY axis -- an akshara-frequency table built by pooling
     ground_truth.tsv across all four F3 datasets (self_collected_handwritten,
     synthetic_r_tamil_sample, hw_words_tamil_sample, synthetic_indicstr_tamil_sample),
     segmented with grapheme_clusters() copied VERBATIM from
     run_f3_confusion_extend.py so frequency lookups are at the exact same unit
     granularity as the F3 pairs being scored. A hypothesis piece at or above the
     MEDIAN frequency across all distinct grapheme types seen in the pooled ground
     truth -> HIGH plausibility ("common enough that a language model could favor it
     regardless of the image"); below median (including true zero -- never seen in
     any ground truth at all, e.g. a stray digit or Latin letter) -> LOW.
     FREQ_SPLIT below controls this threshold; median-of-distinct-types was chosen
     over a raw occurrence-weighted median so the cut isn't dragged up by a handful
     of hyper-common function-level aksharas dominating raw occurrence counts.

Quadrant (visual x plausibility), substitutions only:
  HIGH visual + HIGH plausibility -> "ambiguous"           (looks alike AND common --
                                                              can't tell vision error
                                                              from language bias)
  HIGH visual + LOW  plausibility -> "misreading"          (looks alike, produced an
                                                              uncommon unit -- a
                                                              straightforward vision
                                                              slip)
  LOW  visual + HIGH plausibility -> "reciting"            (doesn't look alike at all,
                                                              but IS a common Tamil
                                                              unit -- the model is
                                                              leaning on a learned
                                                              prior instead of the
                                                              pixels)
  LOW  visual + LOW  plausibility -> structural_breakdown, SPLIT in v3 (see below)

v3 ADDITION (2026-09-25, after v2's real-corpus re-run showed the confusable-base fix
moved only 5 of hundreds of pairs, and NEVER for easyocr/surya/tesseract/paddleocr_vl
-- i.e. the "narrow visual axis" hypothesis for why those four show 0 misreading was
wrong): the actual problem is that "structural_breakdown" -- LOW visual + LOW
plausibility, the single biggest bucket for those four engines -- silently conflates
two very different failure modes that this project has already separately documented
elsewhere (paddleocr_vl's Tibetan-hallucination bug, surya's Latin-garbage-insertion
failures): (a) the engine hallucinated OUTSIDE the Tamil script entirely (a digit, a
Latin letter, another script), which is not a "misread akshara" at all, it's a
different kind of failure; vs. (b) the engine produced a real, valid Tamil grapheme,
just one with no visual or linguistic connection to the reference. Splitting these
apart is cheap and deterministic (a Unicode-block check, \\u0b80-\\u0bff, on the
hypothesis piece) and turns the least-informative bucket into the most diagnostic
one:
  "structural_breakdown_hallucination" -- hyp is not pure Tamil script (script-level
                                            failure, not an akshara-level error at all)
  "structural_breakdown_unrelated"     -- hyp IS pure Tamil script, just an unrelated
                                            letter (a genuine but inexplicable
                                            within-script wrong guess)
A `hyp_script` column ("tamil"/"non_tamil") is recorded for every substitution row
(not just structural_breakdown ones) for full auditability, even though the other
three quadrants are expected to always be "tamil" by construction (matra/attach/
confusable-base comparisons and the plausibility-frequency lookup both only match
real Tamil graphemes already seen in the pooled ground truth).

Deletions (hyp == ".") and insertions (ref == ".") have no meaningful visual-
similarity comparison (one side doesn't exist), so they are NOT quadrant-classified;
they are carried through with axis_visual/axis_plausibility = "n/a" and
quadrant = "deletion"/"insertion" respectively, so nothing is silently dropped from
the enriched output (same "audit everything" convention as the catastrophic-image
handling elsewhere in this project).

Crutch Ratio, per engine = (sum of "count" over "reciting" pairs) / (sum of "count"
over "misreading" pairs). Ratio > 1 means the engine substitutes plausible-sounding-
but-visually-unrelated content MORE often than it makes genuine visually-grounded
misreadings -- i.e. it is leaning on its language-model "crutch" more than it is
actually reading. Reported per (dataset, engine) AND pooled per engine across all
four F3 datasets (dataset == "ALL_DATASETS").

Run from the project root (E:\\tamil-ocr-benchmark) after run_f3_confusion_extend.py
has produced f3_confusion_taxonomy_<dataset>.csv for all four datasets:

    python scripts\\compute_crutch_ratio_v3.py

v3 writes to DIFFERENT filenames than v1/v2 so both earlier runs' output CSVs stay on
disk unchanged for comparison/audit -- nothing is overwritten.

Output per dataset:
  f3_crutch_classified_v3_<dataset>.csv  -- the F3 taxonomy rows, unchanged, plus five
    new columns: axis_visual, visual_basis, axis_plausibility, hyp_script, quadrant.
Output once, combined:
  crutch_ratio_summary_v3.csv  -- one row per (dataset, engine) plus one row per engine
    pooled across all four datasets (dataset = "ALL_DATASETS"): count sums per
    quadrant (structural_breakdown reported both split AND combined, for direct
    comparison with v1/v2), total substitutions scored, crutch_ratio (blank + note if
    the misreading denominator is zero, never a crash; also flagged crutch_ratio_thin_sample
    when 0 < misreading < 10 -- a nonzero but too-small denominator where one pair
    flipping category can move the ratio by >=10%, per the chandra case that prompted
    this guard), and hallucination_rate (share
    of structural_breakdown that is non-Tamil-script, not just an unrelated letter;
    same hallucination_rate_thin_sample flag when 0 < structural_breakdown_count < 10).
"""
import csv
import statistics
import unicodedata
from collections import Counter
from pathlib import Path

import regex

FREQ_SPLIT = "median"  # median-of-distinct-types threshold; see module docstring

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


# v2: a short, commonly-cited list of Tamil letters that are visually confusable with
# each other despite being structurally different consonants/vowels -- NOT exhaustive,
# not derived from a formal shape model, just the pairs most often flagged in Tamil
# OCR error analysis. Compared on the BARE letter (virama stripped), so it matches
# both plain and virama-marked forms of a consonant (e.g. covers both "ள"/"ன" and
# "ள்"/"ன்").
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
    # cat in ("base", "compound")
    r_base, _ = split_components(ref_piece)
    h_base, _ = split_components(hyp_piece)
    if confusable_base_pair(r_base, h_base):
        return "high", "confusable_base_pair"
    return "low", cat


# v3: pure-Tamil-script check, used to split structural_breakdown into a script-level
# hallucination (not even an attempt at a Tamil letter) vs. a real-but-unrelated Tamil
# grapheme. Tamil Unicode block is U+0B80-U+0BFF.
def hyp_script(hyp_piece):
    if not hyp_piece:
        return "non_tamil"
    return "tamil" if all(0x0B80 <= ord(ch) <= 0x0BFF for ch in hyp_piece) else "non_tamil"


# ---- pooled akshara-frequency table (linguistic-plausibility axis) ----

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
    # Median over the DISTINCT-TYPE frequency distribution (one value per unique
    # grapheme seen), not occurrence-weighted -- see module docstring.
    if not freq:
        return 0
    return statistics.median(freq.values())


def plausibility(hyp_piece, freq, threshold):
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
          f"median type frequency (plausibility threshold) = {threshold}", flush=True)

    # engine -> quadrant -> summed count, both per-dataset and pooled across datasets
    per_dataset_engine = {}   # (dataset, engine) -> Counter(quadrant -> count)
    pooled_engine = {}        # engine -> Counter(quadrant -> count)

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
                    axis_p = plausibility(hyp_piece, freq, threshold)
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

        out_csv = dataset_dir / f"f3_crutch_classified_v3_{dataset_name}.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            writer.writeheader()
            writer.writerows(out_rows)
        print(f"\n{dataset_name}: wrote {len(out_rows)} classified rows to {out_csv}", flush=True)

    # ---- summary: per (dataset, engine) + per engine pooled across all datasets ----
    summary_rows = []

    # THIN-SAMPLE GUARD (added 2026-09-25, after the ground-truth fix re-run exposed it):
    # chandra's pooled hallucination_rate moved from ~0% to 75% purely because 1-2 pairs
    # shifted category on a structural_breakdown denominator of just 4 -- a swing that
    # size-of-sample explains completely and has nothing to do with a real behavior
    # change. Both crutch_ratio (denominator = misreading_count) and hallucination_rate
    # (denominator = structural_breakdown_count) are proportions of a SMALL COUNT, not a
    # rate estimated from a large corpus, so with n<10 a single pair flipping category
    # can move the reported number by >=10 percentage points -- too volatile to cite
    # without a caveat attached (same spirit as the existing "THIN, do not cite" flag on
    # a 1-image degradation stratum elsewhere in this project). n=0 was already handled
    # separately (crutch_ratio prints "n/a", hallucination_rate prints "n/a"); this adds
    # the same treatment for the in-between case: a real, non-zero, but too-small n.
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
        out_csv = Path("crutch_ratio_summary_v3.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"\nWrote {len(summary_rows)} summary rows to {out_csv}", flush=True)
        print("\nPer-engine Crutch Ratio (pooled across all four datasets):", flush=True)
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
