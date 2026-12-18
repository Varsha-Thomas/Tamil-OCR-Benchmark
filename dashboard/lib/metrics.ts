// Grapheme-aware Tamil OCR scoring — CER / WER / catastrophic-failure detection.
//
// Ported from the project's established methodology (Sarvam Indic OCR Bench's
// metrics.py normalization/loop-detection approach, adapted to Tamil grapheme
// clusters per this project's own grapheme-aware CER definition used in the
// paper). Pure TypeScript, no native deps, so it runs unmodified in a Vercel
// serverless/edge function.

// ---------- text normalization ----------

const ZW_CHARS = /[​‌‍﻿]/g; // ZWSP, ZWNJ, ZWJ, BOM
const HTML_TAG = /<[^>]+>/g;
const MD_BULLET = /^[ \t]*[-*•][ \t]+/gm;
const MD_LIST_NUM = /^[ \t]*\d+[.)][ \t]+/gm;
const MD_EMPHASIS = /[*_`~]+/g;
const SMART_QUOTES: [RegExp, string][] = [
  [/[‘’]/g, "'"],
  [/[“”]/g, '"'],
];
const INDIC_DANDA = /[।॥]/g; // danda / double danda -> "."
const MULTI_SPACE = /[ \t]+/g;
const MULTI_NEWLINE = /\n{2,}/g;

/** Collapse any run of the same character beyond `max` repeats (garbage/loop artifact). */
function collapseLongCharRuns(text: string, max = 4): string {
  return text.replace(/(.)\1{4,}/gu, (match, ch) => ch.repeat(max));
}

/** Strip isolated filler-character runs (e.g. "....." / "_____" / "-----") used as padding. */
function stripFillerCharRuns(text: string): string {
  return text.replace(/([.\-_=~])\1{3,}/g, "");
}

export function normalizeText(raw: string): string {
  let t = raw ?? "";
  t = t.replace(HTML_TAG, " ");
  t = t.replace(ZW_CHARS, "");
  t = t.replace(MD_BULLET, "");
  t = t.replace(MD_LIST_NUM, "");
  t = t.replace(MD_EMPHASIS, "");
  for (const [re, rep] of SMART_QUOTES) t = t.replace(re, rep);
  t = t.replace(INDIC_DANDA, ".");
  t = t.replace(/\s*([.,])\s*/g, "$1 "); // normalize spacing around . and ,
  t = collapseLongCharRuns(t);
  t = stripFillerCharRuns(t);
  t = t.replace(MULTI_NEWLINE, "\n");
  t = t.replace(MULTI_SPACE, " ");
  return t.trim();
}

// ---------- catastrophic / loop detection ----------

export interface CatastrophicFlags {
  tailWordLoop: boolean;
  tailCharLoop: boolean;
  tailBlockLoop: boolean;
  lengthExplosion: boolean;
  any: boolean;
}

/** A short word sequence repeating >= `minRepeats` times at the tail of the output. */
function detectTailWordLoop(text: string, minRepeats = 4): boolean {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (words.length < minRepeats * 2) return false;
  for (let wlen = 1; wlen <= 4; wlen++) {
    const tail = words.slice(-wlen * minRepeats);
    if (tail.length < wlen * minRepeats) continue;
    const unit = tail.slice(0, wlen).join(" ");
    let ok = true;
    for (let i = 0; i < minRepeats; i++) {
      if (tail.slice(i * wlen, (i + 1) * wlen).join(" ") !== unit) {
        ok = false;
        break;
      }
    }
    if (ok && unit.length > 0) return true;
  }
  return false;
}

/** A short character sequence repeating many times at the tail (no backreference regex — O(n)). */
function detectTailCharLoop(text: string, minRepeats = 8): boolean {
  const s = text.replace(/\s+/g, "");
  if (s.length < minRepeats * 1) return false;
  for (let clen = 1; clen <= 3; clen++) {
    const need = clen * minRepeats;
    if (s.length < need) continue;
    const tail = s.slice(-need);
    const unit = tail.slice(0, clen);
    let ok = true;
    for (let i = 0; i < minRepeats; i++) {
      if (tail.slice(i * clen, (i + 1) * clen) !== unit) {
        ok = false;
        break;
      }
    }
    if (ok) return true;
  }
  return false;
}

/** A larger text block (line/sentence) repeating consecutively at the tail. */
function detectTailBlockLoop(text: string, minRepeats = 3): boolean {
  const blocks = text.split(/\n+/).filter((b) => b.trim().length > 0);
  if (blocks.length < minRepeats) return false;
  const tail = blocks.slice(-minRepeats);
  const unit = tail[0].trim();
  if (unit.length < 3) return false;
  return tail.every((b) => b.trim() === unit);
}

/** Output far longer than reference => almost certainly a hallucination/loop, not real content. */
function detectLengthExplosion(hyp: string, ref: string, multiple = 6): boolean {
  if (ref.length < 3) return false;
  return hyp.length > ref.length * multiple && hyp.length > 40;
}

export function detectCatastrophic(hyp: string, ref: string): CatastrophicFlags {
  const tailWordLoop = detectTailWordLoop(hyp);
  const tailCharLoop = detectTailCharLoop(hyp);
  const tailBlockLoop = detectTailBlockLoop(hyp);
  const lengthExplosion = detectLengthExplosion(hyp, ref);
  return {
    tailWordLoop,
    tailCharLoop,
    tailBlockLoop,
    lengthExplosion,
    any: tailWordLoop || tailCharLoop || tailBlockLoop || lengthExplosion,
  };
}

// ---------- grapheme clustering (Tamil-aware) ----------

// Tamil combining marks (matras) + vowel signs + virama + ZWJ/ZWNJ that attach to
// the preceding base letter. A grapheme cluster = one base codepoint followed by
// zero or more of these.
const TAMIL_COMBINING = /[ஂஃா-்ௗ‌‍]/;

export function toGraphemeClusters(text: string): string[] {
  const clusters: string[] = [];
  const chars = Array.from(text); // iterate by codepoint, not UTF-16 unit
  let i = 0;
  while (i < chars.length) {
    let cluster = chars[i];
    i++;
    while (i < chars.length && TAMIL_COMBINING.test(chars[i])) {
      cluster += chars[i];
      i++;
    }
    clusters.push(cluster);
  }
  return clusters;
}

// ---------- edit distance ----------

export function levenshtein<T>(a: T[], b: T[]): number {
  const n = a.length;
  const m = b.length;
  if (n === 0) return m;
  if (m === 0) return n;
  let prev = new Array(m + 1);
  let curr = new Array(m + 1);
  for (let j = 0; j <= m; j++) prev[j] = j;
  for (let i = 1; i <= n; i++) {
    curr[0] = i;
    for (let j = 1; j <= m; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
    }
    [prev, curr] = [curr, prev];
  }
  return prev[m];
}

// ---------- edit-distance alignment with traceback (for reorder/misread split) ----------

export type EditOp =
  | { kind: "match"; hyp: string; ref: string }
  | { kind: "sub"; hyp: string; ref: string }
  | { kind: "del"; ref: string }
  | { kind: "ins"; hyp: string };

/** Same DP as levenshtein() but keeps a backpointer grid so we can recover which
 *  clusters were substituted for which — needed to tell a reorder-type error
 *  (same base letter, matra differs) from a real misread (different base). */
export function alignWithOps(hyp: string[], ref: string[]): EditOp[] {
  const n = hyp.length;
  const m = ref.length;
  const dist: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  // 0 = diag/match, 1 = sub, 2 = delete-from-ref (up), 3 = insert-from-hyp (left)
  const back: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));

  for (let i = 0; i <= n; i++) {
    dist[i][0] = i;
    back[i][0] = 3;
  }
  for (let j = 0; j <= m; j++) {
    dist[0][j] = j;
    back[0][j] = 2;
  }
  back[0][0] = -1;

  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      if (hyp[i - 1] === ref[j - 1]) {
        dist[i][j] = dist[i - 1][j - 1];
        back[i][j] = 0;
        continue;
      }
      const subCost = dist[i - 1][j - 1] + 1;
      const delCost = dist[i][j - 1] + 1; // consumes a ref cluster with no hyp match
      const insCost = dist[i - 1][j] + 1; // consumes a hyp cluster with no ref match
      const best = Math.min(subCost, delCost, insCost);
      dist[i][j] = best;
      back[i][j] = best === subCost ? 1 : best === delCost ? 2 : 3;
    }
  }

  const ops: EditOp[] = [];
  let i = n;
  let j = m;
  while (i > 0 || j > 0) {
    const move = i > 0 && j > 0 ? back[i][j] : i === 0 ? 2 : 3;
    if (move === 0) {
      ops.push({ kind: "match", hyp: hyp[i - 1], ref: ref[j - 1] });
      i--;
      j--;
    } else if (move === 1) {
      ops.push({ kind: "sub", hyp: hyp[i - 1], ref: ref[j - 1] });
      i--;
      j--;
    } else if (move === 2) {
      ops.push({ kind: "del", ref: ref[j - 1] });
      j--;
    } else {
      ops.push({ kind: "ins", hyp: hyp[i - 1] });
      i--;
    }
  }
  ops.reverse();
  return ops;
}

/** Split a grapheme cluster into its base codepoint and its combining tail
 *  (matra/vowel-sign/virama/ZWJ run). */
export function splitBaseMatra(cluster: string): { base: string; matra: string } {
  const chars = Array.from(cluster);
  return { base: chars[0] ?? "", matra: chars.slice(1).join("") };
}

/** A substitution where the base letter matches but the matra/vowel-sign differs
 *  is a structural "reorder"-type error (the akshara's skeleton was recognized,
 *  just mis-vocalized); anything else is a genuine "misread". */
export function classifySub(hyp: string, ref: string): "reorder" | "misread" {
  const h = splitBaseMatra(hyp);
  const r = splitBaseMatra(ref);
  return h.base === r.base && h.matra !== r.matra ? "reorder" : "misread";
}

export interface EditBreakdown {
  sub: number;
  del: number;
  ins: number;
  reorderCount: number;
  misreadCount: number;
}

/** Mirrors the project's own grapheme_cer_wer_f1_results schema: every
 *  deletion/insertion counts as "misread" (there's no matra to compare against),
 *  and each substitution is split into reorder vs. misread by classifySub(). */
export function breakdownEdits(hypGraphemes: string[], refGraphemes: string[]): EditBreakdown {
  const ops = alignWithOps(hypGraphemes, refGraphemes);
  let sub = 0;
  let del = 0;
  let ins = 0;
  let reorderCount = 0;
  let misreadCount = 0;
  for (const op of ops) {
    if (op.kind === "sub") {
      sub++;
      if (classifySub(op.hyp, op.ref) === "reorder") reorderCount++;
      else misreadCount++;
    } else if (op.kind === "del") {
      del++;
      misreadCount++;
    } else if (op.kind === "ins") {
      ins++;
      misreadCount++;
    }
  }
  return { sub, del, ins, reorderCount, misreadCount };
}

// ---------- cosmetic whitespace equalization ----------

/** If hyp/ref differ ONLY in whitespace, collapse both to the same whitespace-free
 *  form before scoring, so space<->newline tokenization artifacts don't get
 *  counted as substitutions. */
export function equalizeSpaceOnlyIssues(hyp: string, ref: string): [string, string] {
  const stripWs = (s: string) => s.replace(/\s+/g, "");
  if (stripWs(hyp) === stripWs(ref)) {
    const collapsed = stripWs(ref);
    return [collapsed, collapsed];
  }
  return [hyp, ref];
}

// ---------- scoring ----------

export interface ImageScore {
  cer: number;
  wer: number;
  f1_reorder: number;
  f1_misread: number;
  n_clusters: number;
  sub: number;
  del: number;
  ins: number;
  reorder_count: number;
  misread_count: number;
  catastrophic: boolean;
  flags: CatastrophicFlags;
}

export function scoreOne(hypRaw: string, refRaw: string, catastrophicThreshold = 5.0): ImageScore {
  const hypNorm = normalizeText(hypRaw);
  const refNorm = normalizeText(refRaw);
  const flags = detectCatastrophic(hypNorm, refNorm);

  const [hyp, ref] = equalizeSpaceOnlyIssues(hypNorm, refNorm);

  const refGraphemes = toGraphemeClusters(ref);
  const hypGraphemes = toGraphemeClusters(hyp);
  const { sub, del, ins, reorderCount, misreadCount } = breakdownEdits(hypGraphemes, refGraphemes);
  const nClusters = refGraphemes.length;
  const cer = nClusters > 0 ? (sub + del + ins) / nClusters : hypGraphemes.length > 0 ? 1 : 0;
  // Reorder/misread-decomposed CER: a structural ("reorder") component plus a
  // genuine-misrecognition component, which sum back to the plain CER above —
  // mirrors the project's own grapheme_cer_wer_f1_results.csv columns.
  const f1_reorder = nClusters > 0 ? reorderCount / nClusters : 0;
  const f1_misread = nClusters > 0 ? misreadCount / nClusters : hypGraphemes.length > 0 ? 1 : 0;

  const refWords = ref.split(/\s+/).filter(Boolean);
  const hypWords = hyp.split(/\s+/).filter(Boolean);
  const werDist = levenshtein(hypWords, refWords);
  const wer = refWords.length > 0 ? werDist / refWords.length : hypWords.length > 0 ? 1 : 0;

  const catastrophic = flags.any || cer >= catastrophicThreshold;

  return {
    cer,
    wer,
    f1_reorder,
    f1_misread,
    n_clusters: nClusters,
    sub,
    del,
    ins,
    reorder_count: reorderCount,
    misread_count: misreadCount,
    catastrophic,
    flags,
  };
}

export function median(values: number[]): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 !== 0 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

export interface AggregateScore {
  median_cer: number;
  median_wer: number;
  median_f1_reorder: number;
  median_f1_misread: number;
  catastrophic_rate: number;
  n: number;
}

export function aggregate(scores: ImageScore[]): AggregateScore {
  return {
    median_cer: median(scores.map((s) => s.cer)),
    median_wer: median(scores.map((s) => s.wer)),
    median_f1_reorder: median(scores.map((s) => s.f1_reorder)),
    median_f1_misread: median(scores.map((s) => s.f1_misread)),
    catastrophic_rate: scores.length > 0 ? scores.filter((s) => s.catastrophic).length / scores.length : 0,
    n: scores.length,
  };
}
