import random
import shutil
from pathlib import Path
from collections import defaultdict

SOURCE_DIR = Path("data/raw/indicstr12/test")
GT_FILE = SOURCE_DIR / "test_gt.txt"

OUT_DIR = Path("data/raw/indicstr12_sample")
OUT_IMAGES_DIR = OUT_DIR / "images"
OUT_GT_FILE = OUT_DIR / "ground_truth.tsv"
TAGS_FILE = OUT_DIR / "strata_tags.tsv"

ORIGINAL_SIZE = 100
ADDITIONAL_SIZE = 200
SEED = 42

PRE_BASE_MATRAS = {"\u0bc6", "\u0bc7", "\u0bc8"}
VIRAMA = "\u0bcd"

def tag_matra_present(text):
    return any(ch in PRE_BASE_MATRAS for ch in text)

def tag_conjunct_density(text):
    n = text.count(VIRAMA)
    if n == 0:
        return "none"
    elif n <= 2:
        return "low"
    return "high"

def tag_degradation_type(image_path):
    try:
        import cv2
        img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            return "unknown"
        blur_score = cv2.Laplacian(img, cv2.CV_64F).var()
        return "blur" if blur_score < 100 else "clean"  # heuristic -- needs manual spot-check
    except ImportError:
        return "unclassified"

with open(GT_FILE, "r", encoding="utf-8-sig") as f:
    lines = [line.rstrip("\n") for line in f if line.strip()]

pairs = []
for line in lines:
    parts = line.split("\t")
    if len(parts) == 2:
        pairs.append((parts[0], parts[1]))

print(f"Total entries in ground truth: {len(pairs)}")

random.seed(SEED)
original_sample = random.sample(pairs, min(ORIGINAL_SIZE, len(pairs)))
original_set = set(original_sample)
remaining_pairs = [p for p in pairs if p not in original_set]
print(f"Remaining pool after excluding original {len(original_sample)}: {len(remaining_pairs)}")

buckets = defaultdict(list)
for rel_path, text in remaining_pairs:
    key = (tag_matra_present(text), tag_conjunct_density(text))
    buckets[key].append((rel_path, text))

print("Stratum distribution in remaining pool:")
for key, items in sorted(buckets.items()):
    print(f"  matra_present={key[0]}, conjunct_density={key[1]}: {len(items)} candidates")

additional_sample = []
total_remaining = len(remaining_pairs)
for key, items in buckets.items():
    quota = min(round(ADDITIONAL_SIZE * len(items) / total_remaining), len(items))
    additional_sample.extend(random.sample(items, quota))

if len(additional_sample) > ADDITIONAL_SIZE:
    additional_sample = random.sample(additional_sample, ADDITIONAL_SIZE)
elif len(additional_sample) < ADDITIONAL_SIZE:
    chosen = set(additional_sample)
    leftover = [p for p in remaining_pairs if p not in chosen]
    additional_sample.extend(random.sample(leftover, ADDITIONAL_SIZE - len(additional_sample)))

print(f"Drew {len(additional_sample)} additional images via stratified sampling")

all_sampled = original_sample + additional_sample
OUT_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

with open(OUT_GT_FILE, "w", encoding="utf-8", newline="") as gt_f, \
     open(TAGS_FILE, "w", encoding="utf-8", newline="") as tags_f:
    tags_f.write("filename\tmatra_present\tconjunct_density\tdegradation_type\tcapture_source\n")
    for rel_path, text in all_sampled:
        src_image = SOURCE_DIR / rel_path
        filename = Path(rel_path).name
        dst_image = OUT_IMAGES_DIR / filename
        if not dst_image.exists():
            shutil.copy(src_image, dst_image)
        gt_f.write(f"{filename}\t{text}\n")
        matra = tag_matra_present(text)
        conjunct = tag_conjunct_density(text)
        degradation = tag_degradation_type(dst_image)
        tags_f.write(f"{filename}\t{matra}\t{conjunct}\t{degradation}\tIndicSTR12\n")

print(f"\nTotal sample size: {len(all_sampled)} ({ORIGINAL_SIZE} original + {len(additional_sample)} new)")
print(f"Ground truth: {OUT_GT_FILE}")
print(f"Strata tags: {TAGS_FILE}")
