from pathlib import Path
from PIL import Image, ImageOps

SRC_DIR = Path("data/raw/indicstr12_sample/images")
DST_DIR = Path("data/raw/indicstr12_sample/images_padded")
DST_DIR.mkdir(parents=True, exist_ok=True)

count = 0
for img_path in sorted(SRC_DIR.glob("*")):
    if img_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        continue
    img = Image.open(img_path).convert("RGB")
    w, h = img.size
    border = max(40, int(0.25 * max(w, h)))
    padded = ImageOps.expand(img, border=border, fill="white")
    padded.save(DST_DIR / img_path.name)
    count += 1

print(f"Padded {count} images into {DST_DIR}")