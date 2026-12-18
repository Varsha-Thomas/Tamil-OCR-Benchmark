#!/usr/bin/env python3
"""
Tamil OCR Bench — local CLI

Run YOUR OWN local model file against the public 30-image Tamil OCR eval set
and get the same grapheme-aware CER/WER/catastrophic-rate scores shown on the
leaderboard — without uploading any code anywhere. This talks to the public
site only to download the (public, already-released) eval images and ground
truth; your model and its weights never leave your machine.

NOTE: scores from this CLI are for your own testing/iteration. To get your
model onto the public leaderboard, wrap it as an HTTP endpoint and use the
"Submit a Model" page on the site instead — only server-verified API runs are
accepted onto the public leaderboard, so a locally self-reported score can't
be gamed.

Usage:
    python benchmark_cli.py --model-file my_model.py --base-url https://your-deployment.vercel.app

Your model file must define:
    def recognize(image_path: str) -> str:
        ...  # return the predicted Tamil text for the image at image_path

See examples/sample_model.py for a fill-in-the-blank template.

Scores CER, WER, the reorder/misread-decomposed F1, catastrophic rate, AND
the akshara-level ASIS/DAEP breakdown — the project's full metric set, not
just CER. ASIS/DAEP needs one extra package for true Unicode grapheme-cluster
segmentation: pip install regex (CER/WER/F1 alone are stdlib-only; without
`regex` installed, ASIS/DAEP is skipped with a warning rather than crashing).
"""

import argparse
import importlib.util
import json
import re
import statistics
import sys
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# Text normalization (mirrors lib/metrics.ts on the site, so scores match)
# ---------------------------------------------------------------------------

ZW_CHARS = re.compile(r"[​‌‍﻿]")
HTML_TAG = re.compile(r"<[^>]+>")
MD_BULLET = re.compile(r"^[ \t]*[-*•][ \t]+", re.MULTILINE)
MD_LIST_NUM = re.compile(r"^[ \t]*\d+[.)][ \t]+", re.MULTILINE)
MD_EMPHASIS = re.compile(r"[*_`~]+")
INDIC_DANDA = re.compile(r"[।॥]")
MULTI_SPACE = re.compile(r"[ \t]+")
MULTI_NEWLINE = re.compile(r"\n{2,}")
LONG_RUN = re.compile(r"(.)\1{4,}")
FILLER_RUN = re.compile(r"([.\-_=~])\1{3,}")


def collapse_long_char_runs(text: str, max_repeats: int = 4) -> str:
    return LONG_RUN.sub(lambda m: m.group(1) * max_repeats, text)


def strip_filler_char_runs(text: str) -> str:
    return FILLER_RUN.sub("", text)


def normalize_text(raw: str) -> str:
    t = raw or ""
    t = HTML_TAG.sub(" ", t)
    t = ZW_CHARS.sub("", t)
    t = MD_BULLET.sub("", t)
    t = MD_LIST_NUM.sub("", t)
    t = MD_EMPHASIS.sub("", t)
    t = t.replace("‘", "'").replace("’", "'")
    t = t.replace("“", '"').replace("”", '"')
    t = INDIC_DANDA.sub(".", t)
    t = re.sub(r"\s*([.,])\s*", r"\1 ", t)
    t = collapse_long_char_runs(t)
    t = strip_filler_char_runs(t)
    t = MULTI_NEWLINE.sub("\n", t)
    t = MULTI_SPACE.sub(" ", t)
    return t.strip()


# ---------------------------------------------------------------------------
# Catastrophic / loop detection
# ---------------------------------------------------------------------------

def detect_tail_word_loop(text: str, min_repeats: int = 4) -> bool:
    words = text.split()
    if len(words) < min_repeats * 2:
        return False
    for wlen in range(1, 5):
        need = wlen * min_repeats
        if len(words) < need:
            continue
        tail = words[-need:]
        unit = tail[:wlen]
        if all(tail[i * wlen:(i + 1) * wlen] == unit for i in range(min_repeats)) and unit:
            return True
    return False


