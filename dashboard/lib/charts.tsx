"use client";

// Lightweight, dependency-free SVG chart components for the leaderboard.
// No charting library is used on purpose — this is a small, static-ish
// dataset (7 engines) rendered server-side, so a handful of <svg> helpers
// keep the bundle small and avoid another npm dependency to install.
//
// Conventions followed throughout (see the project's dataviz guidelines):
// - one axis per chart, never dual-axis
// - categorical identity (engine) is color-coded consistently with the rest
//   of the site (lib/engines.ts) and is never color-alone — every mark also
//   carries a text label
// - magnitude (the DAEP heatmap) uses a single sequential hue ramp, never a
//   categorical palette
// - every mark has a styled, floating hover/focus tooltip (lib/charts.tsx ->
//   useChartTooltip/ChartTooltip below) that slides smoothly between marks;
//   it enhances rather than gates — every chart's headline values are also
//   printed as plain text next to or inside the mark

import { useCallback, useRef, useState } from "react";

type TipState = { x: number; y: number; title: string; value: string; swatch?: string } | null;

/** Shared floating-tooltip behavior for every chart below. One tooltip div
 * per chart, positioned over whichever mark is hovered/focused, with a CSS
 * transition doing the "slide" between positions. */
function useChartTooltip() {
  const wrapRef = useRef<HTMLDivElement>(null);
  const [tip, setTip] = useState<TipState>(null);

  const show = useCallback((el: Element, title: string, value: string, swatch?: string) => {
    const wrap = wrapRef.current;
    if (!wrap) return;
    const w = wrap.getBoundingClientRect();
    const r = el.getBoundingClientRect();
    setTip({ x: r.left + r.width / 2 - w.left, y: r.top - w.top, title, value, swatch });
  }, []);
  const hide = useCallback(() => setTip(null), []);

  return { wrapRef, tip, show, hide };
}

function ChartTooltip({ tip }: { tip: TipState }) {
  return (
    <div className="chart-tooltip" style={{ left: tip?.x ?? -9999, top: tip?.y ?? -9999, opacity: tip ? 1 : 0 }}>
      {tip?.swatch && <span className="chart-tooltip-key" style={{ background: tip.swatch }} />}
      <span className="chart-tooltip-title">{tip?.title ?? ""}</span>
      <strong className="chart-tooltip-value">{tip?.value ?? ""}</strong>
    </div>
  );
}

/** A "nice" axis step that always yields a small, bounded number of ticks —
 * a single garbage/hallucinated outlier (CER can run into the hundreds for
 * a tiny reference against a looping prediction) must never blow an axis up
 * into thousands of gridline nodes. */
function niceTicks(max: number, targetCount = 5, hardCap = 10): number[] {
  const safeMax = Number.isFinite(max) && max > 0 ? max : 1;
  const raw = safeMax / targetCount;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const niceNorm = norm < 1.5 ? 1 : norm < 3 ? 2 : norm < 7 ? 5 : 10;
  const step = niceNorm * mag;
  const ticks: number[] = [];
  for (let t = 0; t <= safeMax + step * 1e-6 && ticks.length < hardCap; t += step) {
    ticks.push(Math.round(t * 1000) / 1000);
  }
  return ticks;
}

type CerWerRow = { name: string; label: string; color: string; cer: number; wer: number };

