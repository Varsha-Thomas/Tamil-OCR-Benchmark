"""
Extend F3 (degradation-conditioned confusion taxonomy) to self_collected_handwritten
and synthetic_r_tamil_sample -- the two datasets whose strata_tags.tsv now carry real
(non-"unclassified") degradation_type values per the 2026-09-25 tagging session.

Drop this into scripts/ next to the other run_grapheme_cer_wer_f1_*.py scripts and run
from the project root (E:\tamil-ocr-benchmark):

    python scripts\run_f3_confusion_extend.py

Reuses the SAME grapheme-cluster alignment + fixed detect_reorder() logic as the
2026-09-25 F1-reorder fix (copied verbatim from run_grapheme_cer_wer_f1_hw_words_tamil.py)
so confusion counts here are consistent with the corrected F1 numbers, and adds:

  1. NFC normalization of both ref and hyp before grapheme-clustering, ruling out the
     composed-vs-decomposed Unicode mismatch that produced the "identical-looking
     pair scored as a substitution" artifact in the original IndicSTR12 F3 run.
  2. Excluding any "sub"/"del" op that detect_reorder() flags as a reorder from the
     confusion-pair counts -- those belong to F1-reorder, not a misread confusion.
  3. Per-substitution/deletion/insertion ZWNJ (U+200C) flagging -- NOT auto-excluded,
     just flagged, since these looked like a rendering artifact rather than a real
     reading error.
  4. CATASTROPHIC-IMAGE HANDLING (added after the first run on real data, 2026-09-25):
     the first run showed a single runaway image can dominate an engine's entire
     top-N confusion list -- e.g. one Gemma output on synthetic_r_tamil had 38,343
     insertion ops against an 11-cluster reference (CER=3485.8) and alone accounted
     for 99.9% of Gemma's total insertions across all 100 images; a PaddleOCR-VL
     Tibetan-hallucination image on self_collected similarly supplied ~2,389 of that
     engine's top-3 pair counts. This is the same outlier sensitivity the project's
     CER/WER reporting already handles with "median + catastrophic-rate" instead of
     a plain mean -- F3's raw top-N-by-count table needed the same treatment, since
     unlike a mean, counts have no robustness to outliers built in at all.

     CATASTROPHIC_CER_THRESHOLD (default 5.0) is deliberately generous: real bad-but-
     genuine OCR performance on this project's data tops out well under this (e.g.
     Tesseract's near-total-dropout cases sit at CER=1.0, meaning the whole reference
     was deleted -- that's still <= 1x the reference length). A CER above 5 means the
     hypothesis is off by more than 5x the reference length, which only happens when
     an engine outputs something structurally different from a transcription (script
     hallucination, repeated/looping generation, garbage insertion) -- confirmed by
     hand-inspection of the two real examples above (CER 3485.8 and 34.1) plus a
     Surya Latin-garbage-insertion case at CER=6.5. Images at or above the threshold
     are EXCLUDED from the main confusion-pair table (so they can't silently dominate
     it) and instead written to a companion f3_catastrophic_images_<dataset>.csv, so
     nothing is dropped without a record -- inspect that file before assuming an
     engine's confusion pattern is "clean" for a dataset with a nonzero catastrophic
     count. Per-engine median CER (over ALL images, catastrophic ones included, since
     the median is inherently robust to them) and the catastrophic rate are printed
     to the console and written into both CSVs' summary columns.

Output per dataset:
  f3_confusion_taxonomy_<dataset>.csv       -- columns: dataset, engine, degradation_type,
    stratum_n_images, n_images_used, catastrophic_excluded, median_cer, rank, ref, hyp,
    count, flag. Top TOP_N pairs per (engine, degradation_type), built ONLY from
    non-catastrophic images (n_images_used = stratum_n_images - catastrophic_excluded).
  f3_catastrophic_images_<dataset>.csv      -- columns: dataset, engine, degradation_type,
    image, cer, sub, del, ins, n_ref_clusters. One row per excluded image, so every
    exclusion is auditable.

KNOWN LIMITATION carried over from the SDD's own risk register (thin/imbalanced
strata): self_collected_handwritten's degradation_type split is 43 clean / 1 blur
per the doc's final coverage table -- the "blur" stratum is a single image, so any
per-stratum count there is not a stable estimate regardless of the catastrophic-image
fix. The script still reports it (raw counts only, no rate) but flags any
degradation_type stratum with fewer than MIN_STRATUM_IMAGES images so you don't cite
it as if it were.
"""
import csv
import statistics
import unicodedata
from pathlib import Path

