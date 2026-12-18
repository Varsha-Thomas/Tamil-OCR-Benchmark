from pathlib import Path

import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

IMAGES_DIR = Path("data/raw/self_collected_handwritten/images")
OUT_DIR = Path("data/raw/self_collected_handwritten/tesseract_output_v2")
OUT_DIR.mkdir(parents=True, exist_ok=True)

images = sorted(
    p for p in IMAGES_DIR.glob("*")
    if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
)
if not images:
    raise SystemExit(f"No images found in {IMAGES_DIR}")

todo = [p for p in images if not (OUT_DIR / f"{p.stem}.txt").exists()]
print(f"Found {len(images)} images, {len(images) - len(todo)} already have output, {len(todo)} to process")

for i, image_path in enumerate(todo, 1):
    text = pytesseract.image_to_string(
        Image.open(image_path), lang="tam", config="--psm 6"
    ).strip()
    out_path = OUT_DIR / f"{image_path.stem}.txt"
    out_path.write_text(text, encoding="utf-8")
    print(f"  {i}/{len(todo)} done: {image_path.name}", flush=True)

print("Done.")
