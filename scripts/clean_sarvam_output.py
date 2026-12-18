import re, sys
from pathlib import Path
d = Path(sys.argv[1]); n = 0
for f in d.glob("*.txt"):
    t = f.read_text(encoding="utf-8"); o = t
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)   # embedded images
    t = re.sub(r"(?m)^\s*#+\s*", "", t)          # markdown headings
    t = re.sub(r"\*+", "", t)                    # bold/italic markers
    t = t.strip()
    if t != o: f.write_text(t, encoding="utf-8"); n += 1
print(f"{n} file(s) cleaned in {d}")
