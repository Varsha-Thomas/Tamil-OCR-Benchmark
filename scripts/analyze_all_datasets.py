import csv
import re
from pathlib import Path

FAIL_RE = re.compile(r"empty\s+response\.?", re.IGNORECASE)

def classify_script(text):
    if FAIL_RE.fullmatch(text.strip()):
        return "empty (artifact)"
    has_tamil = any("\u0b80" <= ch <= "\u0bff" for ch in text)
    has_malayalam = any("\u0d00" <= ch <= "\u0d7f" for ch in text)
    has_latin = any(ch.isascii() and ch.isalpha() for ch in text)
    if not text.strip():
        return "empty"
    if has_tamil and not has_malayalam and not has_latin:
        return "tamil_only"
    if has_malayalam and not has_tamil:
        return "malayalam"
    if has_latin and not has_tamil and not has_malayalam:
        return "latin_english"
    return "mixed"

DATASETS = {
    "indicstr12_sample (final)": {
        "sample_dir": Path("data/raw/indicstr12_sample"),
        "csv": Path("data/raw/indicstr12_sample/grapheme_cer_wer_f1_results_final.csv"),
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

ENGINE_DIRS = {
    "tesseract": "tesseract_output_v2",
    "surya": "surya_output_v2",
    "paddleocr_vl": "paddleocr_output_v2",
    "gemini": "gemini_output_v2",
    "gemma": "gemma_output_v2",
    "chandra": "chandra_output_v2",
    "easyocr": "easyocr_output",
}

for label, cfg in DATASETS.items():
    csv_path = cfg["csv"]
    if not csv_path.exists():
        print(f"{label}: CSV not found at {csv_path}, skipping\n")
        continue
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    print(f"=== {label}  ({csv_path.name}, {len(rows)} rows) ===")
    for engine, dirname in ENGINE_DIRS.items():
        out_dir = cfg["sample_dir"] / dirname
        erows = [r for r in rows if r["engine"] == engine]
        if not erows:
            continue
        stems = sorted(set(r["image"] for r in erows))
        counts = {}
        for stem in stems:
            p = out_dir / f"{stem}.txt"
            text = p.read_text(encoding="utf-8-sig").strip() if p.exists() else ""
            label_c = classify_script(text)
            counts[label_c] = counts.get(label_c, 0) + 1
        print(f"  {engine:14s} n={len(stems):4d}  {dict(sorted(counts.items(), key=lambda x: -x[1]))}")
    print()
