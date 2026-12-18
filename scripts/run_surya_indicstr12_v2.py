import re
import subprocess
import json
import shutil
from pathlib import Path

IMAGES_DIR = Path("data/raw/indicstr12_sample/images_padded")
RAW_OUT_DIR = Path("data/raw/indicstr12_sample/surya_raw_v2")
OUT_DIR = Path("data/raw/indicstr12_sample/surya_output_v2")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TAG_RE = re.compile(r"<[^>]+>")
IMG_EXTS = {".png", ".jpg", ".jpeg"}

def parse_results_into(results_path, out_dir, key_to_stem=None):
    with open(results_path, "r", encoding="utf-8") as f:
        results = json.load(f)
    count = 0
    for key, pages in results.items():
        stem = key_to_stem.get(key, key) if key_to_stem else key
        lines = []
        for page in pages:
            for block in page.get("blocks", []):
                html = block.get("html", "") or ""
                text = TAG_RE.sub("", html).strip()
                if text:
                    lines.append(text)
        (out_dir / f"{stem}.txt").write_text("\n".join(lines), encoding="utf-8")
        count += 1
    return count

padded_files = [p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in IMG_EXTS]
padded_stem_to_path = {p.stem: p for p in padded_files}
padded_stems = set(padded_stem_to_path.keys())
done_stems = set(p.stem for p in OUT_DIR.glob("*.txt"))
missing = sorted(padded_stems - done_stems)

print(f"{len(padded_stems)} padded images found, {len(done_stems)} already have output, {len(missing)} to process.")

if not missing:
    print("Nothing to do.")
else:
    RETRY_DIR = Path("data/raw/indicstr12_sample/surya_retry_padded")
    if RETRY_DIR.exists():
        shutil.rmtree(RETRY_DIR)
    RETRY_DIR.mkdir(parents=True)

    manifest = {}
    for stem in missing:
        src = padded_stem_to_path[stem]
        safe_stem = stem.replace(".", "_")
        manifest[safe_stem] = stem
        shutil.copy2(src, RETRY_DIR / f"{safe_stem}{src.suffix}")

    retry_raw_dir = RAW_OUT_DIR / "retry_new"
    if retry_raw_dir.exists():
        shutil.rmtree(retry_raw_dir)
    print(f"Running surya_ocr on {len(missing)} missing images...")
    subprocess.run(["surya_ocr", str(RETRY_DIR), "--output_dir", str(retry_raw_dir)], check=True)

    retry_results = list(retry_raw_dir.rglob("results.json"))
    if not retry_results:
        raise SystemExit("surya_ocr produced no results.json for the retry batch -- check the output above.")

    count = parse_results_into(retry_results[0], OUT_DIR, key_to_stem=manifest)
    print(f"Parsed {count} new results into {OUT_DIR}")

    still_missing = padded_stems - set(p.stem for p in OUT_DIR.glob("*.txt"))
    if still_missing:
        print(f"WARNING: {len(still_missing)} still missing: {sorted(still_missing)}")
    else:
        print("All padded images now have output.")
