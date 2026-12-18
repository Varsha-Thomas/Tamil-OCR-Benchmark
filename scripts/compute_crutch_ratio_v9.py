"""
Crutch Ratio v9 (= v8 visual axis + external-frequency plausibility; v7 text below is historical): same two-axis (visual similarity x linguistic plausibility) taxonomy
as v3-v6, with the VISUAL-SIMILARITY axis broadened using published, evidence-based
Tamil OCR confusion pairs, instead of another round of plausibility-side tuning.

WHY: v6 fixed the matra-swap false positives cleanly (0/4 human disagreement resolved)
but that fix emptied the misreading quadrant completely (0 across every engine and
dataset) -- because every misreading case v3-v5 had ever found turned out to be a
matra swap. Digging into why: the visual-similarity axis only ever fires for three
narrow cases -- matra swap, "attach" (same components reordered), or one of 8
hand-picked CONFUSABLE_BASE_GROUPS pairs -- and all three are, by construction, built
from Tamil's most common consonants and vowel signs. In a corpus this small (~192
distinct types), anything built from common letters is almost guaranteed to also
clear a frequency threshold, so "visually similar AND rare" (misreading's definition)
had nowhere left to be populated from. That's a real property of the axis being too
NARROW, not the plausibility side being miscalibrated (which is now validated at
kappa=0.51 on unseen data, see v5).

v7 FIX: broadens CONFUSABLE_BASE_GROUPS with three additional pairs, each backed by
published Tamil OCR/handwriting-recognition research (found via literature search,
2026-09-26), not hand-guessed the way the original 8 were:

  - க / ச   (KA vs CA) -- reported as a confused pair from actual classifier
    confusion-matrix analysis in "Resolving ambiguities in confused online Tamil
    characters with post processing algorithms" (Academia.edu).
  - ஏ / ர   (independent vowel E vs consonant RA) -- same source; a genuine
    cross-category (vowel/consonant) visual confusion, which the original list never
    considered since it only ever paired vowels with vowels and consonants with
    consonants.
  - ஐ / ஜ   (independent vowel AI vs the borrowed consonant JA) -- corroborated by
    TWO independent sources: the paper above, AND Ramachandran et al.'s CNN
    benchmarking study of offline handwritten Tamil recognition (ScienceDirect,
    S1319157819303295), which separately reports class 8 (ஐ) and class 32 (ஜ) as
    visually similar and frequently confused.

This gives the visual axis a chance to catch genuine shape-confusions the original
curated list missed -- including, for the first time, a vowel/consonant pair (ஏ/ர),
which is exactly the kind of confusion a hand-picked "consonants that look like other
consonants" list would never think to include. Everything else (matra-swap rule from
v6, frequency threshold=4 for attach/confusable_base_pair, QUADRANT mapping,
thin-sample guard, summary/report logic) is UNCHANGED.

Run from the project root (E:\\tamil-ocr-benchmark) after run_f3_confusion_extend.py
has produced f3_confusion_taxonomy_<dataset>.csv for all four datasets (same
prerequisite as v3-v6 -- this script does not re-derive that):

    python scripts\\compute_crutch_ratio_v7.py

v7 writes to DIFFERENT filenames than v1-v6 so every earlier run's output CSV stays
on disk unchanged for comparison/audit -- nothing is overwritten.

Output per dataset:
  f3_crutch_classified_v9_<dataset>.csv  -- same shape as v3-v6's, from v7's axis.
Output once, combined:
  crutch_ratio_summary_v9.csv  -- same shape as v3-v6's crutch_ratio_summary_*.csv.
"""
import csv
import unicodedata
from collections import Counter
from pathlib import Path

import regex

# v5's calibrated threshold, used for the "attach" and "confusable_base_pair" visual-
# similarity bases (matra is rule-based since v6 -- see module docstring).
CALIBRATED_THRESHOLD = 4  # v7 value, kept only for reference (own-corpus counts; superseded)
# v9: plausibility = how common the hypothesis unit is in ordinary Tamil text, measured
# on an EXTERNAL corpus (tamil_grapheme_freq_ebooks.tsv, 18.8M grapheme clusters from 275
# FreeTamilEBooks books), not on the benchmark's own ~270 ground-truth unit types.
# Stable plateau on the 120 dev pairs: any threshold from 1 to 100 per million gives the
# same labels; 20 ppm is the mid-plateau value.
EXT_FREQ_TSV = "tamil_grapheme_freq_ebooks.tsv"
PPM_THRESHOLD = 20.0