def detect_tail_char_loop(text: str, min_repeats: int = 8) -> bool:
    s = re.sub(r"\s+", "", text)
    for clen in range(1, 4):
        need = clen * min_repeats
        if len(s) < need:
            continue
        tail = s[-need:]
        unit = tail[:clen]
        if all(tail[i * clen:(i + 1) * clen] == unit for i in range(min_repeats)):
            return True
    return False


def detect_tail_block_loop(text: str, min_repeats: int = 3) -> bool:
    blocks = [b for b in text.split("\n") if b.strip()]
    if len(blocks) < min_repeats:
        return False
    tail = blocks[-min_repeats:]
    unit = tail[0].strip()
    if len(unit) < 3:
        return False
    return all(b.strip() == unit for b in tail)


def detect_length_explosion(hyp: str, ref: str, multiple: int = 6) -> bool:
    if len(ref) < 3:
        return False
    return len(hyp) > len(ref) * multiple and len(hyp) > 40


def detect_catastrophic(hyp: str, ref: str) -> bool:
    return (
        detect_tail_word_loop(hyp)
        or detect_tail_char_loop(hyp)
        or detect_tail_block_loop(hyp)
        or detect_length_explosion(hyp, ref)
    )


# ---------------------------------------------------------------------------
# Grapheme clustering (Tamil-aware) + edit distance
# ---------------------------------------------------------------------------

TAMIL_COMBINING = set("ஂஃ") | set(chr(c) for c in range(0x0BBE, 0x0BCE)) | {"ௗ", "‌", "‍"}


def to_grapheme_clusters(text: str):
    clusters = []
    chars = list(text)
    i = 0
    while i < len(chars):
        cluster = chars[i]
        i += 1
        while i < len(chars) and chars[i] in TAMIL_COMBINING:
            cluster += chars[i]
            i += 1
        clusters.append(cluster)
    return clusters


def levenshtein(a, b) -> int:
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        curr = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[m]


def align_with_ops(hyp, ref):
    """Same DP as levenshtein() but keeps backpointers, so substitutions can be
    recovered and classified as reorder vs. misread (mirrors lib/metrics.ts)."""
    n, m = len(hyp), len(ref)
    dist = [[0] * (m + 1) for _ in range(n + 1)]
    back = [[0] * (m + 1) for _ in range(n + 1)]  # 0=match 1=sub 2=del 3=ins
    for i in range(n + 1):
        dist[i][0] = i
        back[i][0] = 3
    for j in range(m + 1):
        dist[0][j] = j
        back[0][j] = 2
    back[0][0] = -1

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if hyp[i - 1] == ref[j - 1]:
                dist[i][j] = dist[i - 1][j - 1]
                back[i][j] = 0
                continue
            sub_cost = dist[i - 1][j - 1] + 1
            del_cost = dist[i][j - 1] + 1
            ins_cost = dist[i - 1][j] + 1
            best = min(sub_cost, del_cost, ins_cost)
            dist[i][j] = best
            back[i][j] = 1 if best == sub_cost else (2 if best == del_cost else 3)

    ops = []
    i, j = n, m
    while i > 0 or j > 0:
        move = back[i][j] if (i > 0 and j > 0) else (2 if i == 0 else 3)
        if move == 0:
            ops.append(("match", hyp[i - 1], ref[j - 1]))
            i -= 1
            j -= 1
        elif move == 1:
            ops.append(("sub", hyp[i - 1], ref[j - 1]))
            i -= 1
            j -= 1
        elif move == 2:
            ops.append(("del", None, ref[j - 1]))
            j -= 1
        else:
            ops.append(("ins", hyp[i - 1], None))
            i -= 1
    ops.reverse()
    return ops


def split_base_matra(cluster: str):
    chars = list(cluster)
    if not chars:
        return "", ""
    return chars[0], "".join(chars[1:])


def classify_sub(hyp: str, ref: str) -> str:
    hb, hm = split_base_matra(hyp)
    rb, rm = split_base_matra(ref)
    return "reorder" if (hb == rb and hm != rm) else "misread"


