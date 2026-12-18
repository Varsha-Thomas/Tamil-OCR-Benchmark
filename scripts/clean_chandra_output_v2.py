import re
from pathlib import Path

DATA_ROOT = Path("data/raw")
CHANDRA_DIRNAME = "chandra_output_v2"

IMG_TAG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)
ITALIC_RE = re.compile(r"\*(.+?)\*", re.DOTALL)
STRAY_ASTERISK_RE = re.compile(r"\*+")


def clean(text: str) -> str:
    cleaned = IMG_TAG_RE.sub("", text)
    cleaned = BOLD_RE.sub(r"\1", cleaned)
    cleaned = ITALIC_RE.sub(r"\1", cleaned)
    cleaned = STRAY_ASTERISK_RE.sub("", cleaned)
    cleaned = "\n".join(line for line in cleaned.splitlines() if line.strip())
    return cleaned


def main():
    chandra_dirs = sorted(DATA_ROOT.glob(f"*/{CHANDRA_DIRNAME}"))
    if not chandra_dirs:
        print(f"No {CHANDRA_DIRNAME} folders found under {DATA_ROOT}/*/")
        return

    total_changed = 0
    for src_dir in chandra_dirs:
        dataset_name = src_dir.parent.name
        changed = 0
        asterisks_removed = 0
        n_files = 0
        for txt_path in sorted(src_dir.glob("*.txt")):
            n_files += 1
            original = txt_path.read_text(encoding="utf-8")
            cleaned = clean(original)
            if cleaned != original:
                txt_path.write_text(cleaned, encoding="utf-8")
                changed += 1
            asterisks_removed += original.count("*") - cleaned.count("*")
        print(
            f"{dataset_name}: {n_files} file(s) scanned, {changed} changed, "
            f"{asterisks_removed} asterisk char(s) removed total"
        )
        total_changed += changed

    print(f"\nDone. {total_changed} file(s) changed across {len(chandra_dirs)} dataset(s).")
    print(
        "Reminder: re-run the CER/WER/F1 and F3 scripts for Chandra on any dataset "
        "reported above with changed > 0 -- existing scored CSVs are stale for those."
    )


if __name__ == "__main__":
    main()
