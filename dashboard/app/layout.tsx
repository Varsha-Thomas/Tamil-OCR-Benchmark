import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Tamil OCR Bench",
  description: "A public leaderboard and dataset viewer for grapheme-aware Tamil OCR benchmarking.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <div className="topbar-inner">
            <Link href="/" className="brand">
              தமிழ் <span>OCR Bench</span>
            </Link>
            <nav>
              <Link href="/">Leaderboard</Link>
              <Link href="/head-to-head">Head-to-Head</Link>
              <Link href="/arena">Eval Arena</Link>
              <Link href="/dataset">Dataset Viewer</Link>
              <Link href="/submit">Submit a Model</Link>
              <Link href="/about">How It Works</Link>
            </nav>
          </div>
        </header>
        <main>{children}</main>
        <footer className="sitefoot">
          A public, grapheme- and akshara-aware benchmark for Tamil OCR. See{" "}
          <Link href="/about" style={{ color: "var(--accent)", fontWeight: 600 }}>
            How It Works
          </Link>{" "}
          for the full methodology.
        </footer>
      </body>
    </html>
  );
}
