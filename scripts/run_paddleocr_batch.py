import os
os.environ["FLAGS_allocator_strategy"] = "auto_growth"

from pathlib import Path
from paddleocr import PaddleOCRVL

def main():
    IMAGES_DIR = Path("data/raw/indicstr12_sample/images")
    OUTPUT_DIR = Path("data/raw/indicstr12_sample/paddleocr_output_v2")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_image_paths = sorted(
        p for p in IMAGES_DIR.glob("*")
        if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )

    if not all_image_paths:
        raise SystemExit(f"No images found in {IMAGES_DIR}")

    todo = [p for p in all_image_paths if not (OUTPUT_DIR / f"{p.stem}.txt").exists()]
    skipped = len(all_image_paths) - len(todo)
    print(f"Found {len(all_image_paths)} image(s) in {IMAGES_DIR}")
    print(f"{skipped} already have output, {len(todo)} to process")

    if not todo:
        print("Nothing to do.")
        return

    pipeline = PaddleOCRVL(use_queues=False, use_layout_detection=False)
    print("Model loaded. Processing one image at a time so a single bad "
          "image can't take down the whole batch.")

    def extract_text(res):
        blocks = res["parsing_res_list"]
        lines = []
        for block in blocks:
            content = getattr(block, "content", None)
            if content is None and isinstance(block, dict):
                content = block.get("content")
            if content:
                lines.append(str(content).strip())
        return "\n".join(lines)

    done = failed = 0
    failed_names = []
    for i, image_path in enumerate(todo, start=1):
        try:
            output = pipeline.predict([str(image_path)])
            for res in output:
                stem = Path(res["input_path"]).stem
                text = extract_text(res)
                (OUTPUT_DIR / f"{stem}.txt").write_text(text, encoding="utf-8")
                done += 1
        except Exception as e:
            print(f"  FAILED on {image_path.name}: {type(e).__name__}: {e}", flush=True)
            failed_names.append(image_path.name)
            failed += 1
        if i % 10 == 0 or i == len(todo):
            print(f"  ...{i}/{len(todo)} processed (done={done}, failed={failed})", flush=True)

    print(f"\nDone. {done} newly done, {skipped} already existed, {failed} failed. Output in {OUTPUT_DIR}")
    if failed_names:
        print("Failed images (no output written, will retry next run):")
        for name in failed_names:
            print(f"  - {name}")

if __name__ == "__main__":
    main()
