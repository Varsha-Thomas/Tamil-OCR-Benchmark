# Scripts map

The scripts were written over several months, so older versions (`_v2`, `_v3`, ...) are kept as history. **When a script exists in several versions, the highest version number is the current one.** Run every script from the project root. The expected data layout is in the main README.

## 1. Prepare data

| Script | Purpose |
|---|---|
| `sample_indicstr12.py`, `sample_indicstr12_v2.py` | Sample the IndicSTR12 scene-text images (v2 is current) |
| `build_hw_ground_truth.py` | Sample 100 handwritten-word images (seed 42) and write their `ground_truth.tsv` |
| `build_synr_ground_truth.py` | Write the ground truth for the synthetic Tamil text set |
| `pad_images.py` | Pad the small IndicSTR12 crops with a border (`images_padded/`) for engines that need a minimum size |
| `get_correct_refs.py` | Small helper that prints reference text for chosen image names, for spot checks |
| `tag_degradation_self_collected.py` | Tag the handwritten pages by image degradation |
| `add_whatsapp_corpus.py` | Add extra photographed images from a WhatsApp export (zip) to the dataset folders |
| `sample_paddleocr_mixed.py` | Sample PaddleOCR outputs classified as mixed-script, for manual inspection |

## 2. Run the engines and clean the output

| Script | Purpose |
|---|---|
| `run_tesseract_*.py`, `run_easyocr*.py`, `run_surya_*.py`, `run_paddleocr*.py` | The local engines. `*_self_collected` is for the handwritten pages, `*_indicstr12*` for IndicSTR12 |
| `run_chandra*.py`, `run_sarvam*.py` | Hosted OCR APIs (keys in environment variables) |
| `run_gemini_gemma*.py` | Gemini and Gemma with the fixed transcription prompt (`_v3` is current for IndicSTR12) |
| `clean_chandra_output_v2.py`, `clean_sarvam_output.py` | Strip markdown (image links, headings) from raw Chandra and Sarvam output |
| `extract_surya.py` | Early one-off: pull the text out of a Surya results file for a single test image |
| `ocr_output_classifier.py` | Classify each output by script (Tamil only, mixed, Latin, empty, known artifact) |

## 3. Score

| Script | Purpose |
|---|---|
| `run_grapheme_cer_wer_f1_<dataset>.py` | Grapheme-level CER, WER and reorder/misread F1 per dataset (the `_final` and per-dataset files are current; `_v2` to `_v5` are earlier versions) |
| `cer.py`, `compute_cer_wer.py`, `diff_ocr_outputs.py` | Early baseline scoring on a single sample line (before the per-dataset scripts) |
| `analyze_all_datasets.py` | Classify every engine output by script across the datasets |
| `compare_engines_scenetext.py` | Compare the engines on the scene-text images |

## 4. Akshara structure

| Script | Purpose |
|---|---|
| `run_asis_daep_v2.py` | ASIS and DAEP: the share of aksharas read intact and the split of the rest into base, matra, attach and compound errors. `run_asis_daep.py` is the first version and is imported by v2 |

## 5. Substitution census (three-layer diagnosis)

| Script | Purpose |
|---|---|
| `run_f3_confusion_extend.py` | Align each output with the reference and collect substitutions |
| `compute_crutch_ratio_v9.py` | Visual-similarity rules for letter pairs (v2 to v8 are earlier versions) |
| `run_crutch_v10.py` | The final census: classifies **every** substitution by script, edit type and word validity. It embeds the 191,307-word lexicon, which is why the file is large |

## 6. Analyses

| Script | Purpose |
|---|---|
| `r3_2_threshold.py` | How sensitive the CER >= 5 exclusion rule is |
| `r3_ci_engine_results.py` | Bootstrap 95% confidence intervals for the error rates |
| `r3_4_bootstrap.py` | Cohen's kappa with a bootstrap interval for two label columns |
| `r3_6_fairness.py`, `r3_6b_substitution_rate.py` | Effect of empty outputs on rankings |
| `r3_7_postcorrection.py`, `r3_7b_cv_corrector.py` | One-letter lexicon corrector, including a leave-one-dataset-out version |
| `build_rater_form.py`, `score_rater_form.py` | Build a shuffled 60-item form for an independent reader and score the returned form |
| `r_llm_sensitivity.py` | Re-run Gemini and Gemma with a second run, temperature 0 and a reworded prompt |
| `r_tesseract_psm_check.py` | Find which Tesseract page-segmentation setting produced saved outputs |

## Earlier experiments

`build_crutch_ratio_pilot_sample*.py`, `build_f4_extension_pilot_sample.py`, `build_indicstr12_pilot_sample.py`, `calibrate_plausibility_threshold.py`, `run_c3_f2_f3_surya_diag.py`, `run_f2_matthews_phi.py` and `run_f3_confusion_extend-1.py` are pilot samples and earlier analysis steps, kept for the record.
