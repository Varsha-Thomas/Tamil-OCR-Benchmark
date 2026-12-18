"use client";

import { useMemo, useState } from "react";
import { RadarChart } from "@/lib/charts";

export type EngineProfile = {
  name: string;
  label: string;
  color: string;
  axes: { accuracy: number; wordAccuracy: number; asis: number; reliability: number; consistency: number };
  raw: {
    median_cer: number;
    median_wer: number;
    micro_asis: number;
    catastrophic_rate: number;
    daep_compound: number;
    n: number;
  };
};

const AXIS_ORDER: (keyof EngineProfile["axes"])[] = ["accuracy", "wordAccuracy", "asis", "reliability", "consistency"];
const AXIS_LABEL: Record<string, string> = {
  accuracy: "Accuracy",
  wordAccuracy: "Word Accuracy",
  asis: "ASIS",
  reliability: "Reliability",
  consistency: "Consistency",
};

export default function HeadToHead({ profiles }: { profiles: EngineProfile[] }) {
  const sorted = useMemo(() => [...profiles].sort((a, b) => b.axes.accuracy - a.axes.accuracy), [profiles]);
  const [selected, setSelected] = useState<string[]>(sorted.slice(0, 2).map((p) => p.name));

  const selectedProfiles = selected.map((n) => profiles.find((p) => p.name === n)).filter((p): p is EngineProfile => !!p);
  const available = sorted.filter((p) => !selected.includes(p.name));

  function addEngine(name: string) {
    if (!name || selected.includes(name) || selected.length >= 4) return;
    setSelected((s) => [...s, name]);
  }
  function removeEngine(name: string) {
    setSelected((s) => (s.length <= 1 ? s : s.filter((n) => n !== name)));
  }

  const series = selectedProfiles.map((p) => ({
    name: p.label,
    color: p.color,
    values: AXIS_ORDER.map((k) => p.axes[k]),
  }));

  return (
    <div>
      <div className="search-filter-bar">
        <div className="filter-chips">
          {selectedProfiles.map((p) => (
            <span key={p.name} className="filter-chip active engine-chip">
              <i className="engine-dot" style={{ background: p.color }} />
              {p.label}
              {selected.length > 1 && (
                <button
                  type="button"
                  className="chip-remove"
                  onClick={() => removeEngine(p.name)}
                  aria-label={`Remove ${p.label}`}
                >
                  ×
                </button>
              )}
            </span>
          ))}
        </div>
        {selected.length < 4 && available.length > 0 && (
          <select
            className="search-input"
            style={{ maxWidth: 220, flex: "0 0 auto" }}
            value=""
            onChange={(e) => addEngine(e.target.value)}
            aria-label="Add engine to comparison"
          >
            <option value="" disabled>
              + Add engine…
            </option>
            {available.map((p) => (
              <option key={p.name} value={p.name}>
                {p.label}
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="card">
        <RadarChart axisLabels={AXIS_ORDER.map((k) => AXIS_LABEL[k])} series={series} />
      </div>

      <div className="compare-grid">
        {selectedProfiles.map((p) => (
          <div className="card compare-card" key={p.name} style={{ borderTopColor: p.color }}>
            <div className="compare-card-head">
              <span className="engine-dot" style={{ background: p.color }} />
              {p.label}
            </div>
            <div className="compare-row">
              <span>Median CER</span>
              <strong>{p.raw.median_cer.toFixed(3)}</strong>
            </div>
            <div className="compare-row">
              <span>Median WER</span>
              <strong>{p.raw.median_wer.toFixed(3)}</strong>
            </div>
            <div className="compare-row">
              <span>ASIS</span>
              <strong>{(p.raw.micro_asis * 100).toFixed(1)}%</strong>
            </div>
            <div className="compare-row">
              <span>Catastrophic rate</span>
              <strong>{(p.raw.catastrophic_rate * 100).toFixed(2)}%</strong>
            </div>
            <div className="compare-row">
              <span>DAEP compound</span>
              <strong>{(p.raw.daep_compound * 100).toFixed(1)}%</strong>
            </div>
            <div className="compare-row">
              <span>n</span>
              <strong>{p.raw.n}</strong>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
