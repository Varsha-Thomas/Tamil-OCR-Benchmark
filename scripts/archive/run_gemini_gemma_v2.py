import time
from pathlib import Path
from google import genai

IMAGES_DIR = Path("data/raw/indicstr12_sample/images")
IMAGES = sorted(
    p for p in IMAGES_DIR.glob("*")
    if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
)
if not IMAGES:
    raise SystemExit(f"No images found in {IMAGES_DIR}")

PROMPT = (
    "Transcribe only the text exactly as it visually appears in this image, "
    "character by character. Do not translate, explain, describe, or add any "
    "commentary. Do not complete partial words or extend the text beyond what "
    "is visible, even if it looks like a fragment of a longer phrase or slogan "
    "- transcribe only the exact visible characters. If no readable text is "
    "visible anywhere in the image, output nothing at all: an empty response, "
    "not a description of the image or an explanation of why there is no text."
)

MODELS = {"gemini": "gemini-3.5-flash-lite", "gemma": "gemma-4-26b-a4b-it"}

client = genai.Client()
print(f"Found {len(IMAGES)} image(s) in {IMAGES_DIR}", flush=True)

def call_model(model_id, image_path):
    uploaded = client.files.upload(file=str(image_path))
    response = client.models.generate_content(model=model_id, contents=[uploaded, PROMPT])
    return (response.text or "").strip()

for label, model_id in MODELS.items():
    out_dir = Path("data/raw/indicstr12_sample") / f"{label}_output_v2"
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== Running {label} ({model_id}) ===", flush=True)
    done = skipped = failed = 0
    for i, image_path in enumerate(IMAGES, start=1):
        stem = image_path.stem
        txt_path = out_dir / f"{stem}.txt"
        if txt_path.exists():
            skipped += 1
            continue
        try:
            text = call_model(model_id, image_path)
            txt_path.write_text(text, encoding="utf-8")
            done += 1
        except Exception as e:
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                print(f"  Rate limit hit at {stem}. Waiting 60s and retrying once...", flush=True)
                time.sleep(60)
                try:
                    text = call_model(model_id, image_path)
                    txt_path.write_text(text, encoding="utf-8")
                    done += 1
                except Exception as e2:
                    print(f"  Failed again on {stem}: {e2}", flush=True)
                    failed += 1
            else:
                print(f"  Error on {stem}: {e}", flush=True)
                failed += 1
        if i % 10 == 0:
            print(f"  ...{i}/{len(IMAGES)} processed so far (done={done}, skipped={skipped}, failed={failed})", flush=True)
        time.sleep(2)
    print(f"\n{label}: {done} newly done, {skipped} already existed, {failed} failed. Output in {out_dir}", flush=True)
print("\nAll models complete.", flush=True)
