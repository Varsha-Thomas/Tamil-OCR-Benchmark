# Tamil OCR Benchmark

A grapheme-aware benchmark for Tamil OCR: scripts that run and score seven OCR engines on 664 Tamil images, tools that diagnose *what kind* of mistakes each engine makes, and a public leaderboard.

**Live dashboard:** https://tamil-ocr-benchmark.vercel.app/

![Leaderboard screenshot](docs/dashboard.png)

## Headline result

Tamil is written in aksharas, where a consonant, a vowel sign and a virama combine into one visible unit. A character error rate treats those pieces as separate characters, so it cannot tell *how* a word went wrong. Scoring whole aksharas separates engines that a plain error rate ranks together.

| Engine | Median CER | Median WER | ASIS (aksharas read intact) | Images |
|---|---|---|---|---|
| Gemini | 0.000 | 0.000 | 87.8% | 664 |
| EasyOCR | 0.500 | 1.000 | 37.4% | 664 |
| Chandra | 0.667 | 1.000 | 78.0% | 664 |
| Gemma | 0.667 | 1.000 | 59.8% | 664 |
| Tesseract | 0.842 | 1.000 | 25.9% | 664 |
| Surya | 1.000 | 1.000 | 37.1% | 664 |
| PaddleOCR-VL | 1.000 | 1.000 | 21.3% | 663 |

*Median CER and WER are per image (grapheme-cluster level, lower is better). ASIS is the share of reference aksharas that come through completely intact, summed over all images (higher is better). Images flagged as catastrophic outputs (runaway or looping text) are excluded from ASIS. The same numbers are on the live leaderboard.*

**Finding:** the error rate alone hides real differences. Chandra and Gemma tie at a median CER of 0.667, yet Chandra reads 78.0% of aksharas intact against Gemma's 59.8%. EasyOCR has a lower median CER (0.500) than Chandra or Gemma but keeps only 37.4% of aksharas intact. Surya and PaddleOCR-VL also tie at 1.000, but at 37.1% and 21.3% intact. Two caveats apply to those last rows: Surya's layout step skips small word crops and returns nothing, and PaddleOCR-VL never returns an empty string, so its failures look like confident transcriptions in other scripts (Tibetan, digits and others).

## Data

664 images in five datasets. Four of them are the benchmark's main sets; IndicSTR12 is scored on the structural metrics.

| Dataset | Images | Content | Where the reference text comes from |
|---|---|---|---|
| Handwritten pages | 64 | Handwritten Tamil pages photographed for this project | Typed manually by the project team |
| Synthetic text | 100 | Synthetically rendered Tamil text (IIIT-ILOCR) | Provided with the dataset |
| Handwritten words | 100 | Random sample (fixed seed 42) of the IIIT-ILOCR handwritten-words test set | Provided with the dataset |
| Synthetic words | 100 | Synthetically rendered Tamil words (IIIT-ILOCR) | Provided with the dataset |
| IndicSTR12 | 300 | Tamil scene-text images | Provided with the dataset |

The images are **not** in this repository. IIIT-ILOCR and IndicSTR12 have their own licences, so get them from the original sources. The public dashboard shows a 30-image sample.

## Human validation

The error taxonomy was checked against human readers rather than trusted on its own. Six Tamil readers took part: five from the project team and one independent reader who is not on the team. They rated samples of classified substitutions on forms that hid the rule's label, the engine and the dataset, in shuffled order, each giving an independent first reading.

Agreement is reported as **Cohen's κ**, which measures agreement beyond what chance alone would give (0 is chance level, 1 is perfect agreement), with 95% bootstrap confidence intervals.

| Layer | What was rated | Agreement |
|---|---|---|
| Edit type (base, matra, attach, compound) | Which part of the letter changed | κ = 0.90, almost perfect between annotators. The independent reader agreed with the rule at κ = 0.80 (95% CI 0.64 to 0.92, 53 of 60 items) |
| Word validity, visual similarity | Whether the output word is real Tamil; whether two letters look alike | κ = 0.36 to 0.44, moderate, so these are treated as exploratory |

## How errors are measured

All scoring works on Unicode grapheme clusters, so a vowel sign or virama stays attached to its base letter.

- **CER / WER**, aggregated by median so one garbage output cannot dominate an engine's score.
- **Reorder / misread F1**: each substitution is classed as a reorder (right base letter, wrong vowel sign) or a misread (anything else).
- **Catastrophic-output detection**: flags looping, repeated or runaway text.
- **ASIS and DAEP**: the share of aksharas read intact, and a split of every non-intact akshara into *base*, *matra*, *attach* or *compound* errors.
- **Three-layer diagnosis** of each substitution: the script of the replacement (Tamil, Latin, another Indic script, symbol), the edit type within Tamil letters, and whether the resulting word is valid Tamil against a lexicon.

