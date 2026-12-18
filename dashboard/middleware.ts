import { NextRequest, NextResponse } from "next/server";
import { ABOUT_GATE_WINDOW_MS, aboutGateHtml } from "@/lib/aboutGate";

// Gates just the "How It Works" page (/about) behind a password, so the
// methodology write-up isn't visible to anyone who just has the link.
// Everything else on the site (leaderboard, submit, arena, dataset) stays
// public. No cookie/session is kept — a correct password only unlocks a
// short-lived signed link (see lib/aboutGate.ts), so the page asks again
// every visit.

// Edge runtime has no "node:crypto" — verify with Web Crypto instead.
// Must compute the exact same HMAC-SHA256(secret, timestamp) as
// signAboutGateToken() in lib/aboutGate.ts (Node side).
async function verifyToken(timestampStr: string, sig: string, secret: string): Promise<boolean> {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, [
    "sign",
  ]);
  const mac = await crypto.subtle.sign("HMAC", key, enc.encode(timestampStr));
  const hex = Array.from(new Uint8Array(mac))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  return hex === sig;
}

export async function middleware(req: NextRequest) {
  if (req.nextUrl.pathname === "/about") {
    const secret = process.env.ABOUT_PAGE_PASSWORD;
    const t = req.nextUrl.searchParams.get("t");
    const sig = req.nextUrl.searchParams.get("sig");

    if (secret && t && sig) {
      const ts = Number(t);
      const fresh = Number.isFinite(ts) && Date.now() - ts >= 0 && Date.now() - ts < ABOUT_GATE_WINDOW_MS;
      if (fresh && (await verifyToken(t, sig, secret))) {
        return NextResponse.next();
      }
    }

    return new NextResponse(aboutGateHtml(), {
      status: 401,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/about"],
};
