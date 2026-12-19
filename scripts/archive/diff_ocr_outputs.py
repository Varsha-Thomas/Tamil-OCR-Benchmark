import difflib
from pathlib import Path

DATA_DIR = Path("data/raw")
REFERENCE_PATH = DATA_DIR / "reference.txt"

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
    return " ".join(text.split())


def show_diff(label, reference, hypothesis):
    print(f"{label}")
    print(f"  Reference:  {reference}")
    print(f"  Hypothesis: {hypothesis}")

    sm = difflib.SequenceMatcher(None, reference, hypothesis)
    edits = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        ref_part = reference[i1:i2] or "\u2205"
        hyp_part = hypothesis[j1:j2] or "\u2205"
        edits.append(f"    at char {i1}: '{ref_part}' -> '{hyp_part}'  ({tag})")

    if edits:
        print("  Differences:")
        for e in edits:
            print(e)
    else:
        print("  Differences: none (exact match)")
    print()


def main():
    if not REFERENCE_PATH.exists():
        raise SystemExit(f"Reference file not found: {REFERENCE_PATH}")

    reference = normalize(REFERENCE_PATH.read_text(encoding="utf-8-sig"))
    print(f"Reference: {reference}\n")

    for label, path in OUTPUTS:
        if not path.exists():
            print(f"[skip] {label}: file not found ({path})\n")
            continue
        hypothesis = normalize(path.read_text(encoding="utf-8-sig"))
        show_diff(label, reference, hypothesis)


if __name__ == "__main__":
    main()