def breakdown_edits(hyp_g, ref_g):
    """Mirrors the project's grapheme_cer_wer_f1_results schema: deletions and
    insertions always count as 'misread'; substitutions split into reorder vs.
    misread by classify_sub()."""
    ops = align_with_ops(hyp_g, ref_g)
    sub = del_ = ins = reorder_count = misread_count = 0
    for kind, h, r in ops:
        if kind == "sub":
            sub += 1
            if classify_sub(h, r) == "reorder":
                reorder_count += 1
            else:
                misread_count += 1
        elif kind == "del":
            del_ += 1
            misread_count += 1
        elif kind == "ins":
            ins += 1
            misread_count += 1
    return sub, del_, ins, reorder_count, misread_count


def equalize_space_only_issues(hyp: str, ref: str):
    strip_ws = lambda s: re.sub(r"\s+", "", s)
    if strip_ws(hyp) == strip_ws(ref):
        collapsed = strip_ws(ref)
        return collapsed, collapsed
    return hyp, ref


def score_one(hyp_raw: str, ref_raw: str, catastrophic_threshold: float = 5.0):
    hyp_norm = normalize_text(hyp_raw)
    ref_norm = normalize_text(ref_raw)
    catastrophic_flag = detect_catastrophic(hyp_norm, ref_norm)

    hyp, ref = equalize_space_only_issues(hyp_norm, ref_norm)

    ref_g = to_grapheme_clusters(ref)
    hyp_g = to_grapheme_clusters(hyp)
    sub, del_, ins, reorder_count, misread_count = breakdown_edits(hyp_g, ref_g)
    n_clusters = len(ref_g)
    if n_clusters:
        cer = (sub + del_ + ins) / n_clusters
        f1_reorder = reorder_count / n_clusters
        f1_misread = misread_count / n_clusters
    else:
        cer = 1.0 if hyp_g else 0.0
        f1_reorder = 0.0
        f1_misread = 1.0 if hyp_g else 0.0

    ref_w = ref.split()
    hyp_w = hyp.split()
    wer_dist = levenshtein(hyp_w, ref_w)
    if ref_w:
        wer = wer_dist / len(ref_w)
    else:
        wer = 1.0 if hyp_w else 0.0

    catastrophic = catastrophic_flag or cer >= catastrophic_threshold
    return {
        "cer": cer,
        "wer": wer,
        "f1_reorder": f1_reorder,
        "f1_misread": f1_misread,
        "n_clusters": n_clusters,
        "sub": sub,
        "del": del_,
        "ins": ins,
        "reorder_count": reorder_count,
        "misread_count": misread_count,
        "catastrophic": catastrophic,
    }


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def load_model(model_file: str):
    spec = importlib.util.spec_from_file_location("user_model", model_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "recognize"):
        sys.exit(f"ERROR: {model_file} must define a recognize(image_path) -> str function.")
    return mod.recognize


# ---------------------------------------------------------------------------
# ASIS / DAEP (akshara-level structural integrity + error decomposition)
# Ported directly from the project's own run_asis_daep_v2.py (the classifier
# actually used for the paper's final numbers). Needs the third-party `regex`
# module for a true UAX#29 \X grapheme-cluster match (stdlib `re` can't do
# this) -- install with: pip install regex
# ---------------------------------------------------------------------------

try:
    import regex as _regex
except ImportError:
    _regex = None

_AD_VIRAMA = "்"
_AD_MATRA_CODEPOINTS = {
    "ா", "ி", "ீ", "ு", "ூ",
    "ெ", "ே", "ை", "ொ", "ோ", "ௌ", "ௗ",
}
_AD_NON_WORD_RE = _regex.compile(r"[\s\p{P}]+") if _regex else None
_AD_TAMIL_BLOCK = range(0x0B80, 0x0C00)


def _ad_strip_format_chars(text):
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def _ad_graphemes(text):
    return _regex.findall(r"\X", text) if text else []


def akshara_segments(raw_text: str):
    text = unicodedata.normalize("NFC", _ad_strip_format_chars(raw_text))
    aksharas = []
    for word in _AD_NON_WORD_RE.split(text):
        if not word:
            continue
        clusters = _ad_graphemes(word)
        buffer = []
        for cl in clusters:
            buffer.append(cl)
            if cl and cl[-1] == _AD_VIRAMA:
                continue
            aksharas.append("".join(buffer))
            buffer = []
        if buffer:
            aksharas.append("".join(buffer))
    return aksharas


