import { NextResponse } from "next/server";
import { aboutGateHtml } from "@/lib/aboutGate";
import { signAboutGateToken } from "@/lib/aboutGateSign";

export async function POST(req: Request) {
  const form = await req.formData();
  const password = (form.get("password") ?? "").toString();
  const expected = process.env.ABOUT_PAGE_PASSWORD;

  if (!expected) {
    // Not configured yet — fail closed, but say so plainly rather than a silent 401.
    return new NextResponse(aboutGateHtml("Password not configured on the server yet."), {
      status: 500,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  }

  if (password && password === expected) {
    // No cookie: this signed link is only valid for a few seconds, so the
    // page asks for the password again on the next visit.
    const t = Date.now();
    const sig = signAboutGateToken(t, expected);
    const url = new URL("/about", req.url);
    url.searchParams.set("t", String(t));
    url.searchParams.set("sig", sig);
    return NextResponse.redirect(url);
  }

  return new NextResponse(aboutGateHtml("Incorrect password — try again."), {
    status: 401,
    headers: { "content-type": "text/html; charset=utf-8" },
  });
}
