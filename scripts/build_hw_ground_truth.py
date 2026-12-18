import csv, random, shutil
from pathlib import Path

random.seed(42)
SRC_IMAGES = Path("downloads/hw_words_tamil/test/images")
ANNOT = Path("downloads/hw_words_tamil/test/test_gt.txt")
DEST_IMAGES = Path("data/raw/indicstr12_sample/images")
OUT_DIR = Path("data/raw/hw_words_tamil_sample")
OUT_DIR.mkdir(parents=True, exist_ok=True)

all_images = list(SRC_IMAGES.glob("*.jpg"))
print(f"Found {len(all_images)} source images")
sampled = random.sample(all_images, 100)

gt_lookup = {}
with open(ANNOT, encoding="utf-8-sig") as f:
    reader = csv.reader(f, delimiter="\t")
    for row in reader:
        if len(row) < 2:
            continue
        key = row[0].replace("images/", "").strip()
        stem = Path(key).stem
        gt_lookup[stem] = row[1].strip()

matched = 0
gt_out = []
for img in sampled:
    stem = img.stem
    prefixed_name = f"hw_{img.name}"
    shutil.copy2(img, DEST_IMAGES / prefixed_name)
    if stem in gt_lookup:
        gt_out.append((prefixed_name, gt_lookup[stem]))
        matched += 1
    else:
        print(f"WARNING: no ground truth found for {img.name}")

print(f"Copied 100 sampled files with hw_ prefix, matched {matched} of 100")

out_path = OUT_DIR / "ground_truth.tsv"
with open(out_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerows(gt_out)
print(f"Wrote ground truth to {out_path}")
