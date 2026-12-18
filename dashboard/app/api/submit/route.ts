import { NextResponse } from "next/server";
import path from "node:path";
import manifestData from "@/data/eval-manifest.json";
import { scoreOne, aggregate } from "@/lib/metrics";
import { scoreAsisDaep } from "@/lib/asisDaep";
import { runEngineOverEvalSet } from "@/lib/runEngine";
import { getRedis, SUBMISSIONS_KEY } from "@/lib/redis";
import type { EvalItem, SubmitRequest, SubmittedEngine } from "@/lib/types";

export const dynamic = "force-dynamic";
export const maxDuration = 60; // seconds — Vercel Hobby plan ceiling

const PRIVATE_HOST_PATTERNS = [
  /^localhost$/i,
  /^127\./,
  /^0\.0\.0\.0$/,
  /^10\./,
  /^172\.(1[6-9]|2\d|3[0-1])\./,
  /^192\.168\./,
  /^169\.254\./,
  /^\[?::1\]?$/,
  /^\[?fc[0-9a-f]{2}:/i,
  /^\[?fe80:/i,
];

function validateEndpoint(raw: string): { ok: true; url: URL } | { ok: false; error: string } {
  let url: URL;
  try {
    url = new URL(raw);
  } catch {
    return { ok: false, error: "endpoint_url is not a valid URL" };
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    return { ok: false, error: "endpoint_url must be http or https" };
  }
  if (PRIVATE_HOST_PATTERNS.some((re) => re.test(url.hostname))) {
    return { ok: false, error: "endpoint_url may not point at a private/loopback address" };
  }
  return { ok: true, url };
}

export async function POST(req: Request) {
  let body: SubmitRequest;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Request body must be JSON" }, { status: 400 });
  }

  const { engine_name, endpoint_url, method, headers_json, body_template_json, response_path } = body;

  if (!engine_name || !engine_name.trim()) {
    return NextResponse.json({ error: "engine_name is required" }, { status: 400 });
  }
  if (!/^[a-zA-Z0-9][a-zA-Z0-9 _.\-]{0,39}$/.test(engine_name.trim())) {
    return NextResponse.json({ error: "engine_name must be 1-40 chars: letters, numbers, spaces, _ . -" }, { status: 400 });
  }
  if (!response_path || !response_path.trim()) {
    return NextResponse.json({ error: "response_path is required (e.g. result.text)" }, { status: 400 });
  }
  const check = validateEndpoint(endpoint_url ?? "");
  if (!check.ok) return NextResponse.json({ error: check.error }, { status: 400 });

  let headers: Record<string, string> = {};
  try {
    headers = headers_json?.trim() ? JSON.parse(headers_json) : {};
  } catch {
    return NextResponse.json({ error: "headers_json is not valid JSON" }, { status: 400 });
  }

  let bodyTemplate: unknown = {};
  const methodNorm = (method ?? "POST").toUpperCase() === "GET" ? "GET" : "POST";
  if (methodNorm === "POST") {
    try {
      bodyTemplate = body_template_json?.trim() ? JSON.parse(body_template_json) : {};
    } catch {
      return NextResponse.json({ error: "body_template_json is not valid JSON" }, { status: 400 });
    }
    if (JSON.stringify(bodyTemplate).indexOf("{image_b64}") === -1) {
      return NextResponse.json(
        { error: 'body_template_json must contain the literal placeholder "{image_b64}"' },
        { status: 400 }
      );
    }
  }

  const items = manifestData as unknown as EvalItem[];
  const imagesDir = path.join(process.cwd(), "public", "images");

  const callResults = await runEngineOverEvalSet(items, {
    endpointUrl: check.url.toString(),
    method: methodNorm,
    headers,
    bodyTemplate,
    responsePath: response_path.trim(),
    imagesDir,
  });

  const byId = new Map(callResults.map((r) => [r.id, r]));
  const perImage = items.map((item) => {
    const call = byId.get(item.id);
    const prediction = call?.prediction ?? "";
    const score = scoreOne(prediction, item.ground_truth);
    // ASIS/DAEP excludes catastrophic images from aggregation, same as the
    // project's own run_asis_daep_v2.py (a hallucinating/looping output
    // corrupts akshara segmentation far worse than it corrupts plain CER).
    const asisDaep = score.catastrophic ? null : scoreAsisDaep(item.ground_truth, prediction);
    return {
      id: item.id,
      dataset: item.dataset,
      ground_truth: item.ground_truth,
      prediction,
      error: call?.error ?? null,
      ...score,
      asis_daep: asisDaep,
    };
  });

  const failedCalls = perImage.filter((r) => r.error).length;
  const agg = aggregate(perImage);

  // Micro ASIS/DAEP: sum of counts across all non-catastrophic images, divided
  // once at the end — matches the project's own "micro" aggregation (as
  // opposed to "macro", the mean of per-image ratios).
  const adRows = perImage.map((r) => r.asis_daep).filter((x): x is NonNullable<typeof x> => x !== null);
  const totalA = adRows.reduce((s, r) => s + r.a_total, 0);
  const totalIntact = adRows.reduce((s, r) => s + r.a_intact, 0);
  const totalBase = adRows.reduce((s, r) => s + r.daep_base, 0);
  const totalMatra = adRows.reduce((s, r) => s + r.daep_matra, 0);
  const totalAttach = adRows.reduce((s, r) => s + r.daep_attach, 0);
  const totalCompound = adRows.reduce((s, r) => s + r.daep_compound, 0);

  const entry: SubmittedEngine = {
    name: engine_name.trim().toLowerCase().replace(/\s+/g, "_"),
    label: engine_name.trim(),
    source: "submission",
    median_cer: agg.median_cer,
    median_wer: agg.median_wer,
    median_f1_reorder: agg.median_f1_reorder,
    median_f1_misread: agg.median_f1_misread,
    catastrophic_rate: agg.catastrophic_rate,
    micro_asis: totalA > 0 ? totalIntact / totalA : 1,
    micro_daep_base: totalA > 0 ? totalBase / totalA : 0,
    micro_daep_matra: totalA > 0 ? totalMatra / totalA : 0,
    micro_daep_attach: totalA > 0 ? totalAttach / totalA : 0,
    micro_daep_compound: totalA > 0 ? totalCompound / totalA : 0,
    n: agg.n,
    submitted_at: new Date().toISOString(),
    endpoint_host: check.url.hostname,
  };

  const redis = getRedis();
  let saved = false;
  if (redis) {
    try {
      await redis.lpush(SUBMISSIONS_KEY, entry);
      saved = true;
    } catch (err) {
      console.error("submit: redis write failed", err);
    }
  }

  return NextResponse.json({
    result: entry,
    per_image: perImage,
    failed_calls: failedCalls,
    saved_to_leaderboard: saved,
  });
}
