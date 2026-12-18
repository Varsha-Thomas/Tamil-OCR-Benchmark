# Tamil OCR: benchmark, error diagnosis and leaderboard

A project on OCR for Tamil. It runs seven OCR engines (Tesseract, EasyOCR, Surya, PaddleOCR-VL, Chandra, Gemma, Gemini) on Tamil images, scores them at grapheme-cluster level, diagnoses what kinds of substitution errors each engine makes, and publishes the results in a web leaderboard.

## What is here

| Path | Contents |
|---|---|
| `scripts/` | Python scripts: running the engines, CER / WER / F1 scoring, the structural scores (ASIS, DAEP), and the error-diagnosis analyses (bootstrap intervals, sensitivity and fairness checks, rater agreement, post-correction demo) |
| `dashboard/` | A Next.js leaderboard and dataset viewer for grapheme-aware Tamil OCR benchmarking (see `dashboard/README.md`) |

## Error diagnosis in short

Each OCR output is aligned to the reference at grapheme-cluster level. Every substitution is then diagnosed on three layers: the script of the replacement, the edit type within Tamil letters, and the validity of the resulting word.

Main analysis scripts: `r3_2_threshold.py` (sensitivity of the CER >= 5 exclusion), `r3_ci_engine_results.py` (bootstrap intervals), `r3_4_bootstrap.py` (Cohen's kappa with intervals), `r3_6_fairness.py` and `r3_6b_substitution_rate.py` (effect of empty outputs), `r3_7_postcorrection.py` and `r3_7b_cv_corrector.py` (post-correction demo), `build_rater_form.py` / `score_rater_form.py` (independent rater), `r_llm_sensitivity.py` (Gemini and Gemma re-runs).

## Setup

```
pip install -r requirements.txt
```

Run scripts from the project root. API keys are read from environment variables (for example `DATALAB_API_KEY`, `SARVAM_API_KEY`, and the Gemini key); set your own and never commit them. Tesseract must be installed separately.

## Data

The datasets, engine outputs and the rater answer key are not in this repository. The datasets come from IIIT-ILOCR and IndicSTR12 and have their own licences; obtain them from the original sources and place them under `data/`. The 191,307-word Tamil lexicon, built from 275 freely licensed Tamil e-books, is embedded in `scripts/run_crutch_v10.py`; if you reuse it, follow the licences of the original sources.

Hosted-model results (Gemini, Gemma) are a dated snapshot from September 2026 and may change.

Licence: MIT (see `LICENSE`).