import regex

TOP_N = 15
MIN_STRATUM_IMAGES = 5  # below this, flag the stratum as too thin to cite on its own
CATASTROPHIC_CER_THRESHOLD = 5.0  # see docstring for why this value, not a smaller one
ZWNJ = "\u200c"

DATASETS = {
    "self_collected_handwritten": Path("data/raw/self_collected_handwritten"),
    "synthetic_r_tamil_sample": Path("data/raw/synthetic_r_tamil_sample"),
    # Added 2026-09-25: these two have no real degradation_type signal (source images
    # were never retained, confirmed via project-wide search), so strata_tags.tsv tags
    # every row "unclassified" -- a single 100-image stratum, not thin (>= MIN_STRATUM_IMAGES),
    # just undifferentiated by degradation type. Still worth running: F3's confusion-pair
    # taxonomy itself (which units get misread as what) doesn't require degradation
    # variety to be meaningful, only the per-degradation-type breakdown does.
    "hw_words_tamil_sample": Path("data/raw/hw_words_tamil_sample"),
    "synthetic_indicstr_tamil_sample": Path("data/raw/synthetic_indicstr_tamil_sample"),
}

# synthetic_indicstr_tamil_sample has no engine-output subfolders of its own -- its
# engine outputs live in the SHARED indicstr12_sample pool (same pattern already used by
# run_grapheme_cer_wer_f1_synthetic_indicstr_tamil.py). Lookups are keyed by THIS
# dataset's own ground-truth stems, so pointing the engine root at the pool only ever
# pulls in the relevant files.
ENGINE_ROOT_OVERRIDE = {
    "synthetic_indicstr_tamil_sample": Path("data/raw/indicstr12_sample"),
}

# The shared pool's engine-output files for synthetic_indicstr_tamil_sample are named
# "sit_<stem>.txt" (see run_grapheme_cer_wer_f1_synthetic_indicstr_tamil.py's
# load_ground_truth, which builds `stem = f"sit_{orig_stem}"` before looking anything
# up in the pool) -- ground_truth.tsv/strata_tags.tsv here still use the bare stem, so
# only the pool filename lookup needs the prefix, not the gt/strata dicts.
STEM_PREFIX_OVERRIDE = {
    "synthetic_indicstr_tamil_sample": "sit_",
}

# ground_truth.tsv / strata_tags.tsv for synthetic_indicstr_tamil_sample store bare
# numeric IDs with an embedded dot (e.g. "0_27.0_27497"), not a filename with a real
# extension -- unlike the other three datasets. Path(...).stem treats everything after
# the LAST dot as an extension and truncates ("0_27.0_27497" -> "0_27"), which silently
# corrupted both the gt dict keys and the strata lookup keys for this dataset (this is
# why matching stayed at 0 even after the sit_ prefix fix). Use the raw string for these.
RAW_STEM_DATASETS = {"synthetic_indicstr_tamil_sample"}

ENGINES = {
    "tesseract": "tesseract_output_v2",
    "surya": "surya_output_v2",
    "paddleocr_vl": "paddleocr_output_v2",
    "gemini": "gemini_output_v2",
    "gemma": "gemma_output_v2",
    "chandra": "chandra_output_v2",
    "easyocr": "easyocr_output",
}

PRE_BASE_MATRAS = {"\u0bc6", "\u0bc7", "\u0bc8"}  # E, EE, AI


# ---- alignment core, copied verbatim from the 2026-09-25-fixed hw_words_tamil scorer ----

def grapheme_clusters(text):
    return regex.findall(r"\X", text.strip())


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


