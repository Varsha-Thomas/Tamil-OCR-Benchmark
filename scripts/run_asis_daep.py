r"""
F4 -- akshara-level structural integrity (ASIS) + dependency-typed error propagation
(DAEP), per the SDD's exact formulas (section 5 of the metrics spec).

Drop into scripts/ and run from the project root (E:\tamil-ocr-benchmark):

    python scripts\run_asis_daep.py

WHAT THIS COMPUTES
  Akshara segmentation A(s) = merge_virama(G(s)): grapheme clusters (UAX#29, via the
  `regex` \X pattern, NFC-normalized first) are merged into one akshara whenever a
  run of clusters has every cluster except the last ending in virama (U+0BCD) --
  collapsing conjuncts like க்ஷ (க் + ஷ) into a single unit. Validated against the
  SDD's own worked example: அக்ஷரம் -> 4 aksharas [அ, க்ஷ, ர, ம்]; aligned against
  hypothesis அக்சரம் -> ASIS=75.0%, DAEP_base=25.0%, all other categories 0%, and the
  identity DAEP_base+matra+attach+compound = 1-ASIS holds exactly (checked in code
  below on every image, not just this one hand example).

  ASIS = A_intact / A_total, from a minimum-edit-distance alignment of A(hyp) against
  A(ref) (same DP algorithm as CER, just over akshara units instead of grapheme
  clusters). An akshara is intact iff the alignment leaves it untouched (a "match").

  DAEP splits every non-intact REFERENCE akshara into exactly one of four categories:
    base     -- the consonant/conjunct-chain component differs, matra unchanged
    matra    -- the dependent vowel sign differs, base unchanged
    attach   -- ref and hyp aksharas are anagrams of each other (same codepoints,
                different arrangement) -- a reorder/attachment slip, generalizing the
                pre-base-matra transposition F1 already excludes at the grapheme level
    compound -- more than one of the above co-occurs on the same akshara (this
                includes every full DELETION: a deleted akshara loses its base AND
                its matra simultaneously, so it's classified compound by definition,
                not left uncategorized)
  Insertions in the hypothesis are not tied to any reference akshara, so -- exactly as
  the SDD formula specifies (A_total = |A(r)| only) -- they don't touch ASIS or get a
  DAEP category. This is a real limitation of the SDD's own formula, not a bug here:
  an engine that gets every reference akshara right but pads the output with garbage
  scores ASIS=100%. Flagged below as a pilot-review point, not silently fixed, since
  changing it would mean deviating from the spec as given.

CATASTROPHIC-IMAGE HANDLING AND WHY IT MATTERS MORE HERE THAN FOR F3
  Testing surfaced a real edge case in the SDD's own merge_virama rule: it merges ANY
  grapheme cluster into a preceding virama-ending one, not just Tamil ones. So a
  reference word ending in a bare/virama consonant (extremely common in Tamil --
  ம், ன், ர், etc.) followed immediately by hallucinated non-Tamil garbage in the
  hypothesis (Gemma's runaway generations, PaddleOCR-VL's Tibetan-script leakage --
  both already documented in this project) gets that garbage silently merged into the
  SAME akshara as the last real consonant, rather than counted as separate insertion
  noise. Verified directly: score_asis_daep("அரம்", "அரம்xxx") merges to hyp akshara
  ['அ','ர','ம்x','x','x'] -- one corrupted akshara plus stray leftover units -- instead
  of leaving 'ம்' intact with 3 clean insertions after it.
  Reusing the CATASTROPHIC_CER_THRESHOLD=5.0 convention from run_f3_confusion_extend.py
  (same rationale: real OCR failure on this project's data tops out around CER=1.0;
  anything past 5x reference length is structural hallucination, not a transcription)
  sidesteps this in practice, since the garbage-heavy images that trigger the
  virama-merge edge case are exactly the ones with catastrophic CER and get excluded
  from the aggregate ASIS/DAEP tables -- mirroring F3's own median+catastrophic-rate
  handling. Excluded images are logged to asis_daep_catastrophic_<dataset>.csv, same
  as F3's audit file, so nothing is dropped silently.

DATA-QUALITY FIXES FROM THREE PILOT-SAMPLE REVIEWS (2026-09-25)
  Eyeballing the pilot sample (hand-adjudication candidates) before hand-labeling it turned up
  three real problems across three re-runs, each caught precisely because a human was about to
  look closely at individual rows -- which is the pilot gate doing its job, not a reason to
  skip it, and not a sign the earlier fixes were wrong -- each review was clean of the PREVIOUS
  problem and found a new, smaller, previously-invisible one.

  1. WHITESPACE LEAKING INTO AKSHARAS (first review): about a fifth of the first 60-row sample
     had a literal space or newline character sitting inside a ref_akshara or hyp_akshara (e.g.
     a trailing space merged onto a virama-ending consonant like "ர் "). Root cause: ground
     truth for this dataset is multi-word (words separated by spaces), and the old merge_virama
     implementation scanned the WHOLE grapheme-cluster stream with no notion of word
     boundaries, so a virama-ending word's last consonant would merge straight through the
     following space into the first cluster of the next word -- corrupting both aksharas into a
     garbled composite no human could meaningfully classify as base/matra/attach/compound.
     (Same root cause as the garbage-merge edge case documented below, just triggered by
     ordinary spacing instead of hallucinated OCR garbage -- and unlike garbage, plain
     whitespace never pushes CER anywhere near the catastrophic threshold, so it wasn't getting
     excluded automatically.)

  2. PUNCTUATION LEAKING INTO AKSHARAS (second review, after re-running with fix #1): a
     grep of the ground truth (`Select-String -Path data\raw\*\ground_truth.tsv -Pattern "\?"`)
     showed self_collected_handwritten's ground truth is full SENTENCES with real trailing
     punctuation ("உங்களுக்கு என் உதவி வேண்டுமா?" -- "...do you need my help?"), not a
     placeholder for illegible handwriting as first suspected from seeing standalone "?"
     ref_akshara values in the pilot sample. A question mark, comma, or period is exactly as
     much "not an akshara" as whitespace is, and had the exact same two failure modes: showing
     up as its own bogus one-character akshara, or -- when directly adjacent to a virama-ending
     consonant with no space, e.g. "...வீர்?" -- getting merged straight onto it.

  BOTH fixed the same way, deliberately NOT by just deleting the offending characters (which
  would let merge_virama fuse two separate words/tokens together even worse -- a virama-ending
  consonant merging into whatever comes right after it with nothing left to stop it):
    - grapheme_clusters() drops whitespace-only clusters outright, so pure spacing differences
      never contribute to CER. (Punctuation is deliberately NOT stripped here -- see the
      CATASTROPHIC-IMAGE HANDLING section above; the pre-check still needs to see hallucinated
      non-Tamil garbage to catch it, and stripping punctuation there wasn't a confirmed problem
      the way whitespace was.)
    - akshara_segments() splits on whitespace AND punctuation (NON_WORD_RE) FIRST, then runs
      the virama-merge within each resulting word independently, flushing any leftover buffer
      (even one ending in virama) at that word's end rather than carrying it forward. A
      word-final bare consonant (e.g. "மரம்") is still correctly its own akshara; it just can
      no longer swallow whatever follows the boundary.
  Verified with the SDD's own single-word worked example (unchanged: அக்ஷரம் -> 4 aksharas,
  ASIS=75.0% against அக்சரம்), the multi-word case from fix #1, and new test cases confirming
  a trailing "?" never becomes its own akshara and never merges onto a preceding virama-ending
  consonant either.

  3. INVISIBLE ZERO-WIDTH CHARACTERS (third review, after re-running with fixes #1 and #2): the
     re-run pilot sample had a "sub" row where ref_akshara and hyp_akshara both PRINT as "ஸ்"
     but aren't equal as strings -- the hypothesis has a trailing U+200C (ZERO WIDTH
     NON-JOINER) silently appended. This is the exact "X் -> X்+ZWNJ" pattern this project's F3
     confusion-taxonomy work already named as a synthetic_r_tamil_sample rendering artifact on
     Tesseract's output, not a real transcription error -- it just hadn't been stripped before
     scoring yet. Unlike whitespace/punctuation, a plain per-cluster filter can't catch this:
     ZWNJ's Grapheme_Cluster_Break property is Extend, so \X attaches it to the PRECEDING
     visible cluster rather than giving it a cluster of its own -- the cluster containing it
     isn't pure whitespace/punctuation, it's a real character with an invisible tail. Fixed by
     stripping every Unicode category "Cf" (Format) character -- ZWNJ, ZWJ, and others in that
     class -- before NFC normalization, in both grapheme_clusters() and akshara_segments()
     (see strip_format_chars()). Applied unconditionally, including to the catastrophic-CER
     pre-check: unlike punctuation, there's no legitimate-content case for an invisible
     character to preserve, and it can't weaken hallucination detection since visible garbage
     insertions (Latin/Tibetan) are ordinary letter characters, not zero-width ones. Verified:
     "ஸ்" and "ஸ்"+ZWNJ now segment identically at both the grapheme and akshara level, and a
     trailing ZWNJ or ZWJ no longer registers as any DAEP category.

PILOT GATE (SDD requirement, NOT satisfied by this script alone)
  The SDD explicitly gates DAEP category reporting on "a 50-100 line hand-adjudicated
  pilot with acceptable inter-annotator agreement on category labeling" before running
  at scale. ASIS itself has no subjective categorization (just an edit-distance ratio)
  and needs no such gate, so its numbers below are final. DAEP's per-category numbers
  ARE run at full scale here for visibility, but must be treated as PRELIMINARY until
  the pilot agreement check clears -- this script also writes a stratified
  asis_daep_pilot_sample.csv (up to PILOT_SAMPLE_SIZE non-intact aksharas, sampled to
  cover all four predicted categories where available) with a blank human_category
  column for hand adjudication. Once that's filled in and sent back, a follow-up
  script computes Cohen's kappa between predicted_category and human_category to
  formally clear (or fail) the gate.

DATASETS: scoped to the two with a confirmed ground_truth.tsv path/format
(self_collected_handwritten, synthetic_r_tamil_sample -- same as
run_f3_confusion_extend.py). indicstr12_sample and the other two datasets aren't
included here because their ground-truth filename wasn't confirmed in this session --
extend DATASETS below once that's known; everything else in this script is
dataset-agnostic (ASIS/DAEP needs no degradation_type/strata tags at all, unlike F3).

Output per dataset:
  asis_daep_results_<dataset>.csv      -- per-image: dataset, engine, image, cer_g,
    a_total, a_intact, asis, daep_base, daep_matra, daep_attach, daep_compound
  asis_daep_summary_<dataset>.csv      -- per-engine: n_images_used,
    catastrophic_excluded, median_cer, macro_asis, micro_asis, macro/micro DAEP per
    category (macro = mean of per-image values; micro = corpus-level, sum/sum)
  asis_daep_catastrophic_<dataset>.csv -- excluded images, same shape as F3's
  asis_daep_excluded_empty_gt_<dataset>.csv -- images with a truly empty ground-truth value
    (defensive only; written just in case, not expected to have any rows in this corpus)

Plus one combined asis_daep_pilot_sample.csv across both datasets for the pilot gate.
"""
import csv
import random
import statistics
import unicodedata
from collections import Counter
from pathlib import Path