export function CerWerBars({ rows }: { rows: CerWerRow[] }) {
  const { wrapRef, tip, show, hide } = useChartTooltip();
  const max = Math.max(0.05, ...rows.flatMap((r) => [r.cer, r.wer])) * 1.12;
  const rowH = 36;
  const gap = 12;
  const leftPad = 128;
  const rightPad = 54;
  const width = 680;
  const plotW = width - leftPad - rightPad;
  const chartH = rows.length * (rowH + gap) - gap;
  const ticks = niceTicks(max);
  const xOf = (v: number) => leftPad + (Math.min(v, max) / max) * plotW;

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <div className="chart-legend">
        <span className="legend-item">
          <i className="legend-swatch legend-swatch-solid" /> CER (colored by engine)
        </span>
        <span className="legend-item">
          <i className="legend-swatch legend-swatch-muted" /> WER
        </span>
      </div>
      <svg
        viewBox={`0 0 ${width} ${chartH + 28}`}
        className="chart-svg"
        style={{ maxWidth: width }}
        role="img"
        aria-label="Median CER and WER by engine"
      >
        {ticks.map((t) => (
          <g key={t}>
            <line x1={xOf(t)} y1={0} x2={xOf(t)} y2={chartH} className="chart-gridline" />
            <text x={xOf(t)} y={chartH + 18} textAnchor="middle" className="chart-axis-label">
              {t.toFixed(2)}
            </text>
          </g>
        ))}
        {rows.map((r, i) => {
          const y = i * (rowH + gap);
          // A value under ~0.004 rounds to "0.00" and would draw as a
          // 1px-wide sliver that's effectively invisible — show a clear dot
          // marker instead so a perfect/near-perfect score doesn't look like
          // missing data.
          const werZero = r.wer < 0.004;
          const cerZero = r.cer < 0.004;
          const werW = Math.max(1, (r.wer / max) * plotW);
          const cerW = Math.max(1, (r.cer / max) * plotW);
          return (
            <g key={r.name}>
              <text x={leftPad - 10} y={y + rowH / 2 + 4} textAnchor="end" className="chart-row-label">
                {r.label}
              </text>
              {werZero ? (
                <circle
                  cx={leftPad}
                  cy={y + 7}
                  r={5}
                  className="bar-wer-zero chart-mark-dot"
                  tabIndex={0}
                  onMouseEnter={(e) => show(e.currentTarget, r.label, "WER 0.00 — perfect, not missing data")}
                  onFocus={(e) => show(e.currentTarget, r.label, "WER 0.00 — perfect, not missing data")}
                  onMouseLeave={hide}
                  onBlur={hide}
                />
              ) : (
                <rect
                  x={leftPad}
                  y={y + 2}
                  width={werW}
                  height={11}
                  rx={4}
                  className="bar-wer chart-mark"
                  tabIndex={0}
                  onMouseEnter={(e) => show(e.currentTarget, `${r.label} · WER`, r.wer.toFixed(3))}
                  onFocus={(e) => show(e.currentTarget, `${r.label} · WER`, r.wer.toFixed(3))}
                  onMouseLeave={hide}
                  onBlur={hide}
                />
              )}
              <text x={leftPad + (werZero ? 10 : werW + 6)} y={y + 11} className="chart-bar-value">
                {r.wer.toFixed(2)}
              </text>
              {cerZero ? (
                <circle
                  cx={leftPad}
                  cy={y + 23}
                  r={5}
                  className="chart-mark-dot"
                  style={{ fill: r.color }}
                  tabIndex={0}
                  onMouseEnter={(e) => show(e.currentTarget, r.label, "CER 0.00 — perfect, not missing data", r.color)}
                  onFocus={(e) => show(e.currentTarget, r.label, "CER 0.00 — perfect, not missing data", r.color)}
                  onMouseLeave={hide}
                  onBlur={hide}
                />
              ) : (
                <rect
                  x={leftPad}
                  y={y + 18}
                  width={cerW}
                  height={11}
                  rx={4}
                  className="chart-mark"
                  style={{ fill: r.color }}
                  tabIndex={0}
                  onMouseEnter={(e) => show(e.currentTarget, `${r.label} · CER`, r.cer.toFixed(3), r.color)}
                  onFocus={(e) => show(e.currentTarget, `${r.label} · CER`, r.cer.toFixed(3), r.color)}
                  onMouseLeave={hide}
                  onBlur={hide}
                />
              )}
              <text x={leftPad + (cerZero ? 10 : cerW + 6)} y={y + 27} className="chart-bar-value">
                {r.cer.toFixed(2)}
              </text>
            </g>
          );
        })}
      </svg>
      <ChartTooltip tip={tip} />
    </div>
  );
}

