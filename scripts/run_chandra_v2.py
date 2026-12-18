import os
import time
from pathlib import Path
import requests

IMAGES_DIR = Path("data/raw/indicstr12_sample/images")
OUT_DIR = Path("data/raw/indicstr12_sample/chandra_output_v2")
OUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = sorted(
    p for p in IMAGES_DIR.glob("*")
    if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
)
if not IMAGES:
    raise SystemExit(f"No images found in {IMAGES_DIR}")

API_KEY = os.environ.get("DATALAB_API_KEY")
if not API_KEY:
    raise SystemExit("DATALAB_API_KEY environment variable is not set.")

BASE_URL = "https://www.datalab.to/api/v1/convert"
HEADERS = {"X-API-Key": API_KEY}

print(f"Found {len(IMAGES)} image(s) in {IMAGES_DIR}", flush=True)

done = skipped = failed = 0

for i, image_path in enumerate(IMAGES, start=1):
    stem = image_path.stem
    txt_path = OUT_DIR / f"{stem}.txt"

    if txt_path.exists():
        skipped += 1
        continue

    try:
        with open(image_path, "rb") as f:
            resp = requests.post(
                BASE_URL, headers=HEADERS,
                files={"file": (image_path.name, f, "image/png")},
                data={
                    "mode": "accurate",
                    "disable_image_captions": "true",
                    "disable_image_extraction": "true",
                },
            )
        resp.raise_for_status()
        submitted = resp.json()
        check_url = submitted["request_check_url"]

        result = None
        for _ in range(60):  # up to ~3 minutes of polling
            time.sleep(3)
            poll = requests.get(check_url, headers=HEADERS)
            poll.raise_for_status()
            result = poll.json()
            if result.get("status") == "complete":
                break

        if result is None or result.get("status") != "complete":
            print(f"  Timed out waiting on {stem}", flush=True)
            failed += 1
            continue
        if not result.get("success", True):
            print(f"  Chandra reported failure on {stem}: {result.get('error')}", flush=True)
            failed += 1
            continue

        text = (result.get("markdown") or "").strip()
        txt_path.write_text(text, encoding="utf-8")
        done += 1

    except Exception as e:
        print(f"  Error on {stem}: {e}", flush=True)
        failed += 1

    if i % 10 == 0:
        print(f"  ...{i}/{len(IMAGES)} processed so far (done={done}, skipped={skipped}, failed={failed})", flush=True)

print(f"\nDone. {done} newly done, {skipped} already existed, {failed} failed. Output in {OUT_DIR}", flush=True)
