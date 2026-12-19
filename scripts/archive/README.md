# Archive

Earlier work kept for the record. Nothing in the current pipeline depends on these files.

| Files | What they are |
|---|---|
| `compute_crutch_ratio.py`, `_v2` to `_v8` | Earlier versions of the visual-similarity rules. `scripts/compute_crutch_ratio_v9.py` is current |
| `run_grapheme_cer_wer_f1.py`, `_v2` to `_v5` | Earlier versions of the grapheme CER / WER / F1 scorer. The per-dataset scripts in `scripts/` are current |
| `run_gemini_gemma.py`, `run_gemini_gemma_v2.py` | Earlier versions of the Gemini and Gemma runner. The first version used a different, shorter prompt |
| `clean_chandra_output.py`, `run_chandra.py`, `run_paddleocr_batch.py`, `run_paddleocr_batch_v3.py`, `run_surya_indicstr12.py`, `run_tesseract_indicstr12.py`, `sample_indicstr12.py` | Earlier versions of scripts that have a newer version in `scripts/` |
| `cer.py`, `compute_cer_wer.py`, `diff_ocr_outputs.py`, `extract_surya.py` | Early baseline scoring and one-off helpers from the first single-image tests |
| `build_crutch_ratio_pilot_sample*.py`, `build_f4_extension_pilot_sample.py`, `build_indicstr12_pilot_sample.py`, `calibrate_plausibility_threshold.py` | Builders for the pilot samples used in earlier rating rounds |
| `run_c3_f2_f3_surya_diag.py`, `run_f2_matthews_phi.py`, `run_f3_confusion_extend-1.py` | Diagnostics and an earlier copy of the substitution-census script |

Some of these import each other, and a few import `run_asis_daep.py`, which stays in `scripts/`. To run one from the project root, put both folders on the import path:

```
set PYTHONPATH=scripts;scripts\archive
python scripts\archive\compute_crutch_ratio_v8.py
```

(On macOS or Linux use `export PYTHONPATH=scripts:scripts/archive`.)
