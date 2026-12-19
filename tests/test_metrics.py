"""Tests for the core metrics, using small Tamil examples that can be checked by hand.

Run from the project root:  pytest
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import run_grapheme_cer_wer_f1_self_collected as cer_mod   # CER, WER, reorder / misread F1
import run_asis_daep_v2 as asis_mod            # ASIS and DAEP

REF = "தமிழ்"  # 3 grapheme clusters: த | மி | ழ்  (5 Unicode code points)


def test_grapheme_clusters_keep_vowel_signs_and_viramas_attached():
    assert cer_mod.grapheme_clusters(REF) == ["த", "மி", "ழ்"]
    assert len("கி") == 2                                  # 2 code points ...
    assert len(cer_mod.grapheme_clusters("கி")) == 1       # ... but 1 cluster


def test_identical_text_is_perfect():
    r = cer_mod.score_pair(REF, REF)
    assert r["cer"] == 0.0 and r["wer"] == 0.0
    a = asis_mod.score_asis_daep_v2(REF, REF)
    assert a["asis"] == 1.0 and a["a_total"] == 3


def test_cer_counts_clusters_not_code_points():
    # one wrong vowel sign on one cluster is ONE substitution out of one cluster
    r = cer_mod.score_pair("கி", "கு")
    assert r["sub"] == 1 and r["cer"] == 1.0


def test_cer_counts_a_missing_virama_as_one_cluster_error():
    # ழ் -> ழ : one of three clusters is wrong
    r = cer_mod.score_pair(REF, "தமிழ")
    assert r["cer"] == pytest.approx(1 / 3)


def test_empty_output_is_all_deletions():
    r = cer_mod.score_pair(REF, "")
    assert r["del"] == 3 and r["cer"] == 1.0
    assert asis_mod.score_asis_daep_v2(REF, "")["asis"] == 0.0


def test_wer_is_per_word():
    assert cer_mod.score_pair("அ ஆ இ", "அ ஆ")["wer"] == pytest.approx(1 / 3)


def test_asis_is_the_share_of_intact_aksharas():
    # 2 of the 3 aksharas survive, so ASIS = 2/3
    a = asis_mod.score_asis_daep_v2(REF, "தமிழ")
    assert a["a_total"] == 3 and a["a_intact"] == 2
    assert a["asis"] == pytest.approx(2 / 3)


def test_daep_blames_the_right_part_of_the_akshara():
    # same vowel sign, different consonant -> a base error
    base_err = asis_mod.score_asis_daep_v2("கு", "டு")
    assert base_err["daep_counts"]["base"] == 1 and base_err["asis"] == 0.0
    # same consonant, different vowel sign -> a matra error
    matra_err = asis_mod.score_asis_daep_v2("கு", "கி")
    assert matra_err["daep_counts"]["matra"] == 1


def test_a_deleted_akshara_counts_as_compound():
    a = asis_mod.score_asis_daep_v2("கு", "")
    assert a["daep_counts"]["compound"] == 1