DATASETS = {
    "self_collected_handwritten": Path("data/raw/self_collected_handwritten"),
    "synthetic_r_tamil_sample": Path("data/raw/synthetic_r_tamil_sample"),
    "hw_words_tamil_sample": Path("data/raw/hw_words_tamil_sample"),
    "synthetic_indicstr_tamil_sample": Path("data/raw/synthetic_indicstr_tamil_sample"),
}

# ---- verbatim from run_f3_confusion_extend.py: same segmentation the F3 pairs use ----

def grapheme_clusters(text):
    return regex.findall(r"\X", text.strip())


# ---- verbatim from run_asis_daep.py: visual-similarity proxy via base/matra split ----

MATRA_CODEPOINTS = {
    "\u0bbe", "\u0bbf", "\u0bc0", "\u0bc1", "\u0bc2",
    "\u0bc6", "\u0bc7", "\u0bc8", "\u0bca", "\u0bcb", "\u0bcc", "\u0bd7",
}


def split_components(akshara):
    i = len(akshara)
    while i > 0 and akshara[i - 1] in MATRA_CODEPOINTS:
        i -= 1
    return akshara[:i], akshara[i:]


INVISIBLE = {"\u200c", "\u200d"}  # ZWNJ / ZWJ: render as nothing, not a script change


def strip_invisible(text):
    return "".join(ch for ch in text if ch not in INVISIBLE)


def classify(ref_piece, hyp_piece):
    if ref_piece != hyp_piece and Counter(ref_piece) == Counter(hyp_piece):
        return "attach"
    r_base, r_matra = split_components(ref_piece)
    h_base, h_matra = split_components(hyp_piece)
    base_diff = r_base != h_base
    matra_diff = r_matra != h_matra
    if base_diff and matra_diff:
        return "compound"
    if base_diff:
        return "base"
    if matra_diff:
        return "matra"
    return "compound"  # shouldn't happen if ref_piece != hyp_piece, but stay exhaustive


# v2's original 8 (hand-picked, "commonly cited" -- unchanged) plus v7's 3 new,
# LITERATURE-SOURCED pairs (see module docstring for citations).
CONFUSABLE_BASE_GROUPS = [
    {"ள", "ன"},   # retroflex LA vs alveolar NA -- near-identical loop shape
    {"ற", "ர"},   # hard RA vs soft RA -- differ by one small loop
    {"ந", "ம"},   # dental NA vs MA -- similar curved strokes
    {"ட", "ண"},   # hard retroflex TA vs retroflex NA
    {"ல", "ள"},   # dental LA vs retroflex LA
    {"உ", "ஊ"},   # independent vowel short U vs long U
    {"ஒ", "ஓ"},   # independent vowel short O vs long O
    {"எ", "ஏ"},   # independent vowel short E vs long E
    # v7 additions, from published confusion-matrix analysis (see module docstring):
    {"க", "ச"},   # KA vs CA -- Resolving ambiguities in confused online Tamil characters
    {"ஏ", "ர"},   # vowel E vs consonant RA -- same source; a cross vowel/consonant confusion
    {"ஐ", "ஜ"},   # vowel AI vs consonant JA -- corroborated by two independent sources
    # v8 additions: marked DEV-DERIVED (suggested by annotator answers on the 120 dev pairs);
    # must be validated on a held-out round before being cited as independent evidence.
    {"ன", "ண"},   # alveolar NA vs retroflex NA
    {"த", "ந"},   # TA vs dental NA
]
VIRAMA = "்"


def strip_virama(base):
    return base[:-1] if base.endswith(VIRAMA) else base


def confusable_base_pair(r_base, h_base):
    rb, hb = strip_virama(r_base), strip_virama(h_base)
    if rb == hb:
        return False
    return any(rb in group and hb in group for group in CONFUSABLE_BASE_GROUPS)


def visual_similarity(ref_piece, hyp_piece):
    """Returns (axis_visual, visual_basis)."""
    cat = classify(ref_piece, hyp_piece)
    if cat in ("matra", "attach"):
        return "high", cat
    r_base, _ = split_components(ref_piece)
    h_base, _ = split_components(hyp_piece)
    if confusable_base_pair(r_base, h_base):
        return "high", "confusable_base_pair"
    # v8: same consonant core, differing only by pulli (virama) and/or vowel sign
    # (e.g. ல -> ல், ம் -> ம, பி -> ப்): annotators judged these visually similar.
    if strip_virama(r_base) == strip_virama(h_base):
        return "high", "same_base_variant"
    return "low", cat