def detect_reorder(ref_clusters, hyp_clusters, ops):
    reorder_positions = set()
    for op in ops:
        kind, ri, hi = op
        if kind not in ("sub", "del"):
            continue
        ref_cluster = ref_clusters[ri]
        if len(ref_cluster) < 2:
            continue
        base, matra = ref_cluster[0], ref_cluster[-1]
        if matra not in PRE_BASE_MATRAS:
            continue
        if hi is None:
            nearby = [o for o in ops if o[0] in ("ins", "sub") and o[2] is not None]
        else:
            nearby = [o for o in ops if o[0] in ("ins", "sub") and o[2] is not None and abs(o[2] - hi) <= 2]
        hyp_near_text = "".join(hyp_clusters[o[2]] for o in nearby)
        m_pos = hyp_near_text.find(matra)
        b_pos = hyp_near_text.find(base)
        if m_pos != -1 and b_pos != -1 and m_pos < b_pos:
            reorder_positions.add(ri)
    return reorder_positions


# ---- F3-specific: confusion pairs, degradation-type-conditioned, outlier-aware ----

def load_ground_truth(gt_path, dataset_name=None):
    gt = {}
    raw = dataset_name in RAW_STEM_DATASETS
    with open(gt_path, encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter="\t")
        for row in reader:
            if len(row) < 2:
                continue
            stem = row[0].strip() if raw else Path(row[0]).stem
            gt[stem] = row[1].strip()
    return gt


