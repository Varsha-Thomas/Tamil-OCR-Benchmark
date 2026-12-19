import re
from pathlib import Path

SRC_DIR = Path("data/raw/indicstr12_sample/chandra_output_v2")
IMG_TAG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")

count = 0
for txt_path in sorted(SRC_DIR.glob("*.txt")):
    original = txt_path.read_text(encoding="utf-8")
    cleaned = IMG_TAG_RE.sub("", original)
    cleaned = "\n".join(line for line in cleaned.splitlines() if line.strip())
    if cleaned != original:
        txt_path.write_text(cleaned, encoding="utf-8")
        count += 1

print(f"Cleaned {count} file(s) with image-tag markdown removed in place")