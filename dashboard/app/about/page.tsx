import Link from "next/link";

export default function AboutPage() {
  return (
    <>
      <h1>How It Works</h1>
      <p className="subtitle">
        What this benchmark measures, why it's built this way, and exactly how every number on the{" "}
        <Link href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>
          leaderboard
        </Link>{" "}
        is computed.
      </p>

      <h2>Overview</h2>
      <div className="card">
        <p style={{ margin: 0, color: "var(--ink-secondary)", lineHeight: 1.7 }}>
          Most OCR benchmarks score one metric, plain character error rate, on one kind of document. Tamil text
          makes that misleading: a matra (vowel sign) or virama attaches to its base consonant to form a single
          orthographic syllable, an <em>akshara</em>, so an engine that gets the consonant right but the vowel
          sign wrong is making a very different mistake from one that reads the wrong letter entirely. Collapsing
          both into "one character error" hides exactly the failure mode that matters most for a script like
          Tamil. This project scores seven OCR engines, commercial, open-source, and VLM-based, across five
          real-world Tamil datasets (handwritten words, scene text, self-collected handwritten samples, and two
          synthetic generations) at both the grapheme level and the akshara level, and keeps every one of those
          numbers visible rather than reducing it to a single score.
        </p>
      </div>

      <h2>The corpus</h2>
      <table>
        <thead>
          <tr>
            <th>Dataset</th>
            <th>What it is</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Handwritten words</td>
            <td>Isolated handwritten Tamil word images (IIIT-INDIC-HW-WORDS-Tamil).</td>
          </tr>
          <tr>
            <td>IndicSTR12 (scene text)</td>
            <td>Cropped scene-text word images, signage, labels, photographed text.</td>
          </tr>
          <tr>
            <td>Self-collected handwritten</td>
            <td>Handwritten samples collected directly for this project, outside any existing dataset.</td>
          </tr>
          <tr>
            <td>Synthetic (IndicSTR-style)</td>
            <td>Synthetically rendered words matching the IndicSTR12 generation style.</td>
          </tr>
          <tr>
            <td>Synthetic (rendered fonts)</td>
            <td>Words rendered across a range of Tamil fonts at varying weights/sizes.</td>
          </tr>
        </tbody>
      </table>
      <p className="hint" style={{ marginTop: 10 }}>
        Pooled across all five datasets: <strong>n = 664</strong> images (663 for one engine with one unparseable
        response), each scored by all seven engines. Sarvam, added after the paper's engine list was fixed, is scored on the same 664 images but is not part of the paper's analysis. A 30-image stratified slice of this same corpus is public,
        see the <Link href="/dataset" style={{ color: "var(--accent)", fontWeight: 600 }}>Dataset Viewer</Link>
        , and is also what any newly submitted model is scored against.
      </p>

      <h2>Formulation</h2>

      <h3 style={{ fontSize: 15, margin: "20px 0 8px", color: "var(--ink-primary)" }}>
        Grapheme-cluster CER &amp; word-level WER
      </h3>
      <div className="card">
        <div className="formula-box">CER = (S + D + I) / N</div>
        <p style={{ margin: "10px 0 0", color: "var(--ink-secondary)", lineHeight: 1.6, fontSize: 14 }}>
          S, D, I are substitutions, deletions and insertions from a Levenshtein alignment, but computed over{" "}
          <strong>Tamil grapheme clusters</strong>, not raw Unicode codepoints, so a base letter plus its matra
          and/or virama counts as one unit, N. WER is the same formula over whitespace-delimited words instead of
          grapheme clusters. Predictions and references are normalized first (smart quotes, markdown artifacts,
          zero-width characters, danda punctuation, and whitespace-only differences are not counted as errors).
        </p>
      </div>

      <h3 style={{ fontSize: 15, margin: "20px 0 8px", color: "var(--ink-primary)" }}>
        F1 (reorder) / F1 (misread)
      </h3>
      <div className="card">
        <div className="formula-box">
          reorder = reorder_count / N&nbsp;&nbsp;·&nbsp;&nbsp;misread = misread_count / N&nbsp;&nbsp;·&nbsp;&nbsp;
          reorder + misread = CER
        </div>
        <p style={{ margin: "10px 0 0", color: "var(--ink-secondary)", lineHeight: 1.6, fontSize: 14 }}>
          Every substitution is classified by splitting both the hypothesis and reference cluster into base
          letter + matra: same base, different matra → <strong>reorder</strong> (the engine read the consonant
          correctly but slipped on the vowel sign); anything else → <strong>misread</strong>. Deletions and
          insertions always count as misread (there's no base/matra to compare against nothing). The two shares
          always sum back to the plain CER above, this is a decomposition of CER, not a separate score.
        </p>
      </div>

      <h3 style={{ fontSize: 15, margin: "20px 0 8px", color: "var(--ink-primary)" }}>ASIS &amp; DAEP (akshara-level)</h3>
      <div className="card">
        <div className="formula-box">
          ASIS = A_intact / A_total&nbsp;&nbsp;·&nbsp;&nbsp;DAEP_c = (count of non-intact aksharas in category c) /
          A_total
        </div>
        <p style={{ margin: "10px 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6, fontSize: 14 }}>
          An <em>akshara</em> is segmented as the orthographic syllable Tamil speakers actually read as one unit,
          a virama-joined conjunct like க்ஷ is one akshara, not two separate consonants. For every reference
          akshara, the aligned hypothesis akshara is classified as intact, or as exactly one error category:
        </p>
        <table style={{ marginBottom: 10 }}>
          <thead>
            <tr>
              <th>Category</th>
              <th>Meaning</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>base</strong></td>
              <td>Wrong consonant/conjunct; vowel sign (matra) is fine.</td>
            </tr>
            <tr>
              <td><strong>matra</strong></td>
              <td>Consonant is right; the vowel sign is wrong.</td>
            </tr>
            <tr>
              <td><strong>attach</strong></td>
              <td>Same components present, wrong order/attachment (an anagram of the right akshara).</td>
            </tr>
            <tr>
              <td><strong>compound</strong></td>
              <td>More than one of the above at once, including every full deletion (nothing to compare).</td>
            </tr>
          </tbody>
        </table>
        <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6, fontSize: 14 }}>
          <strong>Worked example</strong> (from the project's own validation set): hypothesis{" "}
          <span style={{ fontFamily: "ui-monospace, Menlo, monospace" }}>அக்சரம்</span> against reference{" "}
          <span style={{ fontFamily: "ui-monospace, Menlo, monospace" }}>அக்ஷரம்</span> → ASIS = 75% (3 of 4
          aksharas intact), with the one broken akshara classified as <strong>base</strong> (க்ஷ misread as ச,
          matra unaffected).
        </p>
        <p style={{ margin: 0, color: "var(--ink-muted)", fontSize: 13, lineHeight: 1.6 }}>
          ASIS and the four DAEP shares are aggregated <strong>"micro"</strong>, every akshara's outcome is
          summed across all images first, then divided once, and any image already flagged catastrophic (CER ≥
          5.0, or a detected repeat/loop failure) is excluded first, since a hallucinating output corrupts
          akshara segmentation far more badly than it corrupts plain CER. Insertions are never given a DAEP
          category, since there's no reference akshara to compare them against, this is a known, documented
          limitation of the scoring, not a bug.
        </p>
      </div>

      <h2>Evaluation method</h2>
      <div className="card">
        <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          <strong>Median, not mean.</strong> Every headline number on the leaderboard is the median across
          per-image scores, so a single hallucinating or empty response can't single-handedly drag an otherwise
          decent engine's score around.
        </p>
        <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          <strong>Catastrophic-failure detection.</strong> Outputs are flagged independently of the raw CER number
          when they show a repeated tail word/character/block loop, a length explosion relative to the reference,
          or a plain CER ≥ 5.0. Flagged images are counted in "catastrophic rate" and excluded from the ASIS/DAEP
          aggregation, but still contribute to the median CER/WER (median is already robust to them).
        </p>
        <p style={{ margin: 0, color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          <strong>Honesty over tidiness.</strong> Across the full corpus and all seven engines, F1 (reorder) and
          DAEP (attach) both come out to exactly 0, every observed error turned out to be a genuine misread or
          structural break, never a pure vowel-sign slip or component reordering with everything else intact.
          That's reported as a real finding on the leaderboard page rather than quietly dropped, because it could
          reflect either a genuine property of this corpus or a classifier edge case worth someone's attention,
          and a future engine or dataset might break the pattern.
        </p>
      </div>

      <h2>Submitting a model</h2>
      <div className="card">
        <p style={{ margin: 0, color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          The <Link href="/submit" style={{ color: "var(--accent)", fontWeight: 600 }}>Submit a Model</Link> page
          runs your HTTP(S) OCR API against the same 30-image public eval set and scores it with these exact
          formulas, server-side. A result only joins the public leaderboard once it's been verified this way, a
          self-reported local score from the{" "}
          <Link href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>
            downloadable CLI
          </Link>{" "}
          is never accepted, so the board can't be gamed by a doctored local run.
        </p>
      </div>
    </>
  );
}