type HeatmapRow = { name: string; label: string; values: { key: string; display: string; value: number }[] };

export function DaepHeatmap({ rows }: { rows: HeatmapRow[] }) {
  const { wrapRef, tip, show, hide } = useChartTooltip();
  const cols = rows[0]?.values ?? [];
  const max = Math.max(0.01, ...rows.flatMap((r) => r.values.map((v) => v.value)));
  const cellW = 108;
  const cellH = 36;
  const leftPad = 128;
  const topPad = 26;
  const width = leftPad + cols.length * cellW + 10;
  const height = topPad + rows.length * cellH + 8;

  // single sequential hue ramp: surface-alt -> deep accent blue
  const lo: [number, number, number] = [245, 247, 250];
  const hi: [number, number, number] = [15, 58, 102];
  const colorFor = (v: number) => {
    const t = Math.min(1, v / max);
    const [r, g, b] = lo.map((c, i) => Math.round(c + (hi[i] - c) * t));
    return { bg: `rgb(${r},${g},${b})`, light: t < 0.52 };
  };

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="chart-svg"
        style={{ maxWidth: width }}
        role="img"
        aria-label="Share of reference aksharas falling into each DAEP error category, by engine"
      >
        {cols.map((c, ci) => (
          <text
            key={c.key}
            x={leftPad + ci * cellW + cellW / 2}
            y={16}
            textAnchor="middle"
            className="chart-col-label"
          >
            {c.display}
          </text>
        ))}
        {rows.map((r, ri) => (
          <g key={r.name}>
            <text
              x={leftPad - 10}
              y={topPad + ri * cellH + cellH / 2 + 4}
              textAnchor="end"
              className="chart-row-label"
            >
              {r.label}
            </text>
            {r.values.map((v, ci) => {
              const { bg, light } = colorFor(v.value);
              return (
                <g key={v.key}>
                  <rect
                    x={leftPad + ci * cellW + 3}
                    y={topPad + ri * cellH + 3}
                    width={cellW - 6}
                    height={cellH - 6}
                    rx={6}
                    className="chart-mark"
                    style={{ fill: bg }}
                    tabIndex={0}
                    onMouseEnter={(e) => show(e.currentTarget, `${r.label} · ${v.display}`, `${(v.value * 100).toFixed(1)}%`)}
                    onFocus={(e) => show(e.currentTarget, `${r.label} · ${v.display}`, `${(v.value * 100).toFixed(1)}%`)}
                    onMouseLeave={hide}
                    onBlur={hide}
                  />
                  <text
                    x={leftPad + ci * cellW + cellW / 2}
                    y={topPad + ri * cellH + cellH / 2 + 4}
                    textAnchor="middle"
                    className="chart-cell-label"
                    style={{ fill: light ? "#1a2233" : "#f5f7fa", pointerEvents: "none" }}
                  >
                    {(v.value * 100).toFixed(1)}%
                  </text>
                </g>
              );
            })}
          </g>
        ))}
      </svg>
      <div className="chart-scale-legend">
        <span>0%</span>
        <div className="chart-scale-bar" />
        <span>{(max * 100).toFixed(0)}%+</span>
      </div>
      <ChartTooltip tip={tip} />
    </div>
  );
}

type BoxRow = { name: string; label: string; color: string; values: number[] };

function quantile(sorted: number[], q: number) {
  if (sorted.length === 0) return 0;
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
}

