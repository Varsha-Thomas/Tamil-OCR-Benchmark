import csv
from pathlib import Path

POOL_DIR = Path("data/raw/indicstr12_sample")
CSV_PATH = Path("data/raw/synthetic_indicstr_tamil_sample/grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv")

ENGINES = {
    "tesseract": POOL_DIR / "tesseract_output_v2",
    "surya": POOL_DIR / "surya_output_v2",
    "paddleocr_vl": POOL_DIR / "paddleocr_output_v2",
    "gemini": POOL_DIR / "gemini_output_v2",
    "gemma": POOL_DIR / "gemma_output_v2",
    "chandra": POOL_DIR / "chandra_output_v2",
    "easyocr": POOL_DIR / "easyocr_output",
}

def classify_script(text):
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

rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
all_stems = sorted(set(r["image"] for r in rows))

print(f"=== Per-engine script classification across the {len(all_stems)} synthetic Tamil sample images ===\n")
for engine, out_dir in ENGINES.items():
    if not out_dir.exists():
        print(f"{engine}: output dir {out_dir} not found, skipping\n")
        continue
    counts = {}
    for stem in all_stems:
        p = out_dir / f"{stem}.txt"
        text = p.read_text(encoding="utf-8-sig").strip() if p.exists() else ""
        label = "no_output_file" if not p.exists() else classify_script(text)
        counts[label] = counts.get(label, 0) + 1
    print(f"{engine}: {dict(sorted(counts.items(), key=lambda x: -x[1]))}")

print("\n=== The two flagged scene-text images across every engine ===")
targets = ["sit_10_35.0_35520", "sit_10_4.0_4189"]
gt = {"sit_10_35.0_35520": "\u0baa\u0bbe\u0ba4\u0bc1\u0b95\u0bbe\u0baa\u0bcd\u0baa\u0bbe\u0b95\u0b9a\u0bcd",
      "sit_10_4.0_4189": "\u0ba8\u0bc1\u0ba9\u0bbf\u0baa\u0bcd\u0baa\u0b95\u0bc1\u0ba4\u0bbf"}
for stem in targets:
    print(f"\n--- {stem}  (ref={gt[stem]!r}) ---")
    for engine, out_dir in ENGINES.items():
        p = out_dir / f"{stem}.txt"
        if p.exists():
            text = p.read_text(encoding="utf-8-sig").strip()
            print(f"  {engine}: {text[:120]!r}")
        else:
            print(f"  {engine}: [no output file]")
