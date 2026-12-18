// Akshara Structural Integrity Score (ASIS) + Decomposed Akshara Error Profile
// (DAEP) — ported directly from the project's own run_asis_daep_v2.py (the
// classifier actually used for the paper's asis_daep_results_v2_*.csv files).
// This is a DIFFERENT segmentation than the plain grapheme-cluster CER in
// metrics.ts: an akshara merges a whole virama-joined consonant conjunct
// (e.g. க் + ஷ -> க்ஷ) into one unit, splits on whitespace/punctuation
// boundaries first (so a sentence's words don't bleed into each other), and
// strips invisible format characters (ZWNJ/ZWJ) before segmenting.

const VIRAMA = "்";
const MATRA_CODEPOINTS = new Set([
  "ா", "ி", "ீ", "ு", "ூ",
  "ெ", "ே", "ை", "ொ", "ோ", "ௌ", "ௗ",
]);
const TAMIL_BLOCK_START = 0x0B80;
const TAMIL_BLOCK_END = 0x0C00;

const FORMAT_CHAR_RE = /\p{Cf}/gu;
const NON_WORD_RE = /[\s\p{P}]+/gu;

function stripFormatChars(text: string): string {
  return text.replace(FORMAT_CHAR_RE, "");
}

const segmenter = typeof Intl !== "undefined" && "Segmenter" in Intl
  ? new Intl.Segmenter("ta", { granularity: "grapheme" })
  : null;

/** Unicode grapheme clusters (UAX #29) — the same granularity Python's `regex`
 *  `\X` pattern gives the original script, via Intl.Segmenter. */
function unicodeGraphemeClusters(text: string): string[] {
  if (!text) return [];
  if (segmenter) {
    return Array.from(segmenter.segment(text), (s) => s.segment);
  }
  // Fallback (should not be needed on Node 18+/modern browsers): codepoint split.
  return Array.from(text);
}

/** Split text into words on whitespace/punctuation, then merge each word's
 *  grapheme clusters into aksharas: any run of clusters ending in virama
 *  (except the last) is absorbed into the next cluster, collapsing conjuncts
 *  into a single akshara. Flushes at each word boundary so one word's
 *  trailing bare consonant can never swallow the next word's first letter. */
export function aksharaSegments(rawText: string): string[] {
  const text = stripFormatChars(rawText).normalize("NFC");
  const aksharas: string[] = [];
  const words = text.split(NON_WORD_RE).filter(Boolean);
  for (const word of words) {
    const clusters = unicodeGraphemeClusters(word);
    let buffer = "";
    for (const cl of clusters) {
      buffer += cl;
      if (cl.endsWith(VIRAMA)) continue;
      aksharas.push(buffer);
      buffer = "";
    }
    if (buffer) aksharas.push(buffer);
  }
  return aksharas;
}

export function splitAksharaComponents(akshara: string): { base: string; matra: string } {
  const chars = Array.from(akshara);
  let i = chars.length;
  while (i > 0 && MATRA_CODEPOINTS.has(chars[i - 1])) i--;
  return { base: chars.slice(0, i).join(""), matra: chars.slice(i).join("") };
}

function multisetEqual(a: string, b: string): boolean {
  const count = (s: string) => {
    const m = new Map<string, number>();
    for (const ch of Array.from(s)) m.set(ch, (m.get(ch) ?? 0) + 1);
    return m;
  };
  const ca = count(a);
  const cb = count(b);
  if (ca.size !== cb.size) return false;
  for (const [k, v] of ca) if (cb.get(k) !== v) return false;
  return true;
}

function hasAnyTamilChar(text: string): boolean {
  return Array.from(text).some((ch) => {
    const cp = ch.codePointAt(0)!;
    return cp >= TAMIL_BLOCK_START && cp < TAMIL_BLOCK_END;
  });
}

function clusterCount(text: string): number {
  return unicodeGraphemeClusters(text).length;
}

export type DaepCategory = "base" | "matra" | "attach" | "compound";

