import Link from "next/link";
import seed from "@/data/seed-leaderboard.json";
import manifestData from "@/data/eval-manifest.json";
import { getRedis, SUBMISSIONS_KEY } from "@/lib/redis";
import type { LeaderboardEngine, SubmittedEngine, EvalItem } from "@/lib/types";
import { scoreOne } from "@/lib/metrics";
import { ENGINE_ORDER, ENGINE_LABEL, ENGINE_COLOR, ENGINE_GENERATION } from "@/lib/engines";
import { CerWerBars, DaepHeatmap, CerBoxPlot } from "@/lib/charts";
import Highlights from "@/components/Highlights";
import ResultsTable, { type ResultRow } from "@/components/ResultsTable";

export const dynamic = "force-dynamic";

const evalItems = manifestData as unknown as EvalItem[];

const DAEP_COLS: { key: "micro_daep_base" | "micro_daep_matra" | "micro_daep_attach" | "micro_daep_compound"; display: string }[] = [
  { key: "micro_daep_base", display: "Base" },
  { key: "micro_daep_matra", display: "Matra" },
  { key: "micro_daep_attach", display: "Attach" },
  { key: "micro_daep_compound", display: "Compound" },
];

async function getEngines(): Promise<LeaderboardEngine[]> {
  const engines: LeaderboardEngine[] = [...(seed.engines as LeaderboardEngine[])];
  const redis = getRedis();
  if (redis) {
    try {
      // lpush prepends, so index 0 is the newest submission. When the same
      // engine name is submitted more than once (e.g. a fixed re-run after a
      // failed attempt), keep only the first one seen per name here — the
      // newest — rather than letting a later Map.set() for an older,
      // possibly-broken attempt silently overwrite it.
      const submitted = await redis.lrange<SubmittedEngine>(SUBMISSIONS_KEY, 0, -1);
      const byName = new Map<string, SubmittedEngine>();
      for (const row of submitted) {
        if (!byName.has(row.name)) byName.set(row.name, row);
      }
      for (const row of byName.values()) engines.push(row);
    } catch {
      // fall through with seed-only data
    }
  }
  engines.sort((a, b) => a.median_cer - b.median_cer);
  return engines;
}

/** Per-image CER for each of the 7 benchmark engines over the 30-image public
 * eval sample, used only to visualize spread/variance; the headline median
 * numbers above come from the full pooled n=664 corpus, not this sample.
 * Catastrophic images (loop/hallucination failures, CER >= 5.0) are excluded
 * here for the same reason they're excluded from ASIS/DAEP: one hallucinated
 * output against a short reference can run into the hundreds and swamps the
 * axis without telling you anything about the engine's normal spread, its
 * rate is already shown separately in the "Catastrophic rate" column above. */
function buildVarianceRows() {
  return ENGINE_ORDER.map((name) => {
    const scored = evalItems.map((item) => scoreOne(item.predictions[name] ?? "", item.ground_truth));
    return {
      name,
      label: ENGINE_LABEL[name],
      color: ENGINE_COLOR[name],
      values: scored.filter((s) => !s.catastrophic).map((s) => s.cer),
    };
  });
}