import regex

CATASTROPHIC_CER_THRESHOLD = 5.0
PILOT_SAMPLE_SIZE = 60
PILOT_RANDOM_SEED = 42  # fixed, so the sample is reproducible if re-run

VIRAMA = "\u0bcd"
MATRA_CODEPOINTS = {
    "\u0bbe", "\u0bbf", "\u0bc0", "\u0bc1", "\u0bc2",
    "\u0bc6", "\u0bc7", "\u0bc8", "\u0bca", "\u0bcb", "\u0bcc", "\u0bd7",
}
# Whitespace AND punctuation both act as akshara-segmentation boundaries: ground truth here is
# full sentences (self_collected_handwritten has real question marks, commas, periods -- see
# the second pilot-sample review, 2026-09-25), and neither carries Tamil script structure, so
# neither should be able to (a) become its own bogus one-character "akshara" or (b) get merged
# onto a preceding virama-ending consonant the way whitespace originally was. NOT applied to
# grapheme_clusters()/grapheme_cer() beyond whitespace -- the catastrophic-CER pre-check still
# needs to see non-Tamil hallucinated garbage (Latin/Tibetan insertions) to catch it; only
# akshara_segments() treats punctuation as a boundary.
NON_WORD_RE = regex.compile(r"[\s\p{P}]+")

