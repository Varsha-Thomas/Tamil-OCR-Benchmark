import csv
from pathlib import Path

DATA_DIR = Path("data/raw")
REFERENCE_PATH = DATA_DIR / "reference.txt"

# (label, path) -- outputs to score against the reference
OUTPUTS = [
    ("PaddleOCR-VL (sample_line.png)", DATA_DIR / "paddleocr_output" / "sample_line.png.txt"),
    ("PaddleOCR-VL (sample_line_padded)", DATA_DIR / "paddleocr_output" / "sample_line_padded.txt"),
    ("Surya", DATA_DIR / "surya_output.txt"),
    ("Tesseract", DATA_DIR / "tesseract_output.txt"),
    ("Gemini 3.5 Flash (sample_line.png)", DATA_DIR / "gemini_output" / "sample_line.png.txt"),
    ("Gemini 3.5 Flash (sample_line_padded)", DATA_DIR / "gemini_output" / "sample_line_padded.txt"),
    ("Gemma 4 26B (sample_line.png)", DATA_DIR / "gemma_output" / "sample_line.png.txt"),
    ("Gemma 4 26B (sample_line_padded)", DATA_DIR / "gemma_output" / "sample_line_padded.txt"),
    ("Chandra (Datalab, sample_line.png)", DATA_DIR / "chandra_output" / "sample_line.png.txt"),
    ("Chandra (Datalab, sample_line_padded)", DATA_DIR / "chandra_output" / "sample_line_padded.txt"),
]


def normalize(text: str) -> str:
    """Collapse newlines/whitespace so multi-line OCR output compares fairly
    against a single-line reference."""
    return " ".join(text.split())


def levenshtein(a, b):
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        curr = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            curr[j] = min(
                prev[j] + 1,
                curr[j - 1] + 1,
                prev[j - 1] + cost,
            )
        prev = curr
    return prev[m]


def cer(reference: str, hypothesis: str) -> float:
    ref_chars = list(reference)
    hyp_chars = list(hypothesis)
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    return levenshtein(ref_chars, hyp_chars) / len(ref_chars)


def wer(reference: str, hypothesis: str) -> float:
    ref_words = reference.split()
    hyp_words = hypothesis.split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    return levenshtein(ref_words, hyp_words) / len(ref_words)


def main():
    if not REFERENCE_PATH.exists():
        raise SystemExit(f"Reference file not found: {REFERENCE_PATH}")

    reference = normalize(REFERENCE_PATH.read_text(encoding="utf-8-sig"))
    print(f"Reference: {reference}\n")

    rows = []
    for label, path in OUTPUTS:
        if not path.exists():
            print(f"[skip] {label}: file not found ({path})")
            continue
        hypothesis = normalize(path.read_text(encoding="utf-8-sig"))
        c = cer(reference, hypothesis)
        w = wer(reference, hypothesis)
        rows.append((label, hypothesis, c, w))
        print(f"{label}")
        print(f"  Output: {hypothesis}")
        print(f"  CER: {c:.2%}   WER: {w:.2%}\n")

    rows.sort(key=lambda r: r[2])

    out_csv = DATA_DIR / "cer_wer_results.csv"
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["engine", "output_text", "cer", "wer"])
        for label, hypothesis, c, w in rows:
            writer.writerow([label, hypothesis, f"{c:.4f}", f"{w:.4f}"])

    print(f"Saved results to {out_csv}")
    print("\nRanked by CER (lower is better):")
    for label, _, c, w in rows:
        print(f"  {label:<35} CER {c:6.2%}   WER {w:6.2%}")


if __name__ == "__main__":
    main()