import csv
import cv2
from pathlib import Path

BASE = Path("data/raw/self_collected_handwritten")
TAGS_FILE = BASE / "strata_tags.tsv"
IMAGES_DIR = BASE / "images"

def tag_degradation_type(image_path):
    try:
        img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            return "unknown"
        blur_score = cv2.Laplacian(img, cv2.CV_64F).var()
        return "blur" if blur_score < 100 else "clean"
    except Exception as e:
        print(f"  error on {image_path}: {e}")
        return "unknown"

rows = list(csv.DictReader(open(TAGS_FILE, encoding="utf-8"), delimiter="\t"))
counts = {}
for row in rows:
    img_path = IMAGES_DIR / row["filename"]
    if not img_path.exists():
        print(f"  missing image: {img_path}")
        row["degradation_type"] = "unknown"
    else:
        row["degradation_type"] = tag_degradation_type(img_path)
    counts[row["degradation_type"]] = counts.get(row["degradation_type"], 0) + 1

with open(TAGS_FILE, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)

print("degradation_type counts:", counts)
print(f"Updated {TAGS_FILE}")
