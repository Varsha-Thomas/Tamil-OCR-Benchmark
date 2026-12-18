"""
Reusable OCR output classifier for the Tamil OCR benchmark project.

Consolidates logic that was rewritten ad hoc (and buggy, twice) during the
Surya/gemma investigation into one place: script classification (which
writing system an engine's output is actually in) plus known engine-specific
failure-marker artifacts (literal strings an engine emits instead of a real
transcription or an empty file, which a naive script classifier would
otherwise miscount as a script hallucination).

Usage as a library:
    from ocr_output_classifier import classify_output

    label = classify_output(hyp_text)
    # -> one of: "empty", "tamil_only", "malayalam", "latin_english",
    #            "mixed", or "artifact:<name>"

Usage as a CLI:
    python ocr_output_classifier.py                     # all known datasets, all engines
    python ocr_output_classifier.py --dataset synthetic_indicstr_tamil_sample
    python ocr_output_classifier.py --dataset indicstr12_sample --engine surya
"""

import argparse
import csv
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Known failure-marker artifacts.
#
# Lesson learned the hard way during the Surya/gemma investigation: an exact
# string match is fragile. Gemma's "empty response" marker appeared as
# "empty response", "Empty response", and "Empty response." (trailing
# period) across different runs -- an exact match missed two of the three
# variants in a row before landing on the regex below. Every entry here
# should tolerate case and minor punctuation drift, not assume one exact
# spelling.
#
# Add new engine-specific failure markers here as they're discovered, rather
# than special-casing them inline elsewhere. Each pattern is checked with
# .search() against the full (stripped) text -- match anywhere, not just
# fullmatch -- except where noted.
# ---------------------------------------------------------------------------
KNOWN_ARTIFACTS = {
    # gemma: literal failure-marker string instead of an empty file.
    # Confirmed variants: "empty response", "Empty response", "Empty response."
    "gemma_empty_response": re.compile(r"^\s*empty\s+response\.?\s*$", re.IGNORECASE),

    # gemma / chandra (and potentially other VLM-based engines): falls back
    # to captioning the *image* ("![A blurry photo of...]") instead of
    # transcribing text it can't read. This is markdown image-alt syntax,
    # not a real Tamil/English/Malayalam transcription -- confirmed as a
    # distinct failure mode from plain "empty", corroborating the same
    # captioning-fallback behavior we found when force-testing Surya's
    # recognizer on scene-text crops.
    "vlm_image_caption_fallback": re.compile(r"!\["),
}


def classify_output(text: str) -> str:
    """Classify a single OCR hypothesis string.

    Returns one of:
      "artifact:<name>"  -- matched a known engine failure-marker (see
                             KNOWN_ARTIFACTS above); NOT a real transcription
                             and should be treated as a failure, not scored
                             as script hallucination.
      "empty"            -- blank/whitespace-only text.
      "tamil_only"        -- contains Tamil script, no Malayalam/Latin letters.
      "malayalam"         -- contains Malayalam script, no Tamil.
      "latin_english"     -- contains Latin letters, no Tamil/Malayalam.
      "mixed"             -- some other combination (e.g. Tamil + Latin,
                              or a third script entirely).
    """
    stripped = text.strip()

    for name, pattern in KNOWN_ARTIFACTS.items():
        if pattern.search(stripped):
            return f"artifact:{name}"

    if not stripped:
        return "empty"

    has_tamil = any("\u0b80" <= ch <= "\u0bff" for ch in text)
    has_malayalam = any("\u0d00" <= ch <= "\u0d7f" for ch in text)
    has_latin = any(ch.isascii() and ch.isalpha() for ch in text)

    if has_tamil and not has_malayalam and not has_latin:
        return "tamil_only"
    if has_malayalam and not has_tamil:
        return "malayalam"
    if has_latin and not has_tamil and not has_malayalam:
        return "latin_english"
    return "mixed"


# ---------------------------------------------------------------------------
# Dataset registry -- add new datasets/scoring-CSV pairs here as the project
# grows, rather than hardcoding paths in one-off scripts.
# ---------------------------------------------------------------------------
ENGINE_DIRS = {
    "tesseract": "tesseract_output_v2",
    "surya": "surya_output_v2",
    "paddleocr_vl": "paddleocr_output_v2",
    "gemini": "gemini_output_v2",
    "gemma": "gemma_output_v2",
    "chandra": "chandra_output_v2",
    "easyocr": "easyocr_output",
}

