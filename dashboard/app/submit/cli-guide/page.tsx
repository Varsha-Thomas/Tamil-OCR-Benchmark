import Link from "next/link";

export const metadata = {
  title: "CLI Guide — Tamil OCR Bench",
  description: "Run the Tamil OCR benchmark CLI against your own model, step by step.",
};

export default function CliGuidePage() {
  return (
    <>
      <Link href="/submit" style={{ color: "var(--ink-secondary)", fontWeight: 600, fontSize: 13.5 }}>
        ← Back to Submit a Model
      </Link>

      <h1 style={{ marginTop: 14 }}>Run the benchmark CLI</h1>
      <p className="subtitle">
        Four steps, start to finish, against the 30-image public eval set. No prior Python experience required.
      </p>

      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>1. Install the dependencies your model needs</h3>
        <div className="cli-box">pip install torch transformers pillow</div>
        <p className="hint" style={{ marginTop: 8 }}>
          Swap in whatever libraries your model actually needs, this is just the common case for a Hugging Face
          vision-to-text model.
        </p>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>2. Expose one function: recognize()</h3>
        <div className="cli-box" style={{ whiteSpace: "pre" }}>{`def recognize(image_path: str) -> str:
    # load your model once at import time,
    # run inference, and return the text
    ...`}</div>
        <p className="hint" style={{ marginTop: 8 }}>
          Save this in its own file, e.g. <code>my_model.py</code>. A ready-to-fill-in template is in the{" "}
          <a href="/sample_model.py" style={{ color: "var(--accent)", fontWeight: 600 }}>
            downloadable sample_model.py
          </a>
          .
        </p>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>3. Run the benchmark CLI</h3>
        <div className="cli-box" style={{ whiteSpace: "pre" }}>{`python tamil-ocr-bench-cli.py \\
  --model-file my_model.py \\
  --base-url https://tamil-ocr-benchmark.vercel.app`}</div>
        <p className="hint" style={{ marginTop: 8 }}>
          Get the script from the{" "}
          <a href="/tamil-ocr-bench-cli.py" style={{ color: "var(--accent)", fontWeight: 600 }}>
            downloadable CLI
          </a>
          . It downloads the 30 public eval images and ground truth, runs your <code>recognize()</code> on each
          one, and scores CER, WER, and ASIS/DAEP locally, your model and weights never leave your machine.
        </p>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>4. Review your results</h3>
        <p style={{ margin: 0, color: "var(--ink-secondary)", fontSize: 14, lineHeight: 1.6 }}>
          A summary table prints to your terminal, and a full per-image breakdown is written to{" "}
          <code>results.tsv</code> in the same folder. These are local, offline results, they don't post to the
          public leaderboard; to publish a score, use{" "}
          <Link href="/submit#api-form" style={{ color: "var(--accent)", fontWeight: 600 }}>
            Submit via API
          </Link>{" "}
          instead.
        </p>
      </div>
    </>
  );
}