export function CerBoxPlot({ rows }: { rows: BoxRow[] }) {
  const { wrapRef, tip, show, hide } = useChartTooltip();
  const stats = rows.map((r) => {
    const sorted = [...r.values].sort((a, b) => a - b);
    return {
      name: r.name,
      label: r.label,
      color: r.color,
      min: sorted[0] ?? 0,
      q1: quantile(sorted, 0.25),
      median: quantile(sorted, 0.5),
      q3: quantile(sorted, 0.75),
      max: sorted[sorted.length - 1] ?? 0,
      n: sorted.length,
    };
  });

  const max = Math.max(0.1, ...stats.map((s) => s.max)) * 1.08;
  const rowH = 28;
  const gap = 18;
  const leftPad = 128;
  const rightPad = 24;
  const width = 680;
  const plotW = width - leftPad - rightPad;
  const chartH = stats.length * (rowH + gap) - gap;
  const ticks = niceTicks(max);
  const xOf = (v: number) => leftPad + (Math.min(v, max) / max) * plotW;

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <svg
        viewBox={`0 0 ${width} ${chartH + 26}`}
        className="chart-svg"
        style={{ maxWidth: width }}
        role="img"
        aria-label="Spread of per-image CER by engine, public eval sample"
      >
        {ticks.map((t) => (
          <g key={t}>
            <line x1={xOf(t)} y1={0} x2={xOf(t)} y2={chartH} className="chart-gridline" />
            <text x={xOf(t)} y={chartH + 18} textAnchor="middle" className="chart-axis-label">
              {t.toFixed(2)}
            </text>
          </g>
        ))}
        {stats.map((s, i) => {
          const y = i * (rowH + gap) + rowH / 2;
          return (
            <g key={s.name}>
              <text x={leftPad - 10} y={y + 4} textAnchor="end" className="chart-row-label">
                {s.label}
              </text>
              {/* oversized transparent hit-stroke, drawn above the thin visible whisker, so the
                  pointer target is comfortably bigger than the 1.5px painted line */}
              <line
                x1={xOf(s.min)}
                y1={y}
                x2={xOf(s.max)}
                y2={y}
                className="box-whisker"
                style={{ stroke: s.color }}
              />
              <line
                x1={xOf(s.min)}
                y1={y}
                x2={xOf(s.max)}
                y2={y}
                stroke="transparent"
                strokeWidth={16}
                className="chart-hit"
                tabIndex={0}
                onMouseEnter={(e) => show(e.currentTarget, `${s.label} · range`, `${s.min.toFixed(2)}–${s.max.toFixed(2)} (n=${s.n})`, s.color)}
                onFocus={(e) => show(e.currentTarget, `${s.label} · range`, `${s.min.toFixed(2)}–${s.max.toFixed(2)} (n=${s.n})`, s.color)}
                onMouseLeave={hide}
                onBlur={hide}
              />
              <rect
                x={xOf(s.q1)}
                y={y - 9}
                width={Math.max(2, xOf(s.q3) - xOf(s.q1))}
                height={18}
                rx={4}
                className="chart-mark"
                style={{ fill: s.color, opacity: 0.25, stroke: s.color, strokeWidth: 1.5 }}
                tabIndex={0}
                onMouseEnter={(e) => show(e.currentTarget, `${s.label} · IQR`, `${s.q1.toFixed(2)}–${s.q3.toFixed(2)}`, s.color)}
                onFocus={(e) => show(e.currentTarget, `${s.label} · IQR`, `${s.q1.toFixed(2)}–${s.q3.toFixed(2)}`, s.color)}
                onMouseLeave={hide}
                onBlur={hide}
              />
              <line
                x1={xOf(s.median)}
                y1={y - 9}
                x2={xOf(s.median)}
                y2={y + 9}
                stroke="transparent"
                strokeWidth={14}
                className="chart-hit"
                tabIndex={0}
                onMouseEnter={(e) => show(e.currentTarget, `${s.label} · median`, s.median.toFixed(2), s.color)}
                onFocus={(e) => show(e.currentTarget, `${s.label} · median`, s.median.toFixed(2), s.color)}
                onMouseLeave={hide}
                onBlur={hide}
              />
              <line
                x1={xOf(s.median)}
                y1={y - 9}
                x2={xOf(s.median)}
                y2={y + 9}
                style={{ stroke: s.color, strokeWidth: 2.5, pointerEvents: "none" }}
              />
            </g>
          );
        })}
      </svg>
      <ChartTooltip tip={tip} />
    </div>
  );
}