def split_akshara_components(akshara: str):
    i = len(akshara)
    while i > 0 and akshara[i - 1] in _AD_MATRA_CODEPOINTS:
        i -= 1
    return akshara[:i], akshara[i:]


def _ad_is_tamil_char(ch):
    return ord(ch) in _AD_TAMIL_BLOCK


def _ad_has_any_tamil_char(text):
    return any(_ad_is_tamil_char(ch) for ch in text)


def classify_akshara_sub(ref_akshara: str, hyp_akshara: str) -> str:
    if ref_akshara != hyp_akshara and Counter(ref_akshara) == Counter(hyp_akshara):
        return "attach"
    if ref_akshara == hyp_akshara + _AD_VIRAMA or hyp_akshara == ref_akshara + _AD_VIRAMA:
        return "matra"
    r_base, r_matra = split_akshara_components(ref_akshara)
    h_base, h_matra = split_akshara_components(hyp_akshara)
    base_diff = r_base != h_base
    matra_diff = r_matra != h_matra
    if base_diff and matra_diff:
        return "compound"
    if base_diff:
        if not _ad_has_any_tamil_char(h_base):
            return "compound"
        if len(_ad_graphemes(r_base)) != len(_ad_graphemes(h_base)):
            return "compound"
        return "base"
    if matra_diff:
        return "matra"
    return "compound"


def score_asis_daep(ref_text: str, hyp_text: str):
    ref_a = akshara_segments(ref_text)
    hyp_a = akshara_segments(hyp_text)
    ops = levenshtein_ops_detailed(ref_a, hyp_a)
    a_total = len(ref_a)
    a_intact = 0
    categories = Counter()
    for kind, ri, hi in ops:
        if kind == "match":
            a_intact += 1
        elif kind == "sub":
            categories[classify_akshara_sub(ref_a[ri], hyp_a[hi])] += 1
        elif kind == "del":
            categories["compound"] += 1
    asis = a_intact / a_total if a_total else 1.0
    return {
        "a_total": a_total,
        "a_intact": a_intact,
        "asis": asis,
        "daep_base": categories.get("base", 0),
        "daep_matra": categories.get("matra", 0),
        "daep_attach": categories.get("attach", 0),
        "daep_compound": categories.get("compound", 0),
    }


def levenshtein_ops_detailed(ref, hyp):
    """Generic min-edit-distance alignment (ref vs hyp) with traceback, returning
    (kind, ref_index, hyp_index) tuples -- mirrors run_asis_daep.py exactly."""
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


def fetch_json(url: str):
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download(url: str, dest: Path):
    with urllib.request.urlopen(url, timeout=30) as resp, open(dest, "wb") as f:
        f.write(resp.read())


