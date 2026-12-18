import Link from "next/link";
import seed from "@/data/seed-leaderboard.json";
import manifestData from "@/data/eval-manifest.json";
import type { EvalItem, LeaderboardEngine } from "@/lib/types";
import { scoreOne } from "@/lib/metrics";
import { ENGINE_ORDER, ENGINE_LABEL, ENGINE_COLOR } from "@/lib/engines";
import HeadToHead, { type EngineProfile } from "@/components/HeadToHead";

const evalItems = manifestData as unknown as EvalItem[];

function quantile(sorted: number[], q: number) {
  if (sorted.length === 0) return 0;
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
}

function buildEngineProfiles(): EngineProfile[] {
  const seedEngines = seed.engines as LeaderboardEngine[];
  return ENGINE_ORDER.map((name) => {
    const e = seedEngines.find((x) => x.name === name)!;
    const scored = evalItems.map((item) => scoreOne(item.predictions[name] ?? "", item.ground_truth));
    const cers = scored
      .filter((s) => !s.catastrophic)
      .map((s) => s.cer)
      .sort((a, b) => a - b);
    const iqr = cers.length ? quantile(cers, 0.75) - quantile(cers, 0.25) : 0;
    return {
      name,
      label: ENGINE_LABEL[name],
      color: ENGINE_COLOR[name],
      axes: {
        accuracy: Math.max(0, 100 - Math.min(100, e.median_cer * 100)),
        wordAccuracy: Math.max(0, 100 - Math.min(100, e.median_wer * 100)),
        asis: e.micro_asis * 100,
        reliability: Math.max(0, 100 - Math.min(100, e.catastrophic_rate * 100)),
        consistency: Math.max(0, 100 * (1 - Math.min(1, iqr))),
      },
      raw: {
        median_cer: e.median_cer,
        median_wer: e.median_wer,
        micro_asis: e.micro_asis,
        catastrophic_rate: e.catastrophic_rate,
        daep_compound: e.micro_daep_compound,
        n: e.n,
      },
    };
  });
}

export default function HeadToHeadPage() {
  const profiles = buildEngineProfiles();

  return (
    <>
      <h1>Head-to-Head Comparison</h1>
      <p className="subtitle">
        Pick 2–4 of the 7 paper-benchmark engines to contrast as capability polygons, side by side.
      </p>

      <HeadToHead profiles={profiles} />

      <p className="hint" style={{ marginTop: 16, maxWidth: "70ch" }}>
        Every axis is 0–100, higher is better, derived from the pooled n=664 corpus: <strong>Accuracy</strong> =
        100 − median CER×100; <strong>Word Accuracy</strong> = 100 − median WER×100; <strong>ASIS</strong> is the
        akshara-level structural integrity score as-is; <strong>Reliability</strong> = 100 − catastrophic rate×100;{" "}
        <strong>Consistency</strong> comes from how tight each engine's per-image CER spread is on the 30-image
        public eval sample (narrower interquartile range → higher score) — the same data behind the{" "}
        <Link href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>
          variance box plot
        </Link>{" "}
        on the leaderboard. Full formulas are on the{" "}
        <Link href="/about" style={{ color: "var(--accent)", fontWeight: 600 }}>
          How It Works
        </Link>{" "}
        page.
      </p>
    </>
  );
}