def hyp_script(hyp_piece):
    if not hyp_piece:
        return "non_tamil"
    return "tamil" if all(0x0B80 <= ord(ch) <= 0x0BFF for ch in hyp_piece) else "non_tamil"


# ---- pooled akshara-frequency table (linguistic-plausibility axis, non-matra cases) ----

# External Tamil grapheme frequencies (parts per million), embedded so the script is
# self-contained. Source: 275 FreeTamilEBooks .txt files (github.com/psankar/korkai),
# Tamil-only text, zero-width characters removed; 18,799,328 grapheme clusters, 459 types.
EXT_PPM = {'க': 46126.28, 'ம்': 37029.99, 'ன்': 35210.30, 'க்': 29826.81, 'த': 27103.31, 'ல்': 26309.50, 'து': 26291.21, 'த்': 24380.29, 'வ': 24093.41, 'ப': 22116.59, 'ர்': 21092.83, 'ரு': 20078.96, 'அ': 19795.92, 'ப்': 18816.15, 'தி': 17884.95, 'கு': 17409.45, 'ந்': 16963.11, 'இ': 16347.98, 'டு': 15490.07, 'எ': 15336.19, 'ட்': 15120.22, 'ள்': 14506.16, 'ய': 14128.80, 'ட': 13984.22, 'வி': 12008.73, 'டி': 11981.55, 'ன': 11489.08, 'கி': 11321.04, 'ம': 11088.16, 'ண்': 11055.40, 'ர': 10950.34, 'ங்': 10940.18, 'ற்': 9230.92, 'தா': 8986.54, 'று': 8872.71, 'ல': 8548.87, 'ற': 8427.91, 'ரி': 7778.95, 'மா': 7704.85, 'உ': 7484.79, 'கா': 7250.26, 'ச': 7169.03, 'சி': 6698.70, 'மு': 6627.31, 'யா': 6558.53, 'யி': 6449.59, 'பா': 6363.05, 'பி': 6349.06, 'போ': 5993.46, 'லை': 5903.99, 'பு': 5727.33, 'வா': 5662.76, 'ஆ': 5513.28, 'ள': 5482.27, 'ளி': 5416.10, 'கொ': 5190.45, 'ய்': 5050.66, 'தை': 5037.52, 'ஒ': 4794.00, 'ச்': 4762.30, 'ளை': 4707.35, 'றி': 4664.90, 'வே': 4536.01, 'செ': 4520.16, 'வு': 4228.40, 'லா': 4153.87, 'னை': 4088.92, 'நா': 4012.43, 'யு': 4000.46, 'டை': 3982.06, 'ந': 3935.51, 'ண': 3813.27, 'மி': 3692.42, 'னா': 3642.47, 'நி': 3422.57, 'ரா': 3361.18, 'லி': 3333.58, 'பெ': 3234.16, 'னு': 3119.79, 'றா': 3053.51, 'னி': 3001.70, 'ளு': 2969.26, 'டா': 2966.49, 'லு': 2930.69, 'மை': 2929.73, 'கை': 2898.99, 'சு': 2826.11, 'வை': 2811.27, 'றை': 2690.57, 'ழு': 2625.89, 'தே': 2510.94, 'ரை': 2429.82, 'சா': 2342.58, 'யை': 2234.02, 'ழ': 2215.08, 'வெ': 2129.28, 'கூ': 2079.44, 'மே': 2041.56, 'கே': 1996.61, 'சொ': 1989.38, 'ஸ்': 1973.69, 'ழ்': 1931.13, 'ழி': 1877.67, 'ஏ': 1863.15, 'ணி': 1785.70, 'தொ': 1599.42, 'பொ': 1595.85, 'தெ': 1565.06, 'பே': 1548.83, 'யே': 1508.19, 'நீ': 1465.32, 'கோ': 1406.43, 'ளா': 1357.81, 'மூ': 1258.13, 'தோ': 1250.58, 'வ்': 1199.67, 'ஞ்': 1175.73, 'வீ': 1170.52, 'சே': 962.80, 'லே': 880.19, 'சை': 864.55, 'மீ': 855.88, 'ழை': 835.14, 'னே': 828.43, 'யோ': 823.59, 'றே': 809.39, 'ஓ': 787.26, 'நே': 755.61, 'மெ': 738.48, 'பூ': 722.21, 'ணை': 699.07, 'டே': 687.79, 'ணு': 668.96, 'தீ': 615.55, 'பை': 592.89, 'ரே': 585.66, 'ஜ': 584.44, 'ஷ': 555.39, 'கெ': 536.88, 'ளே': 518.69, 'ஐ': 514.22, 'ஊ': 503.21, 'கீ': 478.74, 'தூ': 476.56, 'ரோ': 444.43, 'நெ': 438.26, 'சீ': 432.68, 'ஷ்': 426.45, 'சூ': 425.65, 'நோ': 418.95, 'மொ': 412.30, 'சோ': 410.81, 'லோ': 403.05, 'வோ': 398.90, 'றோ': 384.22, 'நூ': 380.92, 'ணா': 366.50, 'வொ': 354.06, 'மோ': 350.07, 'ஈ': 332.67, 'யெ': 328.95, 'னோ': 328.20, 'ரெ': 286.61, 'ஜா': 276.77, 'ஜி': 258.36, 'நு': 250.59, 'ரீ': 245.91, 'ரூ': 242.67, 'டோ': 236.50, 'ளோ': 227.19, 'ஃ': 218.68, 'டீ': 212.14, 'யூ': 210.65, 'பீ': 205.75, 'ஞா': 199.90, 'ஜெ': 186.02, 'டெ': 184.69, 'னெ': 155.70, 'ஞ': 151.18, 'ழா': 149.47, 'ரொ': 141.87, 'லெ': 139.31, 'ஜ்': 132.98, 'றீ': 129.26, 'னொ': 126.39, 'லூ': 123.52, 'ஹா': 121.65, 'ணீ': 121.55, 'லீ': 121.44, 'னூ': 118.89, 'போ': 113.04, 'ஹ': 111.01, 'ஸி': 109.15, 'ஷி': 107.03, 'ழே': 105.75, 'கொ': 103.99, 'றொ': 102.34, 'யீ': 78.19, 'ஷா': 76.81, 'றெ': 73.67, 'ஸ': 72.02, 'ஹி': 68.30, 'ஜீ': 66.07, 'ஹெ': 64.52, 'யொ': 64.10, 'ணே': 60.53, 'ஜோ': 57.66, 'நொ': 56.86, 'வூ': 56.70, 'ளெ': 51.01, 'ஸா': 46.65, 'தொ': 46.17, 'னீ': 44.10, 'ளூ': 43.94, 'ஹோ': 40.59, 'ஜை': 39.90, 'ஜு': 39.36, 'ணெ': 39.10, 'ஜே': 39.10, 'சொ': 38.09, 'ஜூ': 37.87, 'டூ': 34.79, 'நை': 34.36, 'பொ': 33.57, 'ஷே': 31.92, 'கௌ': 31.54, 'கோ': 29.47, 'ணோ': 28.78, 'டொ': 27.55, 'மௌ': 27.08, 'ஹே': 26.92, 'தோ': 26.81, 'ஸை': 24.15, 'லொ': 22.34, 'ளீ': 22.23, 'ஹ்': 21.86, 'ங': 21.33, 'ணொ': 21.33, 'ஹை': 18.19, 'ஸு': 17.71, 'ஹீ': 16.70, 'ஷை': 16.28, 'சௌ': 15.00, 'பௌ': 14.95, 'யோ': 14.31, 'ஷோ': 13.83, 'ஷெ': 12.61, 'ணூ': 11.97, 'ஹு': 11.65, 'றோ': 11.38, 'ஸெ': 10.96, 'மோ': 9.57, 'ஹூ': 9.36, 'ஷு': 9.04, 'ஞை': 8.51, 'சோ': 8.09, 'நோ': 8.03, 'வோ': 7.93, 'ரோ': 7.77, 'னோ': 6.76, 'ஜொ': 6.49, 'மொ': 6.38, 'லோ': 6.33, 'ளொ': 5.85, 'றூ': 5.74, 'ஷூ': 5.64, 'ஸோ': 5.59, 'றொ': 5.53, 'ஶ்': 5.48, 'ழெ': 4.95, 'ளோ': 4.84, 'ஷீ': 4.79, 'டோ': 4.79, 'ழோ': 4.79, 'ரு்': 4.73, 'ஸே': 4.63, 'ஸீ': 4.63, 'ஸூ': 4.15, 'வொ': 3.94, 'ஔ': 3.78, 'ரௌ': 3.78, 'ழீ': 2.93, 'யொ': 2.02, 'னொ': 1.91, 'ஜோ': 1.86, 'ரொ': 1.65, 'துா': 1.65, 'வௌ': 1.60, 'தௌ': 1.54, 'நொ': 1.49, 'ஸொ': 1.44, 'ழொ': 1.38, 'வா்': 1.38, 'ணோ': 1.12, '௦': 1.01, 'டௌ': 0.96, 'லௌ': 0.85, 'ஹொ': 0.85, '௫': 0.85, '்': 0.80, 'வி்': 0.74, 'புா': 0.74, 'ஹோ': 0.69, 'ஞி': 0.69, 'ழூ': 0.64, 'ளா்': 0.64, 'ளௌ': 0.59, 'யா்': 0.59, 'டொ': 0.53, 'னா்': 0.53, 'தி்': 0.48, 'ஞீ': 0.48, 'றி்': 0.48, 'ஸோ': 0.48, 'நுா': 0.48, 'டு்': 0.43, 'லொ': 0.37, 'ஙே': 0.37, 'ஹௌ': 0.37, 'நௌ': 0.37, 'யௌ': 0.32, 'து்': 0.32, 'தீா்': 0.32, 'ஙி': 0.27, 'ஙு': 0.27, 'கௌ': 0.27, 'ஜொ': 0.21, 'யி்': 0.21, 'ஸௌ': 0.21, 'ரி்': 0.21, 'டா்': 0.21, 'பா்': 0.21, 'லி்': 0.21, 'ஙா': 0.21, 'ஞு': 0.16, 'ழோ': 0.16, 'ளொ': 0.16, 'னுா': 0.16, 'பி்': 0.16, 'ளி்': 0.16, 'ஷொ': 0.16, '௧': 0.16, 'நி்': 0.16, 'ஞூ': 0.16, 'சோ்': 0.16, 'ரா்': 0.16, 'லா்': 0.16, 'ணொ': 0.11, 'இ்': 0.11, 'யைா': 0.11, 'ப்ோ': 0.11, 'டாா': 0.11, 'றுா': 0.11, 'ஞெ': 0.11, 'பு்': 0.11, 'லோ்': 0.11, 'கொ்': 0.11, 'சு்': 0.11, 'ி': 0.11, 'ஞே': 0.11, 'னி்': 0.11, 'ல்்': 0.11, 'ம்்': 0.11, 'பாா': 0.11, 'சீீ': 0.11, 'தாா': 0.11, 'ஞோ': 0.11, 'கி்': 0.11, 'லுா': 0.11, 'ணா்': 0.11, 'சி்': 0.11, 'ஆா்': 0.11, 'மா்': 0.11, 'லாா': 0.11, 'கொா': 0.11, 'ஙை': 0.05, 'ஸொ': 0.05, 'ழொ': 0.05, 'ளை்': 0.05, 'திா்': 0.05, 'ல்ை': 0.05, 'புே': 0.05, 'ளிை': 0.05, 'னாா': 0.05, '௵': 0.05, 'வீ்': 0.05, 'தா்': 0.05, 'போ்': 0.05, 'லே்': 0.05, 'ா': 0.05, 'ர்ி': 0.05, 'பொ்': 0.05, 'ன்்': 0.05, 'ந்்': 0.05, 'ற்்': 0.05, 'தை்': 0.05, 'லெ்': 0.05, 'க்ா': 0.05, 'ஔ': 0.05, 'ரீீ': 0.05, 'றாைை': 0.05, 'ஃெ': 0.05, 'றுைை': 0.05, 'ீ': 0.05, 'ண்ே': 0.05, 'தைை': 0.05, 'ே': 0.05, 'ை': 0.05, 'ு': 0.05, 'யீ்': 0.05, 'ய்ா': 0.05, 'ஊா': 0.05, 'மாா': 0.05, 'ல்ே': 0.05, 'புு': 0.05, 'மு்': 0.05, 'பூா': 0.05, 'ஹாா': 0.05, 'வாா': 0.05, 'அ்': 0.05, 'ம்ி': 0.05, '௭': 0.05, 'சௌ': 0.05, 'ஜௌ': 0.05, 'நீ்': 0.05, 'ௐ': 0.05, 'மௌ': 0.05, 'டௌ': 0.05, 'வௌ': 0.05, 'ஙீ': 0.05, 'எ்': 0.05, 'ளு்': 0.05, 'யு்': 0.05, 'சொ்': 0.05, 'நோ்': 0.05, 'வோ்': 0.05, 'றா்': 0.05, 'கு்': 0.05, 'ஆ்': 0.05, 'னை்': 0.05, 'ச்்்்்்்்்்்்்்்': 0.05, 'நோ்': 0.05, 'நீா்': 0.05, 'ஷோ': 0.05, 'நிா்': 0.05, 'ஹொ': 0.05, 'தோ்': 0.05, 'விை': 0.05, 'த்ி': 0.05, 'மி்': 0.05, 'யூ்': 0.05, 'சீ்': 0.05, 'டீ்': 0.05, 'செ்': 0.05, 'விி': 0.05, 'ர்்': 0.05, 'கொை': 0.05, 'று்': 0.05, 'மோ்': 0.05}