def main():
    ap = argparse.ArgumentParser(description="Score a local Tamil OCR model against the public eval set.")
    ap.add_argument("--model-file", required=True, help="Path to your .py file defining recognize(image_path).")
    ap.add_argument("--base-url", required=True, help="The deployed site's base URL, e.g. https://your-app.vercel.app")
    ap.add_argument("--cache-dir", default=".tamil_ocr_bench_cache", help="Where to cache downloaded eval images.")
    ap.add_argument("--output", default="results.tsv", help="Where to write the per-image TSV summary.")
    args = ap.parse_args()

    recognize = load_model(args.model_file)

    print(f"Fetching eval manifest from {args.base_url} ...")
    manifest = fetch_json(args.base_url.rstrip("/") + "/api/dataset")["items"]

    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(exist_ok=True)

    rows = []
    for i, item in enumerate(manifest, 1):
        img_path = cache_dir / Path(item["image_url"]).name
        if not img_path.exists():
            download(args.base_url.rstrip("/") + item["image_url"], img_path)
        try:
            pred = recognize(str(img_path))
        except Exception as e:  # noqa: BLE001 - surface any model error as empty prediction
            print(f"  [{i}/{len(manifest)}] {item['id']}: recognize() raised {e!r}", file=sys.stderr)
            pred = ""
        score = score_one(pred, item["ground_truth"])
        ad = score_asis_daep(item["ground_truth"], pred) if (_regex and not score["catastrophic"]) else None
        rows.append({"id": item["id"], "dataset": item["dataset"], **score, "asis_daep": ad, "prediction": pred})
        ad_str = f"ASIS={ad['asis']:.2f}" if ad else "ASIS=n/a"
        print(
            f"  [{i}/{len(manifest)}] {item['id']}: CER={score['cer']:.3f} WER={score['wer']:.3f} "
            f"reorder={score['f1_reorder']:.3f} misread={score['f1_misread']:.3f} {ad_str}"
        )

    if not _regex:
        print(
            "\nNOTE: the 'regex' package isn't installed, so ASIS/DAEP (akshara-level)\n"
            "scores were skipped. Install it for the full metric set: pip install regex\n",
            file=sys.stderr,
        )

    cers = [r["cer"] for r in rows]
    wers = [r["wer"] for r in rows]
    f1_reorders = [r["f1_reorder"] for r in rows]
    f1_misreads = [r["f1_misread"] for r in rows]
    catastrophic_rate = sum(1 for r in rows if r["catastrophic"]) / len(rows)

    ad_rows = [r["asis_daep"] for r in rows if r["asis_daep"] is not None]
    total_a = sum(r["a_total"] for r in ad_rows)
    total_intact = sum(r["a_intact"] for r in ad_rows)
    total_base = sum(r["daep_base"] for r in ad_rows)
    total_matra = sum(r["daep_matra"] for r in ad_rows)
    total_attach = sum(r["daep_attach"] for r in ad_rows)
    total_compound = sum(r["daep_compound"] for r in ad_rows)
    micro_asis = (total_intact / total_a) if total_a else 1.0
    micro_daep_base = (total_base / total_a) if total_a else 0.0
    micro_daep_matra = (total_matra / total_a) if total_a else 0.0
    micro_daep_attach = (total_attach / total_a) if total_a else 0.0
    micro_daep_compound = (total_compound / total_a) if total_a else 0.0

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(
            "id\tdataset\tcer\twer\tf1_reorder\tf1_misread\tsub\tdel\tins\tasis\t"
            "daep_base\tdaep_matra\tdaep_attach\tdaep_compound\tcatastrophic\tprediction\n"
        )
        for r in rows:
            ad = r["asis_daep"]
            ad_fields = (
                f"{ad['asis']:.4f}\t{ad['daep_base']}\t{ad['daep_matra']}\t{ad['daep_attach']}\t{ad['daep_compound']}"
                if ad else "\t\t\t\t"
            )
            f.write(
                f"{r['id']}\t{r['dataset']}\t{r['cer']:.4f}\t{r['wer']:.4f}\t{r['f1_reorder']:.4f}\t"
                f"{r['f1_misread']:.4f}\t{r['sub']}\t{r['del']}\t{r['ins']}\t{ad_fields}\t"
                f"{r['catastrophic']}\t{r['prediction']}\n"
            )

    print()
    print(f"Median CER:          {statistics.median(cers):.4f}")
    print(f"Median WER:          {statistics.median(wers):.4f}")
    print(f"Median F1 (reorder): {statistics.median(f1_reorders):.4f}")
    print(f"Median F1 (misread): {statistics.median(f1_misreads):.4f}")
    print(f"Catastrophic rate:   {catastrophic_rate * 100:.1f}%")
    if ad_rows:
        print(f"ASIS (micro):        {micro_asis * 100:.1f}%")
        print(
            f"DAEP (micro):        base={micro_daep_base*100:.1f}% matra={micro_daep_matra*100:.1f}% "
            f"attach={micro_daep_attach*100:.1f}% compound={micro_daep_compound*100:.1f}%"
        )
    print(f"n:                   {len(rows)}")
    print(f"Per-image results written to {args.output}")
    print()
    print("To get this model onto the public leaderboard, expose it as an HTTP endpoint")
    print("and submit it from the site's \"Submit a Model\" page — only server-verified")
    print("API runs are accepted onto the leaderboard.")


if __name__ == "__main__":
    main()
