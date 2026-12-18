import random
import time
from pathlib import Path
from google import genai

IMAGES_DIR = Path("data/raw/self_collected_handwritten/images")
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

MAX_RETRIES = 5
BASE_DELAY_SECONDS = 5
MAX_DELAY_SECONDS = 120


def is_rate_limit(exc):
    msg = str(exc)
    return "429" in msg or "RESOURCE_EXHAUSTED" in msg


def call_model(model_id, image_path):
    uploaded = client.files.upload(file=str(image_path))
    response = client.models.generate_content(model=model_id, contents=[uploaded, PROMPT])
    return (response.text or "").strip()


def call_model_with_retry(model_id, image_path, label, stem):
    last_exc = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            return call_model(model_id, image_path)
        except Exception as e:
            last_exc = e
            if attempt == MAX_RETRIES:
                break
            delay = min(BASE_DELAY_SECONDS * (2 ** attempt), MAX_DELAY_SECONDS)
            delay += random.uniform(0, delay * 0.1)
            reason = "rate limit" if is_rate_limit(e) else "error"
            print(f"  {label}/{stem}: attempt {attempt + 1}/{MAX_RETRIES + 1} failed "
                  f"({reason}: {str(e)[:160]}). Retrying in {delay:.0f}s...", flush=True)
            time.sleep(delay)
    raise last_exc


client = genai.Client()
print(f"Found {len(IMAGES)} image(s) in {IMAGES_DIR}", flush=True)

for label, model_id in MODELS.items():
    out_dir = Path("data/raw/self_collected_handwritten") / f"{label}_output_v2"
    out_dir.mkdir(parents=True, exist_ok=True)
    failures = []
    print(f"\n=== Running {label} ({model_id}) ===", flush=True)
    done = skipped = failed = 0
    for i, image_path in enumerate(IMAGES, start=1):
        stem = image_path.stem
        txt_path = out_dir / f"{stem}.txt"
        if txt_path.exists():
            skipped += 1
            continue
        try:
            text = call_model_with_retry(model_id, image_path, label, stem)
            txt_path.write_text(text, encoding="utf-8")
            done += 1
        except Exception as e:
            print(f"  {label}/{stem}: all {MAX_RETRIES + 1} attempts failed, giving up "
                  f"on this image: {e}", flush=True)
            failures.append((stem, str(e)))
            failed += 1
        if i % 5 == 0:
            print(f"  ...{i}/{len(IMAGES)} processed so far (done={done}, skipped={skipped}, failed={failed})", flush=True)
        time.sleep(2)
    print(f"\n{label}: {done} newly done, {skipped} already existed, {failed} failed. Output in {out_dir}", flush=True)
    if failures:
        import csv
        fail_csv = out_dir / f"call_failures_{label}.csv"
        with open(fail_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stem", "error"])
            w.writerows(failures)
        print(f"  {len(failures)} failure(s) logged to {fail_csv} -- re-run this script to retry "
              f"them (skip-if-exists means only missing/failed images are attempted again)", flush=True)
print("\nAll models complete.", flush=True)