type RadarSeries = { name: string; color: string; values: number[] };

/** Capability-polygon radar chart, 0-100 per axis (higher = better). Used by
 * the Head-to-Head comparison page — axis order in `values` must match
 * `axisLabels`. */
export function RadarChart({ axisLabels, series, max = 100 }: { axisLabels: string[]; series: RadarSeries[]; max?: number }) {
  const { wrapRef, tip, show, hide } = useChartTooltip();
  const [hoverKey, setHoverKey] = useState<string | null>(null);
  const n = axisLabels.length;
  const size = 340;
  const center = size / 2;
  const radius = size / 2 - 60;
  const angleFor = (i: number) => (Math.PI * 2 * i) / n - Math.PI / 2;
  const pointFor = (i: number, value: number): [number, number] => {
    const r = (Math.max(0, Math.min(max, value)) / max) * radius;
    const a = angleFor(i);
    return [center + r * Math.cos(a), center + r * Math.sin(a)];
  };
  const rings = [0.25, 0.5, 0.75, 1];

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <svg viewBox={`0 0 ${size} ${size}`} className="chart-svg radar-svg" style={{ maxWidth: size }} role="img" aria-label="Engine capability comparison">
        {rings.map((f) => {
          const pts = Array.from({ length: n }, (_, i) => {
            const r = radius * f;
            const a = angleFor(i);
            return `${center + r * Math.cos(a)},${center + r * Math.sin(a)}`;
          }).join(" ");
          return <polygon key={f} points={pts} className="radar-ring" />;
        })}
        {axisLabels.map((label, i) => {
          const a = angleFor(i);
          const x2 = center + radius * Math.cos(a);
          const y2 = center + radius * Math.sin(a);
          const lx = center + (radius + 26) * Math.cos(a);
          const ly = center + (radius + 26) * Math.sin(a);
          return (
            <g key={label}>
              <line x1={center} y1={center} x2={x2} y2={y2} className="radar-axis" />
              <text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" className="chart-col-label">
                {label}
              </text>
            </g>
          );
        })}
        {series.map((s) => {
          const pts = s.values.map((v, i) => pointFor(i, v).join(",")).join(" ");
          return (
            <g key={s.name}>
              <polygon points={pts} style={{ fill: s.color, fillOpacity: 0.16, stroke: s.color, strokeWidth: 2 }} />
              {s.values.map((v, i) => {
                const [x, y] = pointFor(i, v);
                const key = `${s.name}-${i}`;
                const active = hoverKey === key;
                const valueText = `${axisLabels[i]}: ${v.toFixed(1)}`;
                return (
                  <g key={i}>
                    <circle
                      cx={x}
                      cy={y}
                      r={active ? 5.5 : 3.5}
                      style={{ fill: s.color, transition: "r 0.15s ease" }}
                    />
                    {/* transparent, oversized hit target — the painted dot above is only
                        7px across, well under the ~24px a pointer can reliably aim at */}
                    <circle
                      cx={x}
                      cy={y}
                      r={13}
                      fill="transparent"
                      className="chart-hit"
                      tabIndex={0}
                      onMouseEnter={(e) => { setHoverKey(key); show(e.currentTarget, s.name, valueText, s.color); }}
                      onFocus={(e) => { setHoverKey(key); show(e.currentTarget, s.name, valueText, s.color); }}
                      onMouseLeave={() => { setHoverKey(null); hide(); }}
                      onBlur={() => { setHoverKey(null); hide(); }}
                    />
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
      <ChartTooltip tip={tip} />
    </div>
  );
}