DATASETS = {
    "indicstr12_sample": {
        "sample_dir": Path("data/raw/indicstr12_sample"),
        "csv": Path("data/raw/indicstr12_sample/grapheme_cer_wer_f1_results_final.csv"),
    },
    "synthetic_indicstr_tamil_sample": {
        "sample_dir": Path("data/raw/indicstr12_sample"),  # shared OCR-output pool
        "csv": Path("data/raw/synthetic_indicstr_tamil_sample/grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv"),
    },
    "hw_words_tamil_sample": {
        "sample_dir": Path("data/raw/hw_words_tamil_sample"),
        "csv": Path("data/raw/hw_words_tamil_sample/grapheme_cer_wer_f1_results_hw_words_tamil.csv"),
    },
    "self_collected_handwritten": {
        "sample_dir": Path("data/raw/self_collected_handwritten"),
        "csv": Path("data/raw/self_collected_handwritten/grapheme_cer_wer_f1_results_self_collected.csv"),
    },
    "synthetic_r_tamil_sample": {
        "sample_dir": Path("data/raw/synthetic_r_tamil_sample"),
        "csv": Path("data/raw/synthetic_r_tamil_sample/grapheme_cer_wer_f1_results_synthetic_r_tamil.csv"),
    },
}


def classify_dataset(dataset_name: str, engine_filter: str = None):
    """Run classify_output over every (engine, stem) pair in one dataset's
    scoring CSV. Returns {engine: {label: count}}."""
    cfg = DATASETS[dataset_name]
    csv_path = cfg["csv"]
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    results = {}
    for engine, dirname in ENGINE_DIRS.items():
        if engine_filter and engine != engine_filter:
            continue
        out_dir = cfg["sample_dir"] / dirname
        erows = [r for r in rows if r["engine"] == engine]
        if not erows:
            continue
        stems = sorted(set(r["image"] for r in erows))
        counts = {}
        for stem in stems:
            p = out_dir / f"{stem}.txt"
            text = p.read_text(encoding="utf-8-sig") if p.exists() else ""
            label = classify_output(text)
            counts[label] = counts.get(label, 0) + 1
        results[engine] = counts
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", choices=sorted(DATASETS.keys()), default=None,
                         help="Limit to one dataset (default: all known datasets)")
    parser.add_argument("--engine", choices=sorted(ENGINE_DIRS.keys()), default=None,
                         help="Limit to one engine (default: all engines present in the CSV)")
    args = parser.parse_args()

    dataset_names = [args.dataset] if args.dataset else sorted(DATASETS.keys())

    for name in dataset_names:
        try:
            results = classify_dataset(name, engine_filter=args.engine)
        except FileNotFoundError as e:
            print(f"=== {name} ===\n  SKIPPED: {e}\n")
            continue
        print(f"=== {name} ===")
        for engine, counts in results.items():
            n = sum(counts.values())
            print(f"  {engine:14s} n={n:4d}  {dict(sorted(counts.items(), key=lambda x: -x[1]))}")
        print()


if __name__ == "__main__":
    main()

# --- Ground truth loading, appended to ocr_output_classifier.py ---
# Different datasets' ground_truth.tsv files use slightly different stem
# conventions than the scoring CSV's "image" column:
#   - indicstr12_sample: GT stems carry a file extension (".jpeg") the CSV
#     strips off.
#   - synthetic_indicstr_tamil_sample: the scoring script prefixes CSV stems
#     with "sit_" relative to the GT file's raw stems.
# load_ground_truth() normalizes both cases and verifies against the actual
# CSV stems rather than assuming a fixed transform, so a lookup miss is
# loud (a KeyError-shaped empty dict warning) instead of silently returning "?".

import re as _re

_IMG_EXT_RE = _re.compile(r"\.(jpe?g|png|bmp|tiff?)$", _re.IGNORECASE)


def load_ground_truth(dataset_name: str) -> dict:
    """Load {stem: reference_text} for a dataset, normalized to match the
    stems used in that dataset's scoring CSV 'image' column."""
    cfg = DATASETS[dataset_name]
    gt_path = cfg["csv"].parent / "ground_truth.tsv"
    if not gt_path.exists():
        return {}

    csv_stems = set()
    if cfg["csv"].exists():
        rows = csv.DictReader(open(cfg["csv"], encoding="utf-8"))
        csv_stems = set(r["image"] for r in rows)

    gt = {}
    with open(gt_path, encoding="utf-8-sig") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) < 2:
                continue
            raw_stem = _IMG_EXT_RE.sub("", row[0].strip())
            text = row[1].strip()
            # try the raw stem, then the "sit_"-prefixed form (used by
            # synthetic_indicstr_tamil_sample's scoring script)
            for candidate in (raw_stem, f"sit_{raw_stem}"):
                gt[candidate] = text

    matched = len(csv_stems & gt.keys()) if csv_stems else len(gt)
    total = len(csv_stems) if csv_stems else len(gt)
    if csv_stems and matched < total:
        print(f"  [load_ground_truth WARNING] {dataset_name}: only {matched}/{total} CSV stems matched a GT entry")
    return gt