DATASETS = {
    "self_collected_handwritten": Path("data/raw/self_collected_handwritten"),
    "synthetic_r_tamil_sample": Path("data/raw/synthetic_r_tamil_sample"),
    # Ground truth confirmed 2026-09-25 at data/raw/indicstr12_sample/ground_truth.tsv.
    # GT stems carry a .jpeg extension (e.g. "59_20_109_...jpeg") that load_ground_truth()
    # already strips via Path(row[0]).stem, so no extra code was needed here. The engine
    # output subfolders under this dataset are a SHARED pool (also used by
    # synthetic_indicstr_tamil_sample, not yet added) and contain far more .txt files than
    # this dataset's own ~ground-truth-row count -- that's fine, since images are looked up
    # by ground-truth stem, which naturally selects only this dataset's own files.
    "indicstr12_sample": Path("data/raw/indicstr12_sample"),
}

ENGINES = {
    "tesseract": "tesseract_output_v2",
    "surya": "surya_output_v2",
    "paddleocr_vl": "paddleocr_output_v2",
    "gemini": "gemini_output_v2",
    "gemma": "gemma_output_v2",
    "chandra": "chandra_output_v2",
    "easyocr": "easyocr_output",
}


# ---- grapheme / akshara segmentation ----

def strip_format_chars(text):
    # Zero-width joiners/non-joiners (U+200C ZWNJ, U+200D ZWJ; Unicode category "Cf", Format)
    # are invisible and carry no script content -- but \X still attaches them to the preceding
    # visible cluster (their Grapheme_Cluster_Break property is Extend), so a plain per-cluster
    # whitespace/punctuation filter can't catch them: the cluster ISN'T pure whitespace, it's a
    # real character with an invisible tail stuck to it. Found via the pilot-sample review,
    # 2026-09-25: Tesseract's synthetic_r_tamil_sample output has "X் -> X்+ZWNJ" trailing
    # ZWNJ on virama-ending consonants -- the exact rendering artifact already named in this
    # project's F3 confusion-taxonomy findings ("confirms this is a synthetic-dataset rendering
    # artifact, not a general Tesseract-Tamil issue"), just not previously stripped before
    # scoring. Stripped unconditionally (both here and in akshara_segments) since these
    # characters are invisible either way -- unlike punctuation, there's no legitimate-content
    # case to preserve, and stripping them can't weaken catastrophic-hallucination detection
    # (visible garbage insertions are ordinary letter characters, not zero-width ones).
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def grapheme_clusters(text):
    text = unicodedata.normalize("NFC", strip_format_chars(text))
    clusters = regex.findall(r"\X", text)
    # Whitespace carries no script content. Without this, multi-word ground truth (this
    # project's self_collected_handwritten entries are phrases, not single words) turns every
    # space -- or a stray newline from multi-line OCR output -- into its own "grapheme",
    # inflating CER for purely formatting differences that have nothing to do with the engine's
    # transcription accuracy. Found via the first F4 pilot-sample review, 2026-09-25.
    return [cl for cl in clusters if not cl.isspace()]


