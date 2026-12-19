import random
import shutil
from pathlib import Path

SOURCE_DIR = Path("data/raw/indicstr12/test")
IMAGES_DIR = SOURCE_DIR / "images"
GT_FILE = SOURCE_DIR / "test_gt.txt"

OUT_DIR = Path("data/raw/indicstr12_sample")
OUT_IMAGES_DIR = OUT_DIR / "images"
OUT_GT_FILE = OUT_DIR / "ground_truth.tsv"

SAMPLE_SIZE = 100
SEED = 42

OUT_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

with open(GT_FILE, "r", encoding="utf-8-sig") as f:
    lines = [line.rstrip("\n") for line in f if line.strip()]

pairs = []
for line in lines:
    parts = line.split("\t")
    if len(parts) != 2:
        continue
    rel_path, text = parts
    pairs.append((rel_path, text))

print(f"Total entries in ground truth: {len(pairs)}")

random.seed(SEED)
sample = random.sample(pairs, min(SAMPLE_SIZE, len(pairs)))

with open(OUT_GT_FILE, "w", encoding="utf-8", newline="") as f:
    for rel_path, text in sample:
        src_image = SOURCE_DIR / rel_path
        filename = Path(rel_path).name
        dst_image = OUT_IMAGES_DIR / filename
        shutil.copy(src_image, dst_image)
        f.write(f"{filename}\t{text}\n")

print(f"Sampled {len(sample)} images into {OUT_IMAGES_DIR}")
print(f"Ground truth written to {OUT_GT_FILE}")