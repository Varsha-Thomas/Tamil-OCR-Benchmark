# Tamil OCR Bench

A public leaderboard + dataset viewer for grapheme-aware Tamil OCR benchmarking,
in the style of the Sarvam Indic OCR Bench on HuggingFace — built with Next.js,
free to host on Vercel.

- **Leaderboard** (`/`) — the project's 7 benchmark engines plus any
  community submissions, sorted by median CER, with CER/WER bar charts, a
  DAEP error-category heatmap, and a per-image CER variance box plot.
- **How It Works** (`/about`) — the project overview, corpus description,
  full metric formulation (with a worked ASIS/DAEP example), and evaluation
  method, all on one page.
- **Dataset Viewer** (`/dataset`) — 30 sample images from the project's 5
  datasets, each with ground truth and all 7 engines' predictions.
- **Submit a Model** (`/submit`) — point it at your own HTTP(S) OCR API and it
  gets scored live against the public eval set, then added to the leaderboard.
- **Downloadable CLI** (`/tamil-ocr-bench-cli.py`) — for testing a local model
  file (no API needed) with the exact same scoring, without uploading any code.

## How scoring works

This is the project's full metric set, not just CER — every number the project
reports is computed live for the leaderboard, the dataset viewer, and any new
submission.

`lib/metrics.ts` (and its Python mirror in `cli/benchmark_cli.py`, kept in sync
by hand) implements:

- Tamil **grapheme-cluster-aware CER** — a matra/virama attaches to its base
  letter as one cluster, not separate codepoints, so reordering artifacts
  aren't double-counted as errors.
- **Word-level WER**.
- **F1 (reorder) / F1 (misread)** — the project's reorder/misread-decomposed
  F1 score: every substitution is classified as a "reorder" (base letter
  right, matra wrong) or a "misread" (anything else); the two shares always
  sum back to the plain CER.
- **Catastrophic-failure detection** — tail word/char/block loop detection and
  length-explosion detection flag hallucinating/looping outputs, independent
  of the raw CER number.
- **Cosmetic whitespace equalization** — if a prediction differs from ground
  truth only in whitespace (e.g. a space vs. a newline), it's treated as a
  non-error. This is the exact bug class that was found contaminating this
  project's own `crutch_ratio` substitution counts, fixed here at the source.
- **Median** aggregation (not mean), so one garbage output can't dominate a
  model's score — matches the project's own methodology.

`lib/asisDaep.ts` (Python mirror inlined in `cli/benchmark_cli.py`) implements
the project's **akshara-level** metrics, ported directly from
`run_asis_daep_v2.py` (the exact classifier used for the project's final
numbers) and checked against its own worked example (அக்ஷரம் vs அக்சரம் →
ASIS=75.0%, DAEP_base=25%):

- **ASIS** (Akshara Structural Integrity Score) — the share of reference
  aksharas (whole orthographic syllables — a conjunct like க்ஷ is one unit,
  not two) that came through completely intact.
- **DAEP** (Decomposed Akshara Error Profile) — every non-intact akshara is
  classified into exactly one of **base** (wrong consonant/conjunct),
  **matra** (wrong vowel sign), **attach** (same components, wrong order), or
  **compound** (more than one of the above, including every full deletion).
- Aggregated **"micro"** (counts summed across every image, divided once) —
  the same convention the project's own summary CSVs use — and, matching the
  project's own pipeline, excluded for any image already flagged catastrophic
  (a hallucinating output corrupts akshara segmentation far worse than it
  corrupts plain CER).
- The CLI needs one extra package for a true Unicode grapheme-cluster match:
  `pip install regex`. Without it, CER/WER/F1 still work (stdlib-only); ASIS/
  DAEP is skipped with a warning rather than crashing.

## Project layout

```
app/
  page.tsx            leaderboard (+ charts)
  about/page.tsx      How It Works — overview, formulation, evaluation method
  dataset/page.tsx    dataset viewer
  submit/page.tsx     submission form
  api/
    leaderboard/      GET  — seed engines + Redis submissions, merged & sorted
    dataset/          GET  — the 30-item eval manifest
    submit/           POST — validates + runs the user's API over the eval set,
                       scores it, writes the result to Redis
lib/
  metrics.ts          CER/WER/F1(reorder/misread)/catastrophic-detection core
  asisDaep.ts         akshara-level ASIS/DAEP core
  charts.tsx          dependency-free SVG bar/heatmap/box-plot chart components
  engines.ts          shared engine order/labels/colors (single source of truth)
  runEngine.ts        calls the user's endpoint once per eval image
  redis.ts            Upstash Redis client (reads env vars; null if unset)
data/
  seed-leaderboard.json   the 7 benchmark engines' pooled scores
  eval-manifest.json      the 30-image public eval set (GT + all 7 engines)
public/
  images/                 the 30 eval images
  tamil-ocr-bench-cli.py  the downloadable local-testing CLI
  sample_model.py         fill-in-the-blank template for the CLI
cli/
  benchmark_cli.py        source of truth for the CLI (copied into public/)
  sample_model.py
```

## Deploying (free)

You'll need two free accounts — I can't create these for you, but it's two
short signups:

### 1. Push this folder to a GitHub repo

```
git init
git add .
git commit -m "Tamil OCR Bench"
```
Create a new repo on github.com and push to it.

### 2. Deploy to Vercel

1. Go to **vercel.com**, sign up (GitHub login is fastest), click **Add New →
   Project**, and import the repo you just pushed.
2. Leave all build settings as default (Next.js is auto-detected) and click
   **Deploy**. In a minute or two you'll have a live URL like
   `https://tamil-ocr-bench-yourname.vercel.app`.

At this point the site already works — leaderboard and dataset viewer are
fully live. Only the "Submit a Model" page needs step 3 to actually save new
submissions (without it, submissions still get scored and shown on the page,
just not saved to the shared leaderboard).

### 3. Add Upstash Redis (free tier) for the leaderboard

1. In your Vercel project dashboard, go to the **Storage** tab → **Create
   Database** → **Upstash** → **Redis**. (Or sign up separately at
   **upstash.com** and connect it to the Vercel project — either path is
   free.)
2. Vercel automatically sets the `UPSTASH_REDIS_REST_URL` and
   `UPSTASH_REDIS_REST_TOKEN` environment variables on your project — no
   manual copy-pasting needed.
3. Redeploy (Vercel does this automatically when the env vars change, or
   trigger it manually from the Deployments tab).

That's it — submissions now persist on the public leaderboard.

## Local development

```
npm install
npm run dev
```
Open http://localhost:3000. Without Upstash env vars set locally, the
leaderboard just shows the 7 seed engines and submissions score correctly but
aren't saved — set `UPSTASH_REDIS_REST_URL` / `UPSTASH_REDIS_REST_TOKEN` in a
`.env.local` file (copy them from the Vercel project settings) to test saving
too.

## Security notes

- The submit API only ever makes an outbound HTTP(S) request to the URL *you*
  provide — it never executes uploaded code. It also refuses URLs pointing at
  localhost/private IP ranges.
- There's no auth on `/api/submit` (matching a small public benchmark's usual
  trust model) and no rate limiting — if this gets heavy use, consider adding
  a Vercel-native rate limiter (`@upstash/ratelimit`, same free Redis) before
  the endpoint sees abuse.
- The downloadable CLI runs entirely on the user's own machine; it only
  contacts the site to download the (already-public) eval images and ground
  truth, and never phones home with the local model's predictions. A locally
  self-reported score is deliberately **not** accepted onto the public
  leaderboard — only server-verified API runs are — so the leaderboard can't
  be gamed by a doctored local run.
