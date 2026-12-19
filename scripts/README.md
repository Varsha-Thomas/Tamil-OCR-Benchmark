# Scripts map

The scripts were written over several months. The files in this folder are the current ones; superseded versions, early one-off scripts and pilot experiments are kept for the record in [`archive/`](archive/README.md). Run every script from the project root. The expected data layout is in the main README.

## 1. Prepare data

| Script | Purpose |
|---|---|
| `sample_indicstr12_v2.py` | Sample the IndicSTR12 scene-text images |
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
| `run_chandra*.py` | Chandra, a hosted OCR API (key in an environment variable) |
| `run_sarvam.py`, `run_sarvam_ds.py` | Sarvam, a hosted OCR API (key in an environment variable). Added after the paper's engine list was fixed |
| `run_gemini_gemma_self_collected.py`, `run_gemini_gemma_v3.py` | Gemini and Gemma with the fixed transcription prompt (handwritten pages; IndicSTR12) |
| `clean_chandra_output_v2.py`, `clean_sarvam_output.py` | Strip markdown (image links, headings) from raw Chandra and Sarvam output |
| `ocr_output_classifier.py` | Classify each output by script (Tamil only, mixed, Latin, empty, known artifact) |

## 3. Score

| Script | Purpose |
|---|---|
| `run_grapheme_cer_wer_f1_<dataset>.py`, `run_grapheme_cer_wer_f1_final.py` | Grapheme-level CER, WER and reorder/misread F1 per dataset |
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
| `compute_crutch_ratio_v9.py` | Visual-similarity rules for letter pairs (earlier versions are in `archive/`) |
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
| `r_llm_sensitivity.py` | Re-run Gemini with a second run, temperature 0 and a reworded prompt (Gemma was not tested) |
| `r_asis_ci.py` | Bootstrap 95% confidence intervals for the pooled ASIS, and a paired comparison of two engines |
| `r_score_sarvam.py` | Scores Sarvam on all five datasets (CER, WER, F1, ASIS/DAEP) and writes `sarvam_per_image.csv` |
| `r_tesseract_psm_check.py` | Find which Tesseract page-segmentation setting produced saved outputs |

## Archive

`archive/` holds earlier versions of scripts that are still here (`compute_crutch_ratio` v1 to v8, `run_grapheme_cer_wer_f1` v1 to v5, `run_gemini_gemma` v1 and v2 and others), the early single-sample baseline scripts, and the pilot-sample and diagnostic experiments. See [`archive/README.md`](archive/README.md).
