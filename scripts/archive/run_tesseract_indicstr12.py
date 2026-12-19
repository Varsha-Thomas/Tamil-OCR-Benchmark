from pathlib import Path

import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

IMAGES_DIR = Path("data/raw/indicstr12_sample/images")
OUT_DIR = Path("data/raw/indicstr12_sample/tesseract_output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

images = sorted(IMAGES_DIR.glob("*.jpeg"))
if not images:
    raise SystemExit(f"No images found in {IMAGES_DIR}")

print(f"Found {len(images)} images")

for i, image_path in enumerate(images, 1):
    text = pytesseract.image_to_string(Image.open(image_path), lang="tam").strip()
    out_path = OUT_DIR / f"{image_path.stem}.txt"
    out_path.write_text(text, encoding="utf-8")
    if i % 20 == 0 or i == len(images):
        print(f"  {i}/{len(images)} done")

print("Done.")