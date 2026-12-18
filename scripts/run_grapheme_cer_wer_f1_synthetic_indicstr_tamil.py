import csv
import regex
from pathlib import Path

POOL_DIR = Path("data/raw/indicstr12_sample")
DATASET_DIR = Path("data/raw/synthetic_indicstr_tamil_sample")
GT_PATH = DATASET_DIR / "ground_truth.tsv"

ENGINES = {
    "tesseract": POOL_DIR / "tesseract_output_v2",
    "surya": POOL_DIR / "surya_output_v2",
    "paddleocr_vl": POOL_DIR / "paddleocr_output_v2",
    "gemini": POOL_DIR / "gemini_output_v2",
    "gemma": POOL_DIR / "gemma_output_v2",
    "chandra": POOL_DIR / "chandra_output_v2",
    "easyocr": POOL_DIR / "easyocr_output",
}

PRE_BASE_MATRAS = {"\u0bc6", "\u0bc7", "\u0bc8"}  # E, EE, AI

def grapheme_clusters(text):
    return regex.findall(r"\X", text.strip())

def load_ground_truth():
    gt = {}
    with open(GT_PATH, encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter="\t")
        for row in reader:
            if len(row) < 2:
                continue
            orig_stem = row[0].strip()
            stem = f"sit_{orig_stem}"
            gt[stem] = row[1].strip()
    return gt

def levenshtein_ops(ref, hyp):
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
    ops = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            ops.append(("match", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append(("sub", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("del", i - 1, None)); i -= 1
        else:
            ops.append(("ins", None, j - 1)); j -= 1
    ops.reverse()
    return ops

def compute_cer(ref_clusters, hyp_clusters):
    ops = levenshtein_ops(ref_clusters, hyp_clusters)
    s = sum(1 for op in ops if op[0] == "sub")
    d = sum(1 for op in ops if op[0] == "del")
    ins = sum(1 for op in ops if op[0] == "ins")
    n = len(ref_clusters)
    cer = (s + d + ins) / n if n else 0.0
    return cer, s, d, ins, ops

def detect_reorder(ref_clusters, hyp_clusters, ops):
    reorder_positions = set()
    for idx, op in enumerate(ops):
        kind, ri, hi = op
        if kind not in ("sub", "del"):
            continue
        ref_cluster = ref_clusters[ri]
        if len(ref_cluster) < 2:
            continue
        base, matra = ref_cluster[0], ref_cluster[-1]
        if matra not in PRE_BASE_MATRAS:
            continue

        anchor_hi = hi
        if anchor_hi is None:
            for j in range(idx - 1, -1, -1):
                if ops[j][2] is not None:
                    anchor_hi = ops[j][2]
                    break
            if anchor_hi is None:
                for j in range(idx + 1, len(ops)):
                    if ops[j][2] is not None:
                        anchor_hi = ops[j][2]
                        break
        if anchor_hi is None:
            continue

        nearby = [o for o in ops if o[0] in ("ins", "sub") and o[2] is not None and abs(o[2] - anchor_hi) <= 2]
        hyp_positions = sorted(set(o[2] for o in nearby))

        found = False
        for p in hyp_positions:
            c = hyp_clusters[p]
            if c == matra + base:
                found = True
                break
        if not found:
            for k in range(len(hyp_positions) - 1):
                if hyp_positions[k + 1] != hyp_positions[k] + 1:
                    continue
                c1, c2 = hyp_clusters[hyp_positions[k]], hyp_clusters[hyp_positions[k + 1]]
                if c1 == matra and c2 == base:
                    found = True
                    break
        if found:
            reorder_positions.add(ri)
    return reorder_positions

def score_pair(ref_text, hyp_text):
    ref_clusters = grapheme_clusters(ref_text)
    hyp_clusters = grapheme_clusters(hyp_text)
    cer, s, d, ins, ops = compute_cer(ref_clusters, hyp_clusters)

    ref_words = ref_text.split()
    hyp_words = hyp_text.split()
    word_ops = levenshtein_ops(ref_words, hyp_words)
    ws = sum(1 for op in word_ops if op[0] == "sub")
    wd = sum(1 for op in word_ops if op[0] == "del")
    wins = sum(1 for op in word_ops if op[0] == "ins")
    n_words = len(ref_words)
    wer = (ws + wd + wins) / n_words if n_words else 0.0

    reorder_set = detect_reorder(ref_clusters, hyp_clusters, ops)
    e_total = s + d + ins
    r = len(reorder_set)
    m = e_total - r
    n = len(ref_clusters)
    return {
        "cer": cer, "wer": wer,
        "f1_reorder": (r / n if n else 0.0),
        "f1_misread": (m / n if n else 0.0),
        "n_clusters": n, "sub": s, "del": d, "ins": ins,
        "n_ref_words": n_words, "word_edit_ops": ws + wd + wins,
        "reorder_count": r, "misread_count": m,
    }

def main():
    gt = load_ground_truth()
    print(f"Loaded {len(gt)} ground-truth entries", flush=True)
    rows = []
    for engine, out_dir in ENGINES.items():
        if not out_dir.exists():
            print(f"{engine}: output dir {out_dir} not found, skipping", flush=True)
            continue
        total_cer = total_wer = total_reorder = total_misread = 0.0
        count = 0
        sum_ref_clusters = sum_edit_ops = 0
        sum_ref_words = sum_word_edit_ops = 0
        sum_reorder = sum_misread = 0
        for stem, ref_text in gt.items():
            txt_path = out_dir / f"{stem}.txt"
            if not txt_path.exists():
                continue
            hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
            result = score_pair(ref_text, hyp_text)
            total_cer += result["cer"]
            total_wer += result["wer"]
            total_reorder += result["f1_reorder"]
            total_misread += result["f1_misread"]
            count += 1
            rows.append({"engine": engine, "image": stem, **result})

            sum_ref_clusters += result["n_clusters"]
            sum_edit_ops += result["sub"] + result["del"] + result["ins"]
            sum_ref_words += result["n_ref_words"]
            sum_word_edit_ops += result["word_edit_ops"]
            sum_reorder += result["reorder_count"]
            sum_misread += result["misread_count"]

        if count:
            macro_cer = total_cer / count
            macro_wer = total_wer / count
            macro_reorder = total_reorder / count
            macro_misread = total_misread / count
            micro_cer = sum_edit_ops / sum_ref_clusters if sum_ref_clusters else 0.0
            micro_wer = sum_word_edit_ops / sum_ref_words if sum_ref_words else 0.0
            micro_reorder = sum_reorder / sum_ref_clusters if sum_ref_clusters else 0.0
            micro_misread = sum_misread / sum_ref_clusters if sum_ref_clusters else 0.0
            print(f"{engine}: n={count}", flush=True)
            print(f"  macro (per-image avg): CER={macro_cer:.4f}  WER={macro_wer:.4f}  F1-reorder={macro_reorder:.4f}  F1-misread={macro_misread:.4f}", flush=True)
            print(f"  micro (corpus-level):  CER={micro_cer:.4f}  WER={micro_wer:.4f}  F1-reorder={micro_reorder:.4f}  F1-misread={micro_misread:.4f}", flush=True)
        else:
            print(f"{engine}: 0 matching outputs found in {out_dir}", flush=True)
    if rows:
        DATASET_DIR.mkdir(parents=True, exist_ok=True)
        out_csv = DATASET_DIR / "grapheme_cer_wer_f1_results_synthetic_indicstr_tamil.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nWrote per-image results to {out_csv}", flush=True)

if __name__ == "__main__":
    main()
