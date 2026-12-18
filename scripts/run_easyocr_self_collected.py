from pathlib import Path
import easyocr

IMAGES_DIR = Path("data/raw/self_collected_handwritten/images")
OUT_DIR = Path("data/raw/self_collected_handwritten/easyocr_output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

images = sorted(
    p for p in IMAGES_DIR.glob("*")
    if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
)
if not images:
    raise SystemExit(f"No images found in {IMAGES_DIR}")

print(f"Found {len(images)} image(s) in {IMAGES_DIR}", flush=True)
print("Loading EasyOCR reader (model_storage_directory=E:/easyocr_models)...", flush=True)

reader = easyocr.Reader(
    ["ta"], gpu=False, model_storage_directory="E:/easyocr_models"
)

done = skipped = failed = 0
for i, image_path in enumerate(images, start=1):
    stem = image_path.stem
    out_path = OUT_DIR / f"{stem}.txt"
    if out_path.exists():
        skipped += 1
        continue
    try:
        result = reader.readtext(str(image_path), detail=0)
        text = "\n".join(result)
        out_path.write_text(text, encoding="utf-8")
        done += 1
    except Exception as e:
        print(f"  Error on {stem}: {e}", flush=True)
        failed += 1
    if i % 5 == 0 or i == len(images):
        print(f"  ...{i}/{len(images)} processed (done={done}, skipped={skipped}, failed={failed})", flush=True)

print(f"\nDone. {done} newly done, {skipped} already existed, {failed} failed. Output in {OUT_DIR}", flush=True)
