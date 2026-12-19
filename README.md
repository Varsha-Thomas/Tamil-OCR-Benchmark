# Tamil OCR Benchmark

A grapheme-aware benchmark for Tamil OCR: scripts that run and score seven OCR engines (plus Sarvam, added later) on 664 Tamil images, tools that diagnose *what kind* of mistakes each engine makes, and a public leaderboard.

**Live dashboard:** https://tamil-ocr-benchmark.vercel.app/

[![tests](https://github.com/Varsha-Thomas/Tamil-OCR-Benchmark/actions/workflows/tests.yml/badge.svg)](https://github.com/Varsha-Thomas/Tamil-OCR-Benchmark/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25422684.svg)](https://doi.org/10.5281/zenodo.25422684)

![Leaderboard screenshot](docs/dashboard.png)

## Headline result

Tamil is written in aksharas, where a consonant, a vowel sign and a virama combine into one visible unit. A character error rate treats those pieces as separate characters, so it cannot tell *how* a word went wrong. Scoring whole aksharas separates engines that a plain error rate ranks together.

| Engine | Median CER | Median WER | ASIS (aksharas read intact) | 95% CI for ASIS | Images |
|---|---|---|---|---|---|
| Gemini | 0.000 | 0.000 | 87.8% | [82.8, 91.4] | 664 |
| Sarvam* | 0.143 | 1.000 | 81.6% | [75.8, 85.9] | 664 |
| EasyOCR | 0.500 | 1.000 | 37.4% | [32.7, 43.4] | 664 |
| Chandra | 0.667 | 1.000 | 78.0% | [71.2, 83.0] | 664 |
| Gemma | 0.667 | 1.000 | 59.8% | [50.1, 68.8] | 664 |
| Tesseract | 0.842 | 1.000 | 25.9% | [23.0, 29.6] | 664 |
| Surya | 1.000 | 1.000 | 37.1% | [28.4, 46.1] | 664 |
| PaddleOCR-VL | 1.000 | 1.000 | 21.3% | [14.7, 30.3] | 663 |

*Median CER and WER are per image (grapheme-cluster level, lower is better). ASIS is the share of reference aksharas that come through completely intact, summed over all images (higher is better). Images flagged as catastrophic outputs (runaway or looping text) are excluded from ASIS. The same numbers are on the live leaderboard. The 95% intervals are bootstrap intervals over images (2,000 resamples, images resampled within each dataset), computed by `scripts/r_asis_ci.py`.*

*\*Sarvam was added after the paper's engine list was fixed. It is scored on the same 664 images with the same CER, WER and ASIS code (`scripts/r_score_sarvam.py`), but it is not part of the paper's analysis or its three-layer error diagnosis. It returned an empty output for 122 of the 664 images, all of them small crops in IndicSTR12 and the synthetic words.*

**Which gaps are real?** Comparing two engines on the same images, Chandra is ahead of Gemma by 18.3 points of ASIS (95% CI 7.0 to 29.6), Gemini ahead of Chandra by 9.8 (6.5 to 15.5), Gemma ahead of EasyOCR by 22.4 (12.5 to 31.4) and Surya ahead of PaddleOCR-VL by 15.1 (6.3 to 23.4). Two gaps are *not* distinguishable: EasyOCR and Surya (0.3 points, CI -7.7 to 9.5) and Tesseract and PaddleOCR-VL (6.4 points, CI -1.0 to 12.6). Sarvam is 6.2 points behind Gemini (95% CI 4.8 to 7.7) and 3.7 points ahead of Chandra (0.1 to 9.1, only just separable). The intervals are wide because a few long handwritten pages hold many aksharas.

**Finding:** the error rate alone hides real differences. Chandra and Gemma tie at a median CER of 0.667, yet Chandra reads 78.0% of aksharas intact against Gemma's 59.8%. EasyOCR has a lower median CER (0.500) than Chandra or Gemma but keeps only 37.4% of aksharas intact. Surya and PaddleOCR-VL also tie at 1.000, but at 37.1% and 21.3% intact. Two caveats apply to those last rows: Surya's layout step skips small word crops and returns nothing, and PaddleOCR-VL never returns an empty string, so its failures look like confident transcriptions in other scripts (Tibetan, digits and others).

## Results by dataset

The pooled table hides where each engine breaks. Each cell is **median CER / ASIS** for one dataset (same definitions as above; lower CER and higher ASIS are better).

| Engine | Handwritten pages (64) | Synthetic text (100) | Handwritten words (100) | Synthetic words (100) | IndicSTR12 scene text (300) |
|---|---|---|---|---|---|
| Gemini | 0.000 / 90.6% | 0.000 / 93.4% | 0.000 / 86.9% | 0.333 / 59.7% | 0.000 / 80.8% |
| Sarvam* | 0.091 / 86.4% | 0.000 / 97.0% | 0.134 / 78.3% | 1.000 / 37.6% | 0.500 / 64.0% |
| Chandra | 0.257 / 88.8% | 0.000 / 86.1% | 0.800 / 41.7% | 1.000 / 27.4% | 1.000 / 41.1% |
| Gemma | 0.224 / 64.8% | 0.236 / 70.2% | 0.600 / 46.1% | 1.000 / 26.0% | 1.000 / 42.3% |
| EasyOCR | 0.641 / 29.7% | 0.000 / 96.9% | 0.875 / 24.9% | 0.873 / 33.4% | 0.333 / 61.7% |
| Tesseract | 0.976 / 17.5% | 0.000 / 96.7% | 1.000 / 15.6% | 0.950 / 24.3% | 0.667 / 45.5% |
| Surya | 0.524 / 40.7% | 0.000 / 93.6% | 1.000 / 0.0% | 1.000 / 15.4% | 1.000 / 6.0% |
| PaddleOCR-VL | 1.017 / 13.1% | 0.000 / 92.9% | 1.613 / 1.1% | 1.000 / 29.0% | 1.183 / 31.3% |

- **Clean synthetic text is nearly solved.** Six of the eight engines read 93 to 97% of aksharas intact with a median CER of 0.000 (Sarvam's median is also 0.000, at 97.0%). The engines separate on handwriting and scene text.
- **Handwriting.** On handwritten pages Gemini reads 90.6% intact, Chandra 88.8% and Sarvam 86.4%, against 64.8% for Gemma, 29.7% for EasyOCR and 17.5% for Tesseract. On handwritten words only Gemini (86.9%) and Sarvam (78.3%) are above 50%; the next best is Gemma at 46.1%.
- **Surya** scores 0.0% on handwritten words and 6.0% on IndicSTR12 because it returns nothing for most small crops (layout step), not because it reads them badly.
- **Sarvam** is strong on text it returns (97.0% on synthetic text, 78.3% on handwritten words) but returns an empty output for 48 of the 100 synthetic words and 74 of the 300 IndicSTR12 images, which pulls its ASIS down on those two sets.
- **PaddleOCR-VL** has a median CER above 1 on handwritten words (1.613) and IndicSTR12 (1.183): its outputs are longer than the reference, which is the confident-hallucination behaviour described above.

### Why ASIS excludes catastrophic outputs but CER does not

Median CER keeps every image, so a runaway output counts as an ordinary failure and an engine cannot improve its CER by producing one. ASIS aligns the output to the reference akshara by akshara, and a runaway output (CER of 5 or more, from looping or captioning text) cannot be aligned in a meaningful way, so those images are left out of ASIS and listed in `asis_daep_catastrophic_v2_<dataset>.csv`. The threshold sits in a natural gap in the data (the highest CER below it is 4.90, the lowest at or above it is 5.00). The exclusion can raise an engine's ASIS slightly, but it affects at most 1.5% of any engine's images (the "catastrophic rate" on the live leaderboard; PaddleOCR-VL is highest). `scripts/r3_2_threshold.py` tests how sensitive the results are to this threshold.

### Does the prompt drive the results?

Gemini was re-run on the four census datasets (handwritten pages, synthetic text, handwritten words, synthetic words) under three changes, using `scripts/r_llm_sensitivity.py`. Rates are errors per 100 reference grapheme clusters.

| Condition | Substitutions | Deletions | Insertions | Output identical to the original run |
|---|---|---|---|---|
| Original prompt (the benchmark run) | 11.3 | 3.6 | 7.0 | n/a |
| Same prompt, second independent run | 11.4 | 3.5 | 7.4 | 63.0% |
| Same prompt, temperature 0 | 11.8 | 3.6 | 6.8 | 63.6% |
| Short prompt ("Extract the Tamil text from this image.") | 11.5 | 2.9 | 14.8 | 54.9% |

The substitution rate, which is what the error diagnosis is built on, stays between 11.3 and 11.8 under every change. Temperature 0 does not make the output more stable: only about 63 to 64% of outputs are identical to the original run either way, so run-to-run variation is real. The short prompt doubles the insertion rate (7.0 to 14.8), which means the model returns extra text; the instruction changes how much extra text comes back, not how often a letter is misread. Gemma could not be re-run, so its sensitivity to the prompt is untested.

## Data

664 images in five datasets. Four of them are the benchmark's main sets; IndicSTR12 is scored on the structural metrics.

| Dataset | Images | Content | Where the reference text comes from |
|---|---|---|---|
| Handwritten pages | 64 | Handwritten Tamil pages photographed for this project | Typed manually by the project team |
| Synthetic text | 100 | Synthetically rendered Tamil text (IIIT-ILOCR) | Provided with the dataset |
| Handwritten words | 100 | Random sample (fixed seed 42) of the IIIT-ILOCR handwritten-words test set | Provided with the dataset |
| Synthetic words | 100 | Synthetically rendered Tamil words (IIIT-ILOCR) | Provided with the dataset |
| IndicSTR12 | 300 | Tamil scene-text images | Provided with the dataset |

The handwritten pages were photographed for this project and have not been published, so they should not appear in any model's training data. IIIT-ILOCR and IndicSTR12 are public and may have been seen by some models. Gemini still leads on the unseen pages (ASIS 90.6%, with Chandra and Sarvam close at 88.8% and 86.4%), so its lead is not explained by memorised public data.

The images are **not** in this repository. IIIT-ILOCR and IndicSTR12 have their own licences, so get them from the original sources. The public dashboard shows a 30-image sample.

## Human validation

The error taxonomy was checked against human readers rather than trusted on its own. Six Tamil readers took part: five from the author team and one independent reader, a Tamil professor who is not an author. Rating rounds were 60 items each, and the independent reader rated 60 edit-type items. Items were presented on forms that hid the rule's label, the engine and the dataset, in shuffled order, each reader giving an independent first reading.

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

## Tests

The core metrics (grapheme-cluster CER and WER, ASIS, and the DAEP categories) have unit tests built from small Tamil examples that can be checked by hand. They run on every push through GitHub Actions.

```
pip install regex pytest
pytest
```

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

Install Tesseract (with the Tamil language data) separately, and install each engine's own package as needed (EasyOCR, Surya, PaddleOCR). API keys go in environment variables: `DATALAB_API_KEY` (Chandra), the Gemini key read by `genai.Client()` (Gemini and Gemma), and `SARVAM_API_KEY` (Sarvam, added after the paper).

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

Gemini and Gemma are called through the Google GenAI API as `gemini-3.5-flash-lite` and `gemma-4-26b-a4b-it`, one image per call, with no examples and no generation settings changed (API defaults). The same prompt was used for all five datasets (it is set in `run_gemini_gemma_self_collected.py` for the handwritten pages and `run_gemini_gemma_v3.py` for IndicSTR12). Verbatim:

> Transcribe only the text exactly as it visually appears in this image, character by character. Do not translate, explain, describe, or add any commentary. Do not complete partial words or extend the text beyond what is visible, even if it looks like a fragment of a longer phrase or slogan - transcribe only the exact visible characters. If no readable text is visible anywhere in the image, output nothing at all: an empty response, not a description of the image or an explanation of why there is no text.

Results from prompted models depend on the prompt. `scripts/r_llm_sensitivity.py` re-runs Gemini with a second independent run, temperature 0, and a short alternative prompt ("Extract the Tamil text from this image.") to measure that. Gemma was not tested.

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
python scripts/r_asis_ci.py .               # confidence intervals for the ASIS column
python scripts/r_score_sarvam.py .          # Sarvam (added after the paper); writes sarvam_per_image.csv
```

Rater agreement: `build_rater_form.py` builds a shuffled 60-item form and a hidden key; `score_rater_form.py <returned.xlsx>` computes κ with a bootstrap interval. Fixed random seeds are set inside each script.

### Dashboard

```
cd dashboard
npm install
npm run dev
```

Open http://localhost:3000. To save submissions to the shared leaderboard, set `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` in a local `.env.local`. To password-protect the "How It Works" page, set `ABOUT_PAGE_PASSWORD`.

## Limitations

- **The readers are mostly the authors.** Five of the six human readers are on the author team. Annotator-versus-annotator agreement is therefore reported separately from rule-versus-annotator agreement.
- **One independent reader.** The only reader outside the team is a Tamil professor, who rated 60 edit-type items. Confidence intervals on a sample that size are wide.
- **The handwritten sample is small.** There are 64 handwritten pages. Differences of a few points between engines on that set should not be read as a ranking.
- **Two layers are exploratory.** Word validity and visual similarity reached only moderate agreement between readers (κ 0.36 to 0.44), so treat them as descriptive, not validated. The word-validity test also uses a lexicon that does not list every correct Tamil word, so it is a lower bound.
- **Sarvam is a late addition.** It is scored once on the same images but was not part of the paper's analysis. It returned an empty output for 122 of 664 images, which count as complete misses; a separate padded-image retry run exists but is not used, so Sarvam is scored on a single pass.
- **Hosted models change.** Gemini, Gemma, Chandra and Sarvam results are a snapshot from 2026, and the prompt sensitivity of Gemma was not tested.

## Notes

- Sarvam was added after the engine list was fixed, so it is not part of the paper's seven-engine analysis. It is scored on all 664 images for CER, WER and ASIS/DAEP only (`scripts/r_score_sarvam.py`); the three-layer substitution diagnosis was not run for it. Its outputs come from `scripts/run_sarvam.py` and `scripts/run_sarvam_ds.py`, and its markdown output is cleaned the same way as Chandra's before scoring.
- The 191,307-word Tamil lexicon used for word validity was built from words that occur at least twice in 275 books from FreeTamilEBooks. It is embedded in `scripts/run_crutch_v10.py`. If you reuse it, follow the licences of the original books.
- Results from hosted models (Gemini, Gemma, Chandra, Sarvam) are a dated snapshot from 2026 and may change as the models are updated.
- Superseded script versions and early experiments are kept in `scripts/archive/`; `scripts/` holds the current ones.

## Citation

This project is free to use, but if you use the code, the metrics, the benchmark results or the dashboard in your work, please cite it:

```bibtex
@software{thomas2026tamilocrbenchmark,
  author  = {Thomas, Varsha},
  title   = {Tamil OCR Benchmark: a grapheme-aware benchmark, error diagnosis and leaderboard for Tamil OCR},
  year    = {2026},
  doi     = {10.5281/zenodo.25422684},
  url     = {https://github.com/Varsha-Thomas/Tamil-OCR-Benchmark}
}
```

GitHub shows a "Cite this repository" button generated from `CITATION.cff`. Please keep the copyright notice in `LICENSE` when you copy or modify the code.

## Licence

MIT. See [`LICENSE`](LICENSE).
