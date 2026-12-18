"use client";

import { useMemo, useState } from "react";
import { scoreOne } from "@/lib/metrics";

type Side = { name: string; label: string; color: string; prediction: string };

export default function ArenaRound({
  image_url,
  ground_truth,
  engineA,
  engineB,
}: {
  image_url: string;
  ground_truth: string;
  engineA: Side;
  engineB: Side;
}) {
  const [vote, setVote] = useState<"a" | "b" | "tie" | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cerA = useMemo(() => scoreOne(engineA.prediction, ground_truth).cer, [engineA.prediction, ground_truth]);
  const cerB = useMemo(() => scoreOne(engineB.prediction, ground_truth).cer, [engineB.prediction, ground_truth]);
  const actuallyBetter: "a" | "b" | "tie" = cerA < cerB ? "a" : cerB < cerA ? "b" : "tie";

  async function castVote(choice: "a" | "b" | "tie") {
    if (vote) return;
    setVote(choice);
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch("/api/arena/vote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ engine_a: engineA.name, engine_b: engineB.name, winner: choice }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(data.error ?? "Vote wasn't saved.");
      }
    } catch {
      setError("Vote wasn't saved, network error.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card">
      <img
        src={image_url}
        alt="OCR sample for this round"
        style={{
          maxWidth: "100%",
          maxHeight: 220,
          display: "block",
          margin: "0 auto 18px",
          background: "#fafbfc",
          border: "1px solid var(--border)",
          borderRadius: 6,
        }}
      />

      <div className="arena-grid">
        {(
          [
            ["a", engineA, cerA],
            ["b", engineB, cerB],
          ] as const
        ).map(([side, eng, cer]) => (
          <div className={`arena-side ${vote === side ? "voted" : ""}`} key={side}>
            <div className="arena-side-label">Engine {side.toUpperCase()}</div>
            <div className="pred-text" style={{ margin: "8px 0 14px", minHeight: 44 }}>
              {eng.prediction ? eng.prediction : <em style={{ color: "var(--ink-muted)" }}>(empty)</em>}
            </div>
            {!vote ? (
              <button type="button" className="primary" onClick={() => castVote(side)} disabled={submitting}>
                {side.toUpperCase()} reads it better
              </button>
            ) : (
              <div className="arena-reveal">
                <div style={{ fontWeight: 700, display: "flex", alignItems: "center" }}>
                  <span className="engine-dot" style={{ background: eng.color }} />
                  {eng.label}
                </div>
                <div className="hint" style={{ marginTop: 4 }}>
                  CER {cer.toFixed(3)}
                  {actuallyBetter === side ? ", closer to ground truth" : ""}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {!vote && (
        <button
          type="button"
          className="primary"
          style={{ marginTop: 14, background: "var(--ink-muted)" }}
          onClick={() => castVote("tie")}
          disabled={submitting}
        >
          Too close to call
        </button>
      )}

      {vote && (
        <div className="arena-summary">
          <div className="gt-box" style={{ marginTop: 16 }}>
            <strong>Ground truth:</strong> {ground_truth}
          </div>
          <p className="hint">
            {vote === "tie"
              ? "You called it a tie."
              : vote === actuallyBetter
              ? "Your guess matched the more accurate engine by CER."
              : "The other engine was actually closer to ground truth by CER, OCR errors can look deceptively plausible."}
          </p>
          {error && <p className="msg-error">{error}</p>}
          <a href="/arena" className="primary" style={{ display: "inline-block", textDecoration: "none", marginTop: 4 }}>
            Next round →
          </a>
        </div>
      )}
    </div>
  );
}
