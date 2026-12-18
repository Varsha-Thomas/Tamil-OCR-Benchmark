"use client";

import { useMemo, useState } from "react";
import manifest from "@/data/eval-manifest.json";
import type { EvalItem } from "@/lib/types";
import { scoreOne } from "@/lib/metrics";
import { scoreAsisDaep } from "@/lib/asisDaep";

const items = manifest as unknown as EvalItem[];

const DATASET_LABEL: Record<string, string> = {
  hw_words_tamil_sample: "Handwritten words",
  indicstr12_sample: "IndicSTR12 (scene text)",
  self_collected_handwritten: "Self-collected handwritten",
  synthetic_indicstr_tamil_sample: "Synthetic (IndicSTR-style)",
  synthetic_r_tamil_sample: "Synthetic (rendered fonts)",
};

const ENGINE_ORDER = ["gemini", "gemma", "chandra", "easyocr", "surya", "tesseract", "paddleocr_vl"];
const ENGINE_LABEL: Record<string, string> = {
  gemini: "Gemini",
  gemma: "Gemma",
  chandra: "Chandra",
  easyocr: "EasyOCR",
  surya: "Surya",
  tesseract: "Tesseract",
  paddleocr_vl: "PaddleOCR-VL",
};

function cerColor(cer: number) {
  if (cer === 0) return "var(--good)";
  if (cer < 0.3) return "var(--ink-secondary)";
  if (cer < 0.8) return "var(--warn)";
  return "var(--bad)";
}

export default function DatasetViewer() {
  const [filter, setFilter] = useState<string>("all");
  const [selected, setSelected] = useState<EvalItem | null>(null);

  const datasets = useMemo(() => Array.from(new Set(items.map((i) => i.dataset))), []);
  const visible = filter === "all" ? items : items.filter((i) => i.dataset === filter);

  return (
    <>
      <h1>Dataset Viewer</h1>
      <p className="subtitle">
        {items.length} sample images from the public eval set, each with ground truth and every engine's raw
        prediction, the same set a submitted model is scored against. Click any image for the full comparison.
      </p>

      <div className="tabs">
        <div className={`tab ${filter === "all" ? "active" : ""}`} onClick={() => setFilter("all")}>
          All ({items.length})
        </div>
        {datasets.map((d) => (
          <div key={d} className={`tab ${filter === d ? "active" : ""}`} onClick={() => setFilter(d)}>
            {DATASET_LABEL[d] ?? d} ({items.filter((i) => i.dataset === d).length})
          </div>
        ))}
      </div>

      <div className="grid-30">
        {visible.map((item) => (
          <div className="thumb" key={item.id} onClick={() => setSelected(item)}>
            <img src={item.image_url} alt={item.ground_truth} loading="lazy" />
            <div className="thumb-meta">
              avg CER <strong style={{ color: cerColor(item.avg_cer) }}>{item.avg_cer.toFixed(2)}</strong>
            </div>
          </div>
        ))}
      </div>

      {selected && (
        <div className="modal-backdrop" onClick={() => setSelected(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <button className="close-btn" onClick={() => setSelected(null)} aria-label="Close">
              ×
            </button>
            <img src={selected.image_url} alt={selected.ground_truth} />
            <div className="gt-box">
              <strong>Ground truth:</strong> {selected.ground_truth}
            </div>
            {ENGINE_ORDER.map((eng) => {
              const pred = selected.predictions[eng];
              const score = scoreOne(pred ?? "", selected.ground_truth);
              const ad = score.catastrophic ? null : scoreAsisDaep(selected.ground_truth, pred ?? "");
              return (
                <div className="pred-row" key={eng}>
                  <span>{ENGINE_LABEL[eng]}</span>
                  <span className="pred-text">{pred ? pred : <em style={{ color: "var(--ink-muted)" }}>(empty)</em>}</span>
                  <span className="pred-cer" style={{ color: cerColor(score.cer) }}>
                    CER {score.cer.toFixed(2)} · WER {score.wer.toFixed(2)}
                    <br />
                    <span style={{ opacity: 0.75 }}>
                      reorder {score.f1_reorder.toFixed(2)} / misread {score.f1_misread.toFixed(2)}
                    </span>
                    <br />
                    <span style={{ opacity: 0.75 }}>
                      {ad
                        ? `ASIS ${(ad.asis * 100).toFixed(0)}% (base ${ad.daep_base}/matra ${ad.daep_matra}/attach ${ad.daep_attach}/compound ${ad.daep_compound})`
                        : "ASIS n/a (catastrophic)"}
                    </span>
                  </span>
                </div>
              );
            })}
            <p className="hint" style={{ marginTop: 10 }}>
              CER/WER are grapheme- and word-level edit distance. "reorder" and "misread" split the CER into
              matra-only slips vs. genuine misreads (they sum to CER). ASIS/DAEP work at the akshara (syllable)
              level instead, see the leaderboard page for the full methodology note.
            </p>
          </div>
        </div>
      )}
    </>
  );
}