/** The v2 classifier (the one actually used for the paper's final numbers):
 *  anagram -> "attach"; a dropped/added trailing virama -> "matra"; then
 *  base/matra component comparison, with two structural-severity escalations
 *  to "compound" before accepting a plain "base" label (non-Tamil output, or
 *  a cluster-count mismatch in the base component). */
export function classifyAksharaSub(refAkshara: string, hypAkshara: string): DaepCategory {
  if (refAkshara !== hypAkshara && multisetEqual(refAkshara, hypAkshara)) return "attach";
  if (refAkshara === hypAkshara + VIRAMA || hypAkshara === refAkshara + VIRAMA) return "matra";

  const r = splitAksharaComponents(refAkshara);
  const h = splitAksharaComponents(hypAkshara);
  const baseDiff = r.base !== h.base;
  const matraDiff = r.matra !== h.matra;

  if (baseDiff && matraDiff) return "compound";
  if (baseDiff) {
    if (!hasAnyTamilChar(h.base)) return "compound";
    if (clusterCount(r.base) !== clusterCount(h.base)) return "compound";
    return "base";
  }
  if (matraDiff) return "matra";
  return "compound";
}

/** Generic minimum-edit-distance alignment (ref vs hyp) with traceback,
 *  mirroring levenshtein_ops() in run_asis_daep.py. Returns the full op list
 *  (not just kinds) so sub/del ops can be traced back to the ref/hyp akshara
 *  they touched. */
function alignRefHypDetailed(ref: string[], hyp: string[]) {
  const n = ref.length;
  const m = hyp.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = 0; i <= n; i++) dp[i][0] = i;
  for (let j = 0; j <= m; j++) dp[0][j] = j;
  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      if (ref[i - 1] === hyp[j - 1]) {
        dp[i][j] = dp[i - 1][j - 1];
      } else {
        dp[i][j] = 1 + Math.min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]);
      }
    }
  }
  const ops: { kind: "match" | "sub" | "del" | "ins"; ri: number; hi: number }[] = [];
  let i = n;
  let j = m;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && ref[i - 1] === hyp[j - 1] && dp[i][j] === dp[i - 1][j - 1]) {
      ops.push({ kind: "match", ri: i - 1, hi: j - 1 });
      i--;
      j--;
    } else if (i > 0 && j > 0 && dp[i][j] === dp[i - 1][j - 1] + 1) {
      ops.push({ kind: "sub", ri: i - 1, hi: j - 1 });
      i--;
      j--;
    } else if (i > 0 && dp[i][j] === dp[i - 1][j] + 1) {
      ops.push({ kind: "del", ri: i - 1, hi: -1 });
      i--;
    } else {
      ops.push({ kind: "ins", ri: -1, hi: j - 1 });
      j--;
    }
  }
  ops.reverse();
  return ops;
}

export interface AsisDaepScore {
  a_total: number;
  a_intact: number;
  asis: number;
  daep_base: number;
  daep_matra: number;
  daep_attach: number;
  daep_compound: number;
}

export function scoreAsisDaep(refText: string, hypText: string): AsisDaepScore {
  const refA = aksharaSegments(refText);
  const hypA = aksharaSegments(hypText);
  const ops = alignRefHypDetailed(refA, hypA);

  const aTotal = refA.length;
  let aIntact = 0;
  const counts: Record<DaepCategory, number> = { base: 0, matra: 0, attach: 0, compound: 0 };

  for (const op of ops) {
    if (op.kind === "match") {
      aIntact++;
    } else if (op.kind === "sub") {
      const cat = classifyAksharaSub(refA[op.ri], hypA[op.hi]);
      counts[cat]++;
    } else if (op.kind === "del") {
      // A fully deleted akshara loses both its base and matra at once.
      counts.compound++;
    }
    // 'ins' has no reference akshara — not counted, matching the SDD formula.
  }

  const asis = aTotal > 0 ? aIntact / aTotal : 1.0;
  return {
    a_total: aTotal,
    a_intact: aIntact,
    asis,
    daep_base: counts.base,
    daep_matra: counts.matra,
    daep_attach: counts.attach,
    daep_compound: counts.compound,
  };
}
