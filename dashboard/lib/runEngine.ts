import fs from "node:fs/promises";
import path from "node:path";
import type { EvalItem } from "./types";

/** Dotted-path lookup into a parsed JSON response. Numeric segments index arrays,
 *  matching the existing local tool's convention (e.g. "choices.0.text"). */
export function getByPath(obj: unknown, dotted: string): unknown {
  const parts = dotted.split(".").filter(Boolean);
  let cur: unknown = obj;
  for (const part of parts) {
    if (cur == null) return undefined;
    if (Array.isArray(cur)) {
      const idx = Number(part);
      cur = Number.isFinite(idx) ? cur[idx] : undefined;
    } else if (typeof cur === "object") {
      cur = (cur as Record<string, unknown>)[part];
    } else {
      return undefined;
    }
  }
  return cur;
}

export interface EngineCallResult {
  id: string;
  prediction: string | null;
  error: string | null;
}

const FETCH_TIMEOUT_MS = 20_000;

async function fetchWithTimeout(url: string, init: RequestInit, timeoutMs: number): Promise<Response> {
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(t);
  }
}

/** Calls the user's endpoint once per eval image, sequentially (mirrors the
 *  existing local tool's behavior — no retry/backoff, small eval set by design). */
export async function runEngineOverEvalSet(
  items: EvalItem[],
  opts: {
    endpointUrl: string;
    method: "GET" | "POST";
    headers: Record<string, string>;
    bodyTemplate: unknown;
    responsePath: string;
    imagesDir: string;
  }
): Promise<EngineCallResult[]> {
  const results: EngineCallResult[] = [];

  for (const item of items) {
    try {
      const imgPath = path.join(opts.imagesDir, path.basename(item.image_url));
      const buf = await fs.readFile(imgPath);
      const b64 = buf.toString("base64");

      let body: string | undefined;
      let headers = { "Content-Type": "application/json", ...opts.headers };
      if (opts.method === "POST") {
        // Plain substring replace, not just a whole-quoted-value match — many
        // vision APIs (OpenAI-style "image_url", Sarvam's chat/completions, …)
        // need the base64 embedded inside a longer string, e.g.
        // "data:image/jpeg;base64,{image_b64}", not as a standalone field.
        // Base64 only uses JSON-safe characters, so no escaping is needed.
        const bodyStr = JSON.stringify(opts.bodyTemplate).replace(/\{image_b64\}/g, b64);
        body = bodyStr;
      }

      const res = await fetchWithTimeout(
        opts.endpointUrl,
        { method: opts.method, headers, body },
        FETCH_TIMEOUT_MS
      );

      if (!res.ok) {
        results.push({ id: item.id, prediction: null, error: `HTTP ${res.status}` });
        continue;
      }
      const json = await res.json();
      const pred = getByPath(json, opts.responsePath);
      if (typeof pred !== "string") {
        results.push({ id: item.id, prediction: null, error: `response_path "${opts.responsePath}" did not resolve to a string` });
        continue;
      }
      results.push({ id: item.id, prediction: pred, error: null });
    } catch (err: any) {
      results.push({ id: item.id, prediction: null, error: String(err?.message ?? err) });
    }
  }

  return results;
}
