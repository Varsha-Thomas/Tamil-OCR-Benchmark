"use client";

import { useMemo, useState } from "react";

export type ResultRow = {
  key: string;
  name: string;
  label: string;
  color: string;
  generation?: string;
  source: "benchmark" | "added" | "submission" | "local";
  median_cer: number;
  median_wer: number;
  catastrophic_rate: number;
  n: number;
};

type SortKey = "label" | "median_cer" | "median_wer" | "catastrophic_rate" | "n";

const COLUMNS: { key: SortKey; display: string; align: "left" | "num" }[] = [
  { key: "label", display: "Engine", align: "left" },
  { key: "median_cer", display: "Median CER", align: "num" },
  { key: "median_wer", display: "Median WER", align: "num" },
  { key: "catastrophic_rate", display: "Catastrophic rate", align: "num" },
  { key: "n", display: "n", align: "num" },
];

export default function ResultsTable({ rows }: { rows: ResultRow[] }) {
  const [query, setQuery] = useState("");
  const [sourceFilter, setSourceFilter] = useState<"all" | "benchmark" | "added" | "submission" | "local">("all");
  const [sortKey, setSortKey] = useState<SortKey>("median_cer");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = rows.filter((r) => {
      if (sourceFilter !== "all" && r.source !== sourceFilter) return false;
      if (q && !r.label.toLowerCase().includes(q)) return false;
      return true;
    });
    const sorted = [...filtered].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      const cmp = typeof av === "string" ? av.localeCompare(bv as string) : (av as number) - (bv as number);
      return sortDir === "asc" ? cmp : -cmp;
    });
    return sorted;
  }, [rows, query, sourceFilter, sortKey, sortDir]);

  function onSort(key: SortKey) {
    if (key === sortKey) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  }

  return (
    <div>
      <div className="search-filter-bar">
        <input
          type="text"
          className="search-input"
          placeholder="Search by engine name…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search engines"
        />
        <div className="filter-chips">
          {(["all", "benchmark", "added", "submission", "local"] as const).map((s) => (
            <button
              key={s}
              type="button"
              className={`filter-chip ${sourceFilter === s ? "active" : ""}`}
              onClick={() => setSourceFilter(s)}
            >
              {s === "all"
                ? "All"
                : s === "benchmark"
                ? "Paper benchmark"
                : s === "added"
                ? "Added after paper"
                : s === "submission"
                ? "Community submission"
                : "Local run"}
            </button>
          ))}
        </div>
      </div>

      <table>
        <thead>
          <tr>
            {COLUMNS.map((c) => (
              <th
                key={c.key}
                className={`sortable-th ${c.align === "num" ? "num" : ""} ${sortKey === c.key ? "active" : ""}`}
                onClick={() => onSort(c.key)}
              >
                {c.display}
                <span className="sort-arrow">{sortKey === c.key ? (sortDir === "asc" ? " ↑" : " ↓") : ""}</span>
              </th>
            ))}
            <th>Generation</th>
            <th>Source</th>
          </tr>
        </thead>
        <tbody>
          {visible.map((r) => (
            <tr key={r.key}>
              <td>
                <span className="engine-dot" style={{ background: r.color }} />
                {r.label}
              </td>
              <td className="num">{r.median_cer.toFixed(4)}</td>
              <td className="num">{r.median_wer.toFixed(4)}</td>
              <td className="num">{(r.catastrophic_rate * 100).toFixed(1)}%</td>
              <td className="num">{r.n}</td>
              <td>
                {r.generation && (
                  <span className="badge" style={{ background: "var(--surface-alt)", color: "var(--ink-secondary)", border: "1px solid var(--border)" }}>
                    {r.generation}
                  </span>
                )}
              </td>
              <td>
                <span
                  className={`badge ${
                    r.source === "benchmark" ? "badge-benchmark" : r.source === "added" ? "badge-added" : r.source === "submission" ? "badge-submission" : "badge-local"
                  }`}
                >
                  {r.source === "benchmark" ? "paper benchmark" : r.source === "added" ? "added after paper · full corpus" : r.source === "submission" ? "community submission" : "local run · unverified"}
                </span>
              </td>
            </tr>
          ))}
          {visible.length === 0 && (
            <tr>
              <td colSpan={7} style={{ textAlign: "center", color: "var(--ink-muted)", padding: "22px 14px" }}>
                No engines match "{query}".
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
