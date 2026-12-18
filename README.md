# Tamil OCR Benchmark

A grapheme-aware benchmark for Tamil OCR: scripts that run and score seven OCR engines, tools that diagnose *what kind* of mistakes each engine makes, and a public leaderboard and dataset viewer built with Next.js.

Tamil is written in aksharas, where a consonant, a vowel sign and a virama combine into one visible unit. A character-level error rate treats those pieces as separate characters, so it can over-count some errors and hide others. This project scores OCR at the level of whole grapheme clusters and breaks errors down by type, so two engines with the same error rate can be told apart.

**Live dashboard:** https://tamil-ocr-benchmark.vercel.app/

## What's inside

| Path | What it is |
|---|---|
| `scripts/` | Python scripts: running the engines, cleaning their output, grapheme-level CER / WER / F1, akshara-level structural scores, and the error-diagnosis analyses |
| `dashboard/` | A Next.js web app: leaderboard, charts, dataset viewer, head-to-head comparison, and a model-submission page with a downloadable CLI |

## Engines

Seven OCR engines from three generations are compared:

- **Classical:** Tesseract, EasyOCR
- **Deep-learning / layout-based:** Surya, PaddleOCR-VL
- **Vision-language models:** Chandra, Gemma, Gemini

The dashboard also accepts community submissions through any HTTP(S) OCR API.

## Data

Evaluation uses five Tamil datasets: handwritten pages photographed for this project, synthetically rendered Tamil text, handwritten words, synthetically rendered words, and the IndicSTR12 scene-text set. The public dashboard includes a 30-image sample with ground truth and all engines' predictions.

The full datasets are **not** in this repository. Several come from IIIT-ILOCR and IndicSTR12, which have their own licences, so obtain them from their original sources and place them under `data/`.

## Metrics

All scoring is done on Unicode grapheme clusters, so a vowel sign or virama stays attached to its base letter.

- **CER / WER**, aggregated by median so one garbage output cannot dominate a model's score.
- **Reorder / misread F1**: every substitution is classed as a *reorder* (right base letter, wrong vowel sign) or a *misread* (anything else).
- **Catastrophic-output detection**: flags looping, repeated or runaway text independently of the raw error rate.
- **ASIS** (Akshara Structural Integrity Score): the share of reference aksharas read completely intact.
- **DAEP** (Decomposed Akshara Error Profile): each non-intact akshara is assigned to one of *base*, *matra*, *attach* or *compound*.

### Error diagnosis

Beyond a single error rate, each substitution can be diagnosed on three layers: the **script** of the replacement (Tamil, Latin, another Indic script, a symbol), the **edit type** within Tamil letters, and the **validity** of the resulting word against a Tamil lexicon. The scripts also cover bootstrap confidence intervals, sensitivity and fairness checks (for example, how empty outputs affect rankings), inter-rater agreement with Cohen's kappa, and a small post-correction demonstration.

## The dashboard

The deployed dashboard is at https://tamil-ocr-benchmark.vercel.app/. Features of the web app in `dashboard/`:

- **Leaderboard** with CER and WER charts, an error-category heatmap and per-image variance plots
- **How It Works** page with the metric definitions and a worked example
- **Dataset viewer** showing each sample image with ground truth and every engine's output
- **Head-to-head** comparison of two to four engines
- **Submit a Model**: point it at your own OCR API and it is scored live on the public set
- **Downloadable CLI** to test a local model with the exact same scoring

See [`dashboard/README.md`](dashboard/README.md) for details, deployment on Vercel and the security notes.

## Getting started

### Scripts

```
pip install -r requirements.txt
```

Run scripts from the project root. API keys are read from environment variables, never from the code:

| Variable | Used by |
|---|---|
| Gemini key (read by `genai.Client()`) | Gemini and Gemma scripts |
| `DATALAB_API_KEY` | Chandra scripts |
| `SARVAM_API_KEY` | Sarvam scripts |

Tesseract must be installed separately for the Tesseract scripts. Never commit keys or `.env` files.

### Dashboard

```
cd dashboard
npm install
npm run dev
```

Open http://localhost:3000. To save submissions to the shared leaderboard, set `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` in a local `.env.local` file. To password-protect the "How It Works" page, set `ABOUT_PAGE_PASSWORD`.

## Notes

- The 191,307-word Tamil lexicon used for word validity was built from 275 freely licensed Tamil e-books. It is embedded in `scripts/run_crutch_v10.py`; if you reuse it, follow the licences of the original sources.
- Results from hosted models (Gemini, Gemma, Chandra) are a dated snapshot from 2026 and may change as the models are updated.
- Script file names such as `run_*_v2` and `compute_crutch_ratio_v*` are kept as they were during development, so you can follow how the method evolved.

## Licence

MIT. See [`LICENSE`](LICENSE).

## Citation

This project is free to use, but if you use the code, the metrics, the benchmark results or the dashboard in your work, please cite it:

```bibtex
@software{thomas2026tamilocrbenchmark,
  author  = {Thomas, Varsha},
  title   = {Tamil OCR Benchmark: a grapheme-aware benchmark, error diagnosis and leaderboard for Tamil OCR},
  year    = {2026},
  url     = {https://github.com/Varsha-Thomas/Tamil-OCR-Benchmark}
}
```

GitHub also shows a "Cite this repository" button on the repo page, generated from `CITATION.cff`. Please keep the copyright notice in `LICENSE` whenever you copy or modify the code.
