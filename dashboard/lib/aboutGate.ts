// Shared by middleware.ts (Edge runtime) and app/api/about-gate/route.ts
// (Node runtime) — the password gate for the "How It Works" (/about) page.
//
// No session/cookie is kept: a correct password only unlocks the single
// page load it redirects to (a short-lived signed link, good for 15
// seconds), so the page asks for the password again on every visit.
//
// No Node-only imports here (e.g. "node:crypto") — middleware runs on the
// Edge runtime, which can't bundle those. The actual HMAC signing lives in
// lib/aboutGateSign.ts, used only by the Node-side API route.

export const ABOUT_GATE_WINDOW_MS = 15_000;

export function aboutGateHtml(error?: string) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Protected — Tamil OCR Benchmark</title>
<style>
  body { margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background:#f7f6f3; color:#1a1a1a; }
  .card { background:#fff; border:1px solid #e4e1da; border-radius:12px; padding:32px 28px;
    width:100%; max-width:340px; box-shadow:0 2px 10px rgba(0,0,0,0.05); }
  h1 { font-size:17px; margin:0 0 6px; }
  p { font-size:13px; color:#6b6b6b; margin:0 0 18px; line-height:1.5; }
  input { width:100%; box-sizing:border-box; padding:10px 12px; font-size:14px;
    border:1px solid #d8d5cd; border-radius:8px; margin-bottom:12px; }
  button { width:100%; padding:10px 12px; font-size:14px; font-weight:600; color:#fff;
    background:#2a6f5e; border:none; border-radius:8px; cursor:pointer; }
  button:hover { background:#235d4e; }
  .err { color:#b23b3b; font-size:13px; margin:-6px 0 12px; }
</style>
</head>
<body>
  <div class="card">
    <h1>This page is password-protected</h1>
    <p>The "How It Works" write-up is gated. Enter the password to view it — you'll need it again next visit.</p>
    <form method="POST" action="/api/about-gate">
      ${error ? `<div class="err">${error}</div>` : ""}
      <input type="password" name="password" placeholder="Password" autofocus />
      <button type="submit">View page</button>
    </form>
  </div>
</body>
</html>`;
}