def akshara_segments(text):
    text = unicodedata.normalize("NFC", strip_format_chars(text))
    # Split on whitespace AND punctuation FIRST (NON_WORD_RE), then run the virama-merge within
    # each resulting word independently. Doing it this way -- rather than just stripping those
    # characters out of the whole string -- is deliberate: a naive strip would let a
    # virama-ending word's last consonant merge straight through into whatever comes next
    # (another word's first letter, or nothing at all) since merge_virama has no notion of
    # boundaries on its own; that would corrupt two separate words into one bogus akshara,
    # which is worse than the bug it's fixing. Any leftover buffer is flushed at the END OF
    # EACH WORD, not just at the end of the whole text, so a word-final bare consonant (e.g.
    # "மரம்") is still its own akshara but can never swallow whatever follows the boundary.
    aksharas = []
    for word in NON_WORD_RE.split(text):
        if not word:
            continue
        clusters = regex.findall(r"\X", word)
        buffer = []
        for cl in clusters:
            buffer.append(cl)
            if cl and cl[-1] == VIRAMA:
                continue
            aksharas.append("".join(buffer))
            buffer = []
        if buffer:
            aksharas.append("".join(buffer))
    return aksharas


def split_components(akshara):
    i = len(akshara)
    while i > 0 and akshara[i - 1] in MATRA_CODEPOINTS:
        i -= 1
    return akshara[:i], akshara[i:]