## Repository layout

| Path | Contents |
|---|---|
| `scripts/` | Python scripts for running the engines, scoring, and analysis. Start with [`scripts/README.md`](scripts/README.md), which maps the pipeline in order |
| `dashboard/` | The Next.js leaderboard, dataset viewer, head-to-head page and model-submission page. See [`dashboard/README.md`](dashboard/README.md) |

## Reproduce the results

The scripts read the data from a `data/raw/` folder, which you create yourself. Run every command from the project root.

### 1. Folder layout

```
data/raw/
  self_collected_handwritten/
    images/                  the images (.jpg / .png)
    ground_truth.tsv         one line per image: file name <TAB> reference text
  synthetic_r_tamil_sample/        same layout
  hw_words_tamil_sample/           same layout
  synthetic_indicstr_tamil_sample/ same layout
  indicstr12_sample/               same layout
```

After step 3, each dataset folder also holds one output folder per engine (`tesseract_output_v2/`, `surya_output_v2/`, `paddleocr_output_v2/`, `gemini_output_v2/`, `gemma_output_v2/`, `chandra_output_v2/`, `easyocr_output/`), each with one `<image name>.txt` per image.

### 2. Install

```
pip install -r requirements.txt
```

Install Tesseract (with the Tamil language data) separately, and install each engine's own package as needed (EasyOCR, Surya, PaddleOCR). API keys go in environment variables: `DATALAB_API_KEY` (Chandra), the Gemini key read by `genai.Client()` (Gemini and Gemma), and `SARVAM_API_KEY` (Sarvam).

### 3. Run the engines

Each engine runner has the dataset folder set at the top of the file (`IMAGES_DIR` and `OUT_DIR`). Variants for the handwritten pages (`*_self_collected.py`) and IndicSTR12 (`*_indicstr12*.py`) are included; for another dataset, change those two paths.

```
python scripts/run_tesseract_self_collected.py
python scripts/run_easyocr_self_collected.py
python scripts/run_surya_self_collected.py
python scripts/run_paddleocr_self_collected.py
python scripts/run_chandra_self_collected.py
python scripts/run_gemini_gemma_self_collected.py
```

Gemini and Gemma use the models `gemini-3.5-flash-lite` and `gemma-4-26b-a4b-it` with one fixed prompt, set in `run_gemini_gemma_self_collected.py`.

### 4. Score

```
python scripts/run_grapheme_cer_wer_f1_self_collected.py
python scripts/run_asis_daep_v2.py
```

The first writes per-image CER, WER and F1 to `data/raw/<dataset>/grapheme_cer_wer_f1_results_<dataset>.csv`; the second writes the ASIS and DAEP tables. The other datasets have their own `run_grapheme_cer_wer_f1_<dataset>.py` scripts.

### 5. Diagnose substitutions

```
python scripts/run_f3_confusion_extend.py
python scripts/run_crutch_v10.py
```

This builds the census of every substitution and classifies it on the three layers, writing `crutch_v10_substitutions.csv` to the project root.

### 6. Analyses

```
python scripts/r3_2_threshold.py .          # sensitivity of the CER >= 5 exclusion rule
python scripts/r3_ci_engine_results.py .    # bootstrap confidence intervals
python scripts/r3_6_fairness.py .           # effect of empty outputs on rankings
python scripts/r3_6b_substitution_rate.py .
python scripts/r3_7_postcorrection.py .     # post-correction demonstration
```

Rater agreement: `build_rater_form.py` builds a shuffled 60-item form and a hidden key; `score_rater_form.py <returned.xlsx>` computes κ with a bootstrap interval. Fixed random seeds are set inside each script.

### Dashboard

```
cd dashboard
npm install
npm run dev
```

Open http://localhost:3000. To save submissions to the shared leaderboard, set `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` in a local `.env.local`. To password-protect the "How It Works" page, set `ABOUT_PAGE_PASSWORD`.

## Notes

- The 191,307-word Tamil lexicon used for word validity was built from words that occur at least twice in 275 books from FreeTamilEBooks. It is embedded in `scripts/run_crutch_v10.py`. If you reuse it, follow the licences of the original books.
- Results from hosted models (Gemini, Gemma, Chandra) are a dated snapshot from 2026 and may change as the models are updated.
- Older script versions (`_v2`, `_v3` and so on) are kept so the development history can be followed; `scripts/README.md` says which are current.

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

GitHub shows a "Cite this repository" button generated from `CITATION.cff`. Please keep the copyright notice in `LICENSE` when you copy or modify the code.

## Licence

MIT. See [`LICENSE`](LICENSE).
