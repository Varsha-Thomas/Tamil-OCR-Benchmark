// Node-only half of the /about password gate. Uses "node:crypto", so this
// must never be imported from middleware.ts (Edge runtime) — only from the
// Node-runtime API route at app/api/about-gate/route.ts.

import crypto from "node:crypto";

export function signAboutGateToken(timestampMs: number, secret: string): string {
  return crypto.createHmac("sha256", secret).update(String(timestampMs)).digest("hex");
}