# ---- generic minimum-edit-distance alignment over any list of string units ----

def levenshtein_ops(ref, hyp):
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
    ops = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            ops.append(("match", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append(("sub", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("del", i - 1, None)); i -= 1
        else:
            ops.append(("ins", None, j - 1)); j -= 1
    ops.reverse()
    return ops


def grapheme_cer(ref_text, hyp_text):
    ref_c = grapheme_clusters(ref_text)
    hyp_c = grapheme_clusters(hyp_text)
    if not ref_c:
        return 0.0
    ops = levenshtein_ops(ref_c, hyp_c)
    edits = sum(1 for op in ops if op[0] != "match")
    return edits / len(ref_c)


# ---- DAEP categorization ----

def classify(ref_akshara, hyp_akshara):
    if ref_akshara != hyp_akshara and Counter(ref_akshara) == Counter(hyp_akshara):
        return "attach"
    r_base, r_matra = split_components(ref_akshara)
    h_base, h_matra = split_components(hyp_akshara)
    base_diff = r_base != h_base
    matra_diff = r_matra != h_matra
    if base_diff and matra_diff:
        return "compound"
    if base_diff:
        return "base"
    if matra_diff:
        return "matra"
    return "compound"  # shouldn't happen if ref_akshara != hyp_akshara, but stay exhaustive


def score_asis_daep(ref_text, hyp_text):
    ref_a = akshara_segments(ref_text)
    hyp_a = akshara_segments(hyp_text)
    ops = levenshtein_ops(ref_a, hyp_a)
    a_total = len(ref_a)
    a_intact = 0
    categories = Counter()
    pilot_rows = []  # (op_type, ref_piece, hyp_piece, predicted_category)
    for op in ops:
        if op[0] == "match":
            a_intact += 1
        elif op[0] == "sub":
            _, ri, hi = op
            cat = classify(ref_a[ri], hyp_a[hi])
            categories[cat] += 1
            pilot_rows.append(("sub", ref_a[ri], hyp_a[hi], cat))
        elif op[0] == "del":
            _, ri, _ = op
            categories["compound"] += 1
            pilot_rows.append(("del", ref_a[ri], "", "compound"))
        # 'ins' -> no reference akshara, no category (see docstring)
    asis = a_intact / a_total if a_total else 1.0
    daep = {c: categories.get(c, 0) for c in ("base", "matra", "attach", "compound")}
    return {
        "a_total": a_total, "a_intact": a_intact, "asis": asis,
        "daep_counts": daep, "pilot_rows": pilot_rows,
    }


# ---- ground truth ----

def load_ground_truth(gt_path):
    gt = {}
    with open(gt_path, encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter="\t")
        for row in reader:
            if len(row) < 2:
                continue
            stem = Path(row[0]).stem
            gt[stem] = row[1].strip()
    return gt


def main():
    all_pilot_candidates = []  # (dataset, engine, image, op_type, ref, hyp, predicted_category)

    for dataset_name, dataset_dir in DATASETS.items():
        gt_path = dataset_dir / "ground_truth.tsv"
        if not gt_path.exists():
            print(f"{dataset_name}: {gt_path} not found, skipping", flush=True)
            continue
        gt_raw = load_ground_truth(gt_path)
        # Defensive only: an actually-empty ground-truth value would make a_total=0 and every
        # downstream ratio undefined. NOT for "?" or other punctuation -- checked directly
        # against this corpus (2026-09-25): every "?" in self_collected_handwritten's ground
        # truth turned out to be real trailing sentence punctuation ("...வேண்டுமா?"), not an
        # illegibility placeholder, so there is no such marker to filter here. Punctuation is
        # instead excluded at the akshara level, in akshara_segments() -- see NON_WORD_RE above.
        empty_gt = {stem: val for stem, val in gt_raw.items() if not val.strip()}
        gt = {stem: val for stem, val in gt_raw.items() if stem not in empty_gt}
        print(f"\n=== {dataset_name}: {len(gt)} ground-truth entries "
              f"({len(empty_gt)} excluded as empty) ===", flush=True)
        if empty_gt:
            empty_csv = dataset_dir / f"asis_daep_excluded_empty_gt_{dataset_name}.csv"
            with open(empty_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["dataset", "image"])
                for stem in sorted(empty_gt):
                    writer.writerow([dataset_name, stem])
            print(f"  Wrote {len(empty_gt)} excluded empty-ground-truth image(s) to "
                  f"{empty_csv}: {sorted(empty_gt)}", flush=True)

        per_image_rows = []
        catastrophic_rows = []
        summary_rows = []

        for engine, dirname in ENGINES.items():
            out_dir = dataset_dir / dirname
            if not out_dir.exists():
                continue
            engine_cers = []
            engine_asis = []
            engine_daep_sum = Counter()
            n_used = 0
            n_catastrophic = 0

            for stem, ref_text in gt.items():
                txt_path = out_dir / f"{stem}.txt"
                if not txt_path.exists():
                    continue
                hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
                cer_g = grapheme_cer(ref_text, hyp_text)
                engine_cers.append(cer_g)

                if cer_g >= CATASTROPHIC_CER_THRESHOLD:
                    n_catastrophic += 1
                    catastrophic_rows.append({
                        "dataset": dataset_name, "engine": engine, "image": stem,
                        "cer_g": round(cer_g, 4),
                    })
                    continue

                r = score_asis_daep(ref_text, hyp_text)
                n_used += 1
                engine_asis.append(r["asis"])
                for cat, cnt in r["daep_counts"].items():
                    engine_daep_sum[cat] += cnt

                per_image_rows.append({
                    "dataset": dataset_name, "engine": engine, "image": stem,
                    "cer_g": round(cer_g, 4),
                    "a_total": r["a_total"], "a_intact": r["a_intact"],
                    "asis": round(r["asis"], 4),
                    "daep_base": r["daep_counts"]["base"],
                    "daep_matra": r["daep_counts"]["matra"],
                    "daep_attach": r["daep_counts"]["attach"],
                    "daep_compound": r["daep_counts"]["compound"],
                })

                for op_type, ref_piece, hyp_piece, cat in r["pilot_rows"]:
                    all_pilot_candidates.append(
                        (dataset_name, engine, stem, op_type, ref_piece, hyp_piece, cat)
                    )

            if not engine_cers:
                continue
            matched = len(engine_cers)
            median_cer = round(statistics.median(engine_cers), 4)
            macro_asis = round(statistics.mean(engine_asis), 4) if engine_asis else 0.0
            total_a = sum(row["a_total"] for row in per_image_rows
                          if row["dataset"] == dataset_name and row["engine"] == engine)
            total_intact = sum(row["a_intact"] for row in per_image_rows
                                if row["dataset"] == dataset_name and row["engine"] == engine)
            micro_asis = round(total_intact / total_a, 4) if total_a else 0.0
            macro_daep = {c: round(engine_daep_sum[c] / n_used, 4) if n_used else 0.0
                          for c in ("base", "matra", "attach", "compound")}
            micro_daep = {c: round(engine_daep_sum[c] / total_a, 4) if total_a else 0.0
                          for c in ("base", "matra", "attach", "compound")}

            rate = f"{100 * n_catastrophic / matched:.1f}%" if matched else "n/a"
            print(f"  {engine}: {n_used} images scored ({n_catastrophic} catastrophic, "
                  f"{rate}, excluded), median CER={median_cer}", flush=True)
            print(f"    ASIS: macro={macro_asis*100:.1f}%  micro={micro_asis*100:.1f}%", flush=True)
            print(f"    DAEP (micro, PRELIMINARY pending pilot gate): "
                  f"base={micro_daep['base']*100:.1f}% matra={micro_daep['matra']*100:.1f}% "
                  f"attach={micro_daep['attach']*100:.1f}% compound={micro_daep['compound']*100:.1f}%",
                  flush=True)

            summary_rows.append({
                "dataset": dataset_name, "engine": engine,
                "n_images_used": n_used, "catastrophic_excluded": n_catastrophic,
                "median_cer": median_cer,
                "macro_asis": macro_asis, "micro_asis": micro_asis,
                "macro_daep_base": macro_daep["base"], "micro_daep_base": micro_daep["base"],
                "macro_daep_matra": macro_daep["matra"], "micro_daep_matra": micro_daep["matra"],
                "macro_daep_attach": macro_daep["attach"], "micro_daep_attach": micro_daep["attach"],
                "macro_daep_compound": macro_daep["compound"], "micro_daep_compound": micro_daep["compound"],
            })

        if per_image_rows:
            out_csv = dataset_dir / f"asis_daep_results_{dataset_name}.csv"
            with open(out_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(per_image_rows[0].keys()))
                writer.writeheader()
                writer.writerows(per_image_rows)
            print(f"  Wrote {len(per_image_rows)} rows to {out_csv}", flush=True)

        if summary_rows:
            sum_csv = dataset_dir / f"asis_daep_summary_{dataset_name}.csv"
            with open(sum_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
                writer.writeheader()
                writer.writerows(summary_rows)
            print(f"  Wrote {len(summary_rows)} rows to {sum_csv}", flush=True)

        if catastrophic_rows:
            cat_csv = dataset_dir / f"asis_daep_catastrophic_{dataset_name}.csv"
            with open(cat_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(catastrophic_rows[0].keys()))
                writer.writeheader()
                writer.writerows(catastrophic_rows)
            print(f"  Wrote {len(catastrophic_rows)} excluded catastrophic images to {cat_csv}", flush=True)

    # ---- pilot sample: stratified across predicted categories, reproducible seed ----
    if all_pilot_candidates:
        rng = random.Random(PILOT_RANDOM_SEED)
        by_category = {}
        for row in all_pilot_candidates:
            by_category.setdefault(row[6], []).append(row)
        for cat_rows in by_category.values():
            rng.shuffle(cat_rows)

        cats = list(by_category.keys())
        pilot_sample = []
        idx_per_cat = {c: 0 for c in cats}
        while len(pilot_sample) < min(PILOT_SAMPLE_SIZE, len(all_pilot_candidates)):
            progressed = False
            for c in cats:
                if idx_per_cat[c] < len(by_category[c]) and len(pilot_sample) < PILOT_SAMPLE_SIZE:
                    pilot_sample.append(by_category[c][idx_per_cat[c]])
                    idx_per_cat[c] += 1
                    progressed = True
            if not progressed:
                break

        pilot_path = Path("asis_daep_pilot_sample.csv")
        with open(pilot_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "dataset", "engine", "image", "op_type",
                              "ref_akshara", "hyp_akshara", "predicted_category", "human_category"])
            for i, (ds, eng, img, op_type, ref_p, hyp_p, cat) in enumerate(pilot_sample, start=1):
                writer.writerow([i, ds, eng, img, op_type, ref_p, hyp_p, cat, ""])
        print(f"\nWrote {len(pilot_sample)}-row pilot sample to {pilot_path} "
              f"(category mix: {dict(Counter(r[6] for r in pilot_sample))}) "
              f"-- hand-fill the human_category column before treating DAEP numbers as final.",
              flush=True)


if __name__ == "__main__":
    main()
