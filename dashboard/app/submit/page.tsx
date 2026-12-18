"use client";

import { useState } from "react";
import Link from "next/link";

interface SubmitResult {
  result?: {
    label: string;
    median_cer: number;
    median_wer: number;
    median_f1_reorder: number;
    median_f1_misread: number;
    catastrophic_rate: number;
    micro_asis: number;
    micro_daep_base: number;
    micro_daep_matra: number;
    micro_daep_attach: number;
    micro_daep_compound: number;
    n: number;
  };
  per_image?: { id: string; cer: number; wer: number; error: string | null }[];
  failed_calls?: number;
  saved_to_leaderboard?: boolean;
  error?: string;
}

export default function SubmitPage() {
  const [engineName, setEngineName] = useState("");
  const [endpointUrl, setEndpointUrl] = useState("");
  const [method, setMethod] = useState("POST");
  const [headersJson, setHeadersJson] = useState('{\n  "Authorization": "Bearer sk-..."\n}');
  const [bodyTemplate, setBodyTemplate] = useState('{\n  "image_base64": "{image_b64}",\n  "language": "ta"\n}');
  const [responsePath, setResponsePath] = useState("result.text");
  const [loading, setLoading] = useState(false);
  const [res, setRes] = useState<SubmitResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setRes(null);
    try {
      const r = await fetch("/api/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          engine_name: engineName,
          endpoint_url: endpointUrl,
          method,
          headers_json: headersJson,
          body_template_json: bodyTemplate,
          response_path: responsePath,
        }),
      });
      const json = await r.json();
      setRes(json);
    } catch (err: any) {
      setRes({ error: String(err?.message ?? err) });
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <h1>Submit a Model</h1>
      <p className="subtitle">
        Benchmark your own Tamil OCR model against the same corpus used on the leaderboard, from your own pipeline
        via the API, or locally from the command line.
      </p>

      <div className="compare-grid" style={{ marginBottom: 10 }}>
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Submit via CLI</h3>
          <p style={{ margin: "0 0 12px", color: "var(--ink-secondary)", fontSize: 13.5, lineHeight: 1.6 }}>
            Run your model locally against the 30-image public eval set and get CER, WER and ASIS/DAEP scores
            printed to your terminal, your model never leaves your machine.
          </p>
          <Link href="/submit/cli-guide" style={{ color: "var(--accent)", fontWeight: 600, fontSize: 13.5 }}>
            Open the CLI guide →
          </Link>
        </div>
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Submit via API</h3>
          <p style={{ margin: "0 0 12px", color: "var(--ink-secondary)", fontSize: 13.5, lineHeight: 1.6 }}>
            Point the form below at your own HTTP(S) endpoint, we call it once per eval image server-side. No
            code is uploaded or executed.
          </p>
          <a href="#api-form" style={{ color: "var(--accent)", fontWeight: 600, fontSize: 13.5 }}>
            Jump to the form ↓
          </a>
        </div>
      </div>

      <div className="compare-grid" style={{ marginBottom: 28 }}>
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Requirements</h3>
          <p style={{ margin: 0, color: "var(--ink-secondary)", fontSize: 13.5, lineHeight: 1.7 }}>
            A public http(s) endpoint (API path) or Python 3.10/3.11 (CLI path), and a response your model
            returns as plain recognized text.
          </p>
        </div>
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Evaluation corpus</h3>
          <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", fontSize: 13.5, lineHeight: 1.6 }}>
            30 samples across the same 5 datasets, with ground truth, the public slice both the CLI and API use.
          </p>
          <a
            href="/api/dataset"
            download="tamil-ocr-eval-corpus.json"
            style={{ color: "var(--accent)", fontWeight: 600, fontSize: 13.5 }}
          >
            ↓ Download corpus (JSON)
          </a>
        </div>
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Full methodology</h3>
          <p style={{ margin: "0 0 10px", color: "var(--ink-secondary)", fontSize: 13.5, lineHeight: 1.6 }}>
            Formulas, error categories and corpus composition behind every score on this site.
          </p>
          <Link href="/about" style={{ color: "var(--accent)", fontWeight: 600, fontSize: 13.5 }}>
            Read How It Works →
          </Link>
        </div>
      </div>

      <h2 id="api-form" style={{ marginTop: 8 }}>Submit via API</h2>
      <p className="subtitle">
        Testing against a local model file instead? Use the{" "}
        <Link href="/submit/cli-guide" style={{ color: "var(--accent)", fontWeight: 600 }}>
          CLI guide
        </Link>{" "}
        above.
      </p>

      <form className="submit-form" onSubmit={handleSubmit}>
        <div className="field">
          <label>Engine name</label>
          <input value={engineName} onChange={(e) => setEngineName(e.target.value)} placeholder="my-ocr-model" required />
        </div>
        <div className="field">
          <label>Endpoint URL</label>
          <input
            value={endpointUrl}
            onChange={(e) => setEndpointUrl(e.target.value)}
            placeholder="https://api.example.com/ocr"
            required
          />
          <div className="hint">Must be a public http(s) URL, not localhost or a private IP.</div>
        </div>
        <div className="field">
          <label>Method</label>
          <select value={method} onChange={(e) => setMethod(e.target.value)}>
            <option value="POST">POST</option>
            <option value="GET">GET</option>
          </select>
        </div>
        <div className="field">
          <label>Headers (JSON)</label>
          <textarea value={headersJson} onChange={(e) => setHeadersJson(e.target.value)} />
        </div>
        {method === "POST" && (
          <div className="field">
            <label>Body template (JSON)</label>
            <textarea value={bodyTemplate} onChange={(e) => setBodyTemplate(e.target.value)} />
            <div className="hint">
              Must contain the literal placeholder <code>{"{image_b64}"}</code>, it is replaced with each image's
              base64 data before the request is sent.
            </div>
          </div>
        )}
        <div className="field">
          <label>Response path</label>
          <input value={responsePath} onChange={(e) => setResponsePath(e.target.value)} placeholder="result.text" required />
          <div className="hint">
            Dotted path to the predicted text in the JSON reply, e.g. <code>choices.0.text</code> for{" "}
            <code>{"{\"choices\": [{\"text\": \"...\"}]}"}</code>.
          </div>
        </div>
        <button className="primary" type="submit" disabled={loading}>
          {loading ? "Running 30 images against your endpoint…" : "Run & add to leaderboard"}
        </button>
      </form>

      {res && (
        <div className="result-box">
          {res.error && <div className="msg-error">{res.error}</div>}
          {res.result && (
            <>
              <div className="msg-ok">
                {res.saved_to_leaderboard
                  ? "Scored and added to the leaderboard."
                  : "Scored (leaderboard storage isn't configured on this deployment, so the result wasn't saved, see the per-image breakdown below)."}
              </div>
              <table>
                <thead>
                  <tr>
                    <th>Engine</th>
                    <th className="num">Median CER</th>
                    <th className="num">Median WER</th>
                    <th className="num">Catastrophic rate</th>
                    <th className="num">Failed calls</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>{res.result.label}</td>
                    <td className="num">{res.result.median_cer.toFixed(4)}</td>
                    <td className="num">{res.result.median_wer.toFixed(4)}</td>
                    <td className="num">{(res.result.catastrophic_rate * 100).toFixed(1)}%</td>
                    <td className="num">
                      {res.failed_calls} / {res.result.n}
                    </td>
                  </tr>
                </tbody>
              </table>

              <h2>Error decomposition</h2>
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
                  <tr>
                    <td>{res.result.label}</td>
                    <td className="num">{res.result.median_f1_reorder.toFixed(4)}</td>
                    <td className="num">{res.result.median_f1_misread.toFixed(4)}</td>
                    <td className="num" style={{ fontWeight: 600 }}>{(res.result.micro_asis * 100).toFixed(1)}%</td>
                    <td className="num">{(res.result.micro_daep_base * 100).toFixed(1)}%</td>
                    <td className="num">{(res.result.micro_daep_matra * 100).toFixed(1)}%</td>
                    <td className="num">{(res.result.micro_daep_attach * 100).toFixed(1)}%</td>
                    <td className="num">{(res.result.micro_daep_compound * 100).toFixed(1)}%</td>
                  </tr>
                </tbody>
              </table>
              {res.per_image && (
                <>
                  <h2>Per-image breakdown</h2>
                  <table>
                    <thead>
                      <tr>
                        <th>Image</th>
                        <th className="num">CER</th>
                        <th className="num">WER</th>
                        <th>Error</th>
                      </tr>
                    </thead>
                    <tbody>
                      {res.per_image.map((r) => (
                        <tr key={r.id}>
                          <td>{r.id}</td>
                          <td className="num">{r.cer.toFixed(3)}</td>
                          <td className="num">{r.wer.toFixed(3)}</td>
                          <td style={{ color: "var(--bad)" }}>{r.error ?? ""}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </>
          )}
        </div>
      )}
    </>
  );
}