def build_frequency_table():
    """Returns {grapheme: parts-per-million} from the embedded external-corpus table."""
    return dict(EXT_PPM)


def plausibility_threshold(freq):
    return PPM_THRESHOLD


def plausibility(hyp_piece, freq, threshold, visual_basis):
    # matra swap on an already-attested consonant is an ordinary Tamil syllable by
    # construction (v6 rule) -- "attach" and "confusable_base_pair" still use the
    # calibrated frequency threshold.
    if visual_basis == "matra":
        return "high"
    return "high" if freq.get(hyp_piece, 0.0) >= threshold else "low"


QUADRANT = {
    ("high", "high"): "ambiguous",
    ("high", "low"): "misreading",
    ("low", "high"): "reciting",
    ("low", "low"): "structural_breakdown",
}


def main():
    print("Building pooled akshara-frequency table across all four datasets...", flush=True)
    freq = build_frequency_table()
    threshold = plausibility_threshold(freq)
    print(f"  {len(freq)} distinct grapheme types pooled, "
          f"external-frequency threshold = {threshold} ppm; "
          f"matra-swap pairs are plausibility='high' by construction; visual axis now "
          f"includes {len(CONFUSABLE_BASE_GROUPS)} confusable-base groups "
          f"(8 original + 3 literature-sourced, v7)", flush=True)

    per_dataset_engine = {}
    pooled_engine = {}

    for dataset_name, dataset_dir in DATASETS.items():
        in_csv = dataset_dir / f"f3_confusion_taxonomy_{dataset_name}.csv"
        if not in_csv.exists():
            print(f"\n{dataset_name}: {in_csv} not found -- run "
                  f"run_f3_confusion_extend.py first, skipping", flush=True)
            continue

        out_rows = []
        with open(in_csv, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ref_piece = strip_invisible(row["ref"])
                hyp_piece = strip_invisible(row["hyp"])
                count = int(row["count"])
                engine = row["engine"]

                if hyp_piece == ref_piece and hyp_piece not in (".", ""):
                    axis_v, visual_basis, axis_p, h_script, quad = "n/a", "n/a", "n/a", "n/a", "artifact_invisible_char"
                elif hyp_piece == ".":
                    axis_v, visual_basis, axis_p, h_script, quad = "n/a", "n/a", "n/a", "n/a", "deletion"
                elif ref_piece == ".":
                    axis_v, visual_basis, axis_p, h_script, quad = "n/a", "n/a", "n/a", "n/a", "insertion"
                else:
                    axis_v, visual_basis = visual_similarity(ref_piece, hyp_piece)
                    axis_p = plausibility(hyp_piece, freq, threshold, visual_basis)
                    h_script = hyp_script(hyp_piece)
                    quad = QUADRANT[(axis_v, axis_p)]
                    if quad == "structural_breakdown":
                        quad = ("structural_breakdown_hallucination" if h_script == "non_tamil"
                                 else "structural_breakdown_unrelated")

                out_rows.append({**row, "axis_visual": axis_v, "visual_basis": visual_basis,
                                  "axis_plausibility": axis_p, "hyp_script": h_script, "quadrant": quad})

                key_ds = (dataset_name, engine)
                per_dataset_engine.setdefault(key_ds, Counter())[quad] += count
                pooled_engine.setdefault(engine, Counter())[quad] += count

        out_csv = dataset_dir / f"f3_crutch_classified_v9_{dataset_name}.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            writer.writeheader()
            writer.writerows(out_rows)
        print(f"\n{dataset_name}: wrote {len(out_rows)} classified rows to {out_csv}", flush=True)

    summary_rows = []
    MIN_N_FOR_STABLE_RATE = 10

    def make_row(dataset_label, engine, counts):
        reciting = counts.get("reciting", 0)
        misreading = counts.get("misreading", 0)
        ambiguous = counts.get("ambiguous", 0)
        hallucination = counts.get("structural_breakdown_hallucination", 0)
        unrelated = counts.get("structural_breakdown_unrelated", 0)
        structural = hallucination + unrelated
        deletion = counts.get("deletion", 0)
        insertion = counts.get("insertion", 0)
        total_sub = reciting + misreading + ambiguous + structural
        crutch_ratio_thin = 0 < misreading < MIN_N_FOR_STABLE_RATE
        if misreading > 0:
            crutch_ratio = round(reciting / misreading, 4)
            note = f"THIN SAMPLE (misreading n={misreading}) -- do not cite without this caveat" if crutch_ratio_thin else ""
        elif reciting > 0:
            crutch_ratio = ""
            note = "undefined: 0 misreadings, >0 reciting"
        else:
            crutch_ratio = ""
            note = "undefined: 0 misreadings and 0 reciting"
        hallucination_rate_thin = 0 < structural < MIN_N_FOR_STABLE_RATE
        hallucination_rate = round(hallucination / structural, 4) if structural else ""
        return {
            "dataset": dataset_label, "engine": engine,
            "ambiguous_count": ambiguous, "reciting_count": reciting,
            "misreading_count": misreading,
            "structural_breakdown_count": structural,
            "structural_breakdown_hallucination_count": hallucination,
            "structural_breakdown_unrelated_count": unrelated,
            "hallucination_rate_of_breakdown": hallucination_rate,
            "hallucination_rate_thin_sample": hallucination_rate_thin,
            "total_substitutions_classified": total_sub,
            "deletion_count": deletion, "insertion_count": insertion,
            "crutch_ratio": crutch_ratio, "crutch_ratio_thin_sample": crutch_ratio_thin, "note": note,
        }

    for (dataset_name, engine), counts in sorted(per_dataset_engine.items()):
        summary_rows.append(make_row(dataset_name, engine, counts))
    for engine, counts in sorted(pooled_engine.items()):
        summary_rows.append(make_row("ALL_DATASETS", engine, counts))

    if summary_rows:
        out_csv = Path("crutch_ratio_summary_v9.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"\nWrote {len(summary_rows)} summary rows to {out_csv}", flush=True)
        print("\nPer-engine Crutch Ratio v7 (pooled across all four datasets):", flush=True)
        for row in summary_rows:
            if row["dataset"] == "ALL_DATASETS":
                cr = row["crutch_ratio"] if row["crutch_ratio"] != "" else f"n/a ({row['note']})"
                if row["crutch_ratio_thin_sample"]:
                    cr = f"{cr} [THIN: misreading n={row['misreading_count']}, do not cite without caveat]"
                hr = row["hallucination_rate_of_breakdown"]
                hr_str = f"{hr:.0%}" if hr != "" else "n/a"
                if row["hallucination_rate_thin_sample"]:
                    hr_str = f"{hr_str} [THIN: structural_breakdown n={row['structural_breakdown_count']}, do not cite without caveat]"
                print(f"  {row['engine']:14s} crutch_ratio={cr}  hallucination_rate={hr_str}  "
                      f"(reciting={row['reciting_count']}, misreading={row['misreading_count']}, "
                      f"ambiguous={row['ambiguous_count']}, "
                      f"structural_breakdown={row['structural_breakdown_count']} "
                      f"[hallucination={row['structural_breakdown_hallucination_count']}, "
                      f"unrelated={row['structural_breakdown_unrelated_count']}])",
                      flush=True)
    else:
        print("\nNo summary rows produced -- no F3 taxonomy CSVs found.", flush=True)


if __name__ == "__main__":
    main()