def load_strata(strata_path, dataset_name=None):
    """stem -> degradation_type, from strata_tags.tsv (header: filename, matra_present,
    conjunct_density, degradation_type, capture_source)."""
    tags = {}
    raw = dataset_name in RAW_STEM_DATASETS
    with open(strata_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            stem = row["filename"].strip() if raw else Path(row["filename"]).stem
            tags[stem] = row.get("degradation_type", "unclassified")
    return tags


def confusion_flag(ref_piece, hyp_piece):
    if ZWNJ in ref_piece or ZWNJ in hyp_piece:
        return "zwnj_artifact"
    return ""


def score_image(ref_text, hyp_text):
    """Aligns ref/hyp (NFC-normalized) and returns everything downstream needs:
    cer, the confusion pairs (reorder-excluded, ZWNJ-flagged), and the raw edit
    counts for the catastrophic-images audit file."""
    ref_text = unicodedata.normalize("NFC", ref_text)
    hyp_text = unicodedata.normalize("NFC", hyp_text)
    ref_clusters = grapheme_clusters(ref_text)
    hyp_clusters = grapheme_clusters(hyp_text)
    ops = levenshtein_ops(ref_clusters, hyp_clusters)
    reorder_set = detect_reorder(ref_clusters, hyp_clusters, ops)

    s = sum(1 for op in ops if op[0] == "sub")
    d = sum(1 for op in ops if op[0] == "del")
    ins = sum(1 for op in ops if op[0] == "ins")
    n = len(ref_clusters)
    cer = (s + d + ins) / n if n else 0.0

    pairs = []
    for kind, ri, hi in ops:
        if kind == "match":
            continue
        if kind in ("sub", "del") and ri in reorder_set:
            continue  # belongs to F1-reorder, not a misread confusion
        if kind == "sub":
            pairs.append((ref_clusters[ri], hyp_clusters[hi], confusion_flag(ref_clusters[ri], hyp_clusters[hi])))
        elif kind == "del":
            pairs.append((ref_clusters[ri], ".", confusion_flag(ref_clusters[ri], "")))
        elif kind == "ins":
            pairs.append((".", hyp_clusters[hi], confusion_flag("", hyp_clusters[hi])))

    return {"cer": cer, "sub": s, "del": d, "ins": ins, "n_ref_clusters": n, "pairs": pairs}


def main():
    for dataset_name, dataset_dir in DATASETS.items():
        gt_path = dataset_dir / "ground_truth.tsv"
        strata_path = dataset_dir / "strata_tags.tsv"
        if not gt_path.exists():
            print(f"{dataset_name}: {gt_path} not found, skipping", flush=True)
            continue
        if not strata_path.exists():
            print(f"{dataset_name}: {strata_path} not found, skipping", flush=True)
            continue

        gt = load_ground_truth(gt_path, dataset_name)
        strata = load_strata(strata_path, dataset_name)
        print(f"\n=== {dataset_name}: {len(gt)} ground-truth entries, {len(strata)} strata tags ===", flush=True)

        stratum_sizes = {}
        for stem in gt:
            dt = strata.get(stem, "unclassified")
            stratum_sizes[dt] = stratum_sizes.get(dt, 0) + 1
        for dt, n in sorted(stratum_sizes.items(), key=lambda x: -x[1]):
            thin = "  <-- THIN, do not cite as a stable per-stratum estimate" if n < MIN_STRATUM_IMAGES else ""
            print(f"  degradation_type={dt}: {n} images{thin}", flush=True)

        counts = {}
        catastrophic_n = {}
        engine_cers = {}
        catastrophic_rows = []

        engine_root = ENGINE_ROOT_OVERRIDE.get(dataset_name, dataset_dir)
        pool_prefix = STEM_PREFIX_OVERRIDE.get(dataset_name, "")
        for engine, dirname in ENGINES.items():
            out_dir = engine_root / dirname
            if not out_dir.exists():
                continue
            matched = 0
            engine_cers.setdefault(engine, [])
            for stem, ref_text in gt.items():
                txt_path = out_dir / f"{pool_prefix}{stem}.txt"
                if not txt_path.exists():
                    continue
                hyp_text = txt_path.read_text(encoding="utf-8-sig").strip()
                dt = strata.get(stem, "unclassified")
                result = score_image(ref_text, hyp_text)
                matched += 1
                engine_cers[engine].append(result["cer"])

                key = (engine, dt)
                if result["cer"] >= CATASTROPHIC_CER_THRESHOLD:
                    catastrophic_n[key] = catastrophic_n.get(key, 0) + 1
                    catastrophic_rows.append({
                        "dataset": dataset_name,
                        "engine": engine,
                        "degradation_type": dt,
                        "image": stem,
                        "cer": round(result["cer"], 4),
                        "sub": result["sub"],
                        "del": result["del"],
                        "ins": result["ins"],
                        "n_ref_clusters": result["n_ref_clusters"],
                    })
                    continue

                counts.setdefault(key, {})
                for ref_piece, hyp_piece, flag in result["pairs"]:
                    pair_key = (ref_piece, hyp_piece, flag)
                    counts[key][pair_key] = counts[key].get(pair_key, 0) + 1

            cat = sum(v for k, v in catastrophic_n.items() if k[0] == engine)
            med = round(statistics.median(engine_cers[engine]), 4) if engine_cers[engine] else 0.0
            rate = f"{100 * cat / matched:.1f}%" if matched else "n/a"
            print(f"  {engine}: {matched} images scored, median CER={med}, "
                  f"{cat} catastrophic (CER>={CATASTROPHIC_CER_THRESHOLD}, {rate}) excluded from confusion table",
                  flush=True)

        rows = []
        for (engine, dt), pair_counts in counts.items():
            n_images_stratum = stratum_sizes.get(dt, 0)
            n_catastrophic = catastrophic_n.get((engine, dt), 0)
            n_images_used = sum(1 for stem in gt if strata.get(stem, "unclassified") == dt
                                 and (engine_root / ENGINES[engine] / f"{pool_prefix}{stem}.txt").exists()) - n_catastrophic
            median_cer = round(statistics.median(engine_cers.get(engine, [0.0])), 4) if engine_cers.get(engine) else 0.0
            ranked = sorted(pair_counts.items(), key=lambda x: -x[1])[:TOP_N]
            for rank, ((ref_piece, hyp_piece, flag), count) in enumerate(ranked, start=1):
                rows.append({
                    "dataset": dataset_name,
                    "engine": engine,
                    "degradation_type": dt,
                    "stratum_n_images": n_images_stratum,
                    "n_images_used": n_images_used,
                    "catastrophic_excluded": n_catastrophic,
                    "median_cer": median_cer,
                    "rank": rank,
                    "ref": ref_piece,
                    "hyp": hyp_piece,
                    "count": count,
                    "flag": flag,
                })

        if rows:
            out_csv = dataset_dir / f"f3_confusion_taxonomy_{dataset_name}.csv"
            with open(out_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
            print(f"  Wrote {len(rows)} rows to {out_csv}", flush=True)
        else:
            print(f"  No confusion pairs collected for {dataset_name} (no engine outputs found?)", flush=True)

        if catastrophic_rows:
            cat_csv = dataset_dir / f"f3_catastrophic_images_{dataset_name}.csv"
            with open(cat_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(catastrophic_rows[0].keys()))
                writer.writeheader()
                writer.writerows(catastrophic_rows)
            print(f"  Wrote {len(catastrophic_rows)} excluded catastrophic images to {cat_csv}", flush=True)


if __name__ == "__main__":
    main()