export default async function LeaderboardPage() {
  const engines = await getEngines();
  const benchmarkEngines = engines.filter((e) => e.source === "benchmark");
  const fullCorpusEngines = engines.filter((e) => e.source === "benchmark" || e.source === "added");
  const variance = buildVarianceRows();

  const best = engines[0];
  const mostReliable = [...benchmarkEngines].sort((a, b) => a.catastrophic_rate - b.catastrophic_rate)[0];
  const stats = [
    {
      label: "Best overall",
      value: best.label,
      sub: `Median CER ${best.median_cer.toFixed(3)} · ASIS ${(best.micro_asis * 100).toFixed(1)}%`,
      accent: ENGINE_COLOR[best.name],
    },
    {
      label: "Most reliable",
      value: mostReliable.label,
      sub: `Catastrophic rate ${(mostReliable.catastrophic_rate * 100).toFixed(2)}%, rarely loops or hallucinates`,
      accent: ENGINE_COLOR[mostReliable.name],
    },
    {
      label: "The corpus",
      value: "664 images",
      sub: "5 datasets · 7 paper engines + 1 added later · 30-image public eval slice",
    },
  ];

  const resultRows: ResultRow[] = engines.map((e) => ({
    key: e.name + ("submitted_at" in e ? e.submitted_at : ""),
    name: e.name,
    label: e.label,
    color: ENGINE_COLOR[e.name] ?? "#8893a6",
    generation: ENGINE_GENERATION[e.name],
    source: e.source,
    median_cer: e.median_cer,
    median_wer: e.median_wer,
    catastrophic_rate: e.catastrophic_rate,
    n: e.n,
  }));

  return (
    <>
      <h1>Tamil OCR Leaderboard</h1>
      <p className="subtitle">
        Grapheme-cluster-aware CER/WER on a stratified, real-world Tamil document corpus, handwritten words,
        scene text, printed and synthetic degradations. Lower median CER is better. Submit your own API-backed
        engine from the{" "}
        <Link href="/submit" style={{ color: "var(--accent)", fontWeight: 600 }}>
          Submit a Model
        </Link>{" "}
        page to see it appear here, or read{" "}
        <Link href="/about" style={{ color: "var(--accent)", fontWeight: 600 }}>
          How It Works
        </Link>{" "}
        for the full formulation and evaluation method.
      </p>

      <Highlights stats={stats} />

      <h2>Median CER &amp; WER by engine</h2>
      <p className="subtitle">
        A score of 0.00 (drawn as a small dot rather than a bar) means a perfect or near-perfect median match,
        not missing data. Gemini's 0.00/0.00 means more than half its 664 outputs were exact matches to ground
        truth.
      </p>
      <div className="card">
        <CerWerBars
          rows={fullCorpusEngines.map((e) => ({
            name: e.name,
            label: e.label,
            color: ENGINE_COLOR[e.name] ?? "#8893a6",
            cer: e.median_cer,
            wer: e.median_wer,
          }))}
        />
      </div>
      {engines.length > fullCorpusEngines.length && (
        <p className="hint" style={{ marginTop: -10, marginBottom: 20 }}>
          Chart shows the seven paper-benchmark engines plus Sarvam, all scored on the same full n=664 corpus.
          Sarvam was added after the paper's engine list was fixed, so it is not part of the paper's analysis.
          Community submissions (scored on the smaller 30-image public set, not directly comparable) appear
          only in the table below.
        </p>
      )}

      <h2>Full results</h2>
      <ResultsTable rows={resultRows} />

      <h2>Error decomposition: F1 (reorder/misread) + Akshara-level ASIS/DAEP</h2>
      <table>
        <thead>
          <tr>
            <th>Engine</th>
            <th className="num">F1 (reorder)</th>
            <th className="num">F1 (misread)</th>
            <th className="num">ASIS</th>
            <th className="num">DAEP base</th>
            <th className="num">DAEP matra</th>
            <th className="num">DAEP attach</th>
            <th className="num">DAEP compound</th>
          </tr>
        </thead>
        <tbody>
          {engines.map((e) => (
            <tr key={"daep-" + e.name + ("submitted_at" in e ? e.submitted_at : "")}>
              <td>
                <span className="engine-dot" style={{ background: ENGINE_COLOR[e.name] ?? "var(--ink-muted)" }} />
                {e.label}
              </td>
              <td className="num">{e.median_f1_reorder.toFixed(4)}</td>
              <td className="num">{e.median_f1_misread.toFixed(4)}</td>
              <td className="num" style={{ fontWeight: 600 }}>{(e.micro_asis * 100).toFixed(1)}%</td>
              <td className="num">{(e.micro_daep_base * 100).toFixed(1)}%</td>
              <td className="num">{(e.micro_daep_matra * 100).toFixed(1)}%</td>
              <td className="num">{(e.micro_daep_attach * 100).toFixed(1)}%</td>
              <td className="num">{(e.micro_daep_compound * 100).toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>DAEP error-category heatmap</h2>
      <p className="subtitle">
        Where each engine's akshara-level errors actually land, darker means a bigger share of reference aksharas
        fell into that category. Paper-benchmark engines plus Sarvam (added after the paper), all on the full corpus.
      </p>
      <div className="card">
        <DaepHeatmap
          rows={fullCorpusEngines.map((e) => ({
            name: e.name,
            label: e.label,
            values: DAEP_COLS.map((c) => ({ key: c.key, display: c.display, value: e[c.key] })),
          }))}
        />
      </div>

      <h2>Per-image CER variance</h2>
      <p className="subtitle">
        Box plot of per-image CER across the 30-image public eval sample (not the full n=664 corpus), shows how
        consistent, or how volatile, each engine is from one image to the next, rather than just its median.
        Box = interquartile range, tick = median, whisker = min–max range. Catastrophic images are excluded here
        (same rationale as ASIS/DAEP above), see the "Catastrophic rate" column for how often each engine
        hallucinates or loops outright.
      </p>
      <div className="card">
        <CerBoxPlot rows={variance} />
      </div>

      <h2>Methodology</h2>
      <div className="card">
        <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          <strong>CER</strong>: Tamil grapheme-cluster-level edit distance ÷ reference length (an akshara's matra
          and virama marks count as part of one cluster, not separate codepoints).{" "}
          <strong>WER</strong>: word-level edit distance ÷ reference word count.{" "}
          <strong>Headline number = median per-image score</strong>, not a raw average, so a single
          runaway/garbage output doesn't dominate. <strong>Catastrophic rate</strong> = share of images flagged as
          a loop/hallucination failure or with CER ≥ 5.0.
        </p>
        <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", lineHeight: 1.6 }}>
          <strong>F1 (reorder) / F1 (misread)</strong>: the same grapheme-level CER, decomposed into two parts,
          "reorder" is a substitution where the base letter was recognized correctly but the matra/vowel-sign was
          not, "misread" is everything else. The two always sum to the median CER above.{" "}
          <strong>ASIS</strong> (Akshara Structural Integrity Score): the share of reference <em>aksharas</em>,
          whole orthographic syllables, so a consonant conjunct like க்ஷ counts as one unit, not two, that came
          through completely intact. <strong>DAEP</strong> (Decomposed Akshara Error Profile) splits every
          non-intact akshara into exactly one category: <em>base</em> (wrong consonant/conjunct, matra fine),{" "}
          <em>matra</em> (right consonant, wrong vowel sign), <em>attach</em> (same components, wrong order/
          attachment), or <em>compound</em> (more than one of these at once, including every full deletion). ASIS
          and the four DAEP shares are computed "micro", summed in counts across every image first, then divided
          once, matching the project's own aggregation.
        </p>
        <p style={{ margin: 0, color: "var(--ink-muted)", fontSize: 13, lineHeight: 1.6 }}>
          The seven "paper benchmark" rows are the full pooled results across all five project datasets (n=664),
          computed directly from the project's own per-image result files. The "added after paper" row (Sarvam) is
          scored the same way on the same 664 images, but only for CER, WER, F1 and ASIS/DAEP, not the paper's
          error diagnosis. "community submission" rows are scored
          live, on request, against the smaller public eval set below, using the identical formulas. Note: across
          all 664 images and all 7 engines, F1 (reorder) and DAEP attach both come out to exactly 0 for every
          engine, every observed error turned out to be a genuine misread/structural break rather than a pure
          matra or attachment slip. Both columns are kept because they're part of the project's core metric set,
          and a future engine (or dataset) could show a nonzero value. Full formulas and worked examples are on
          the <Link href="/about" style={{ color: "var(--accent)", fontWeight: 600 }}>How It Works</Link> page.
        </p>
      </div>
    </>
  );
}
