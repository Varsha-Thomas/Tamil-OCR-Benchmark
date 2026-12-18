import { Redis } from "@upstash/redis";

let client: Redis | null = null;

/** Lazily create the Upstash Redis client from env vars. Returns null when the
 *  env vars aren't configured (e.g. local dev without a .env.local) so callers
 *  can fall back to "seed data only" instead of crashing. */
export function getRedis(): Redis | null {
  if (client) return client;
  const url = process.env.UPSTASH_REDIS_REST_URL;
  const token = process.env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token) return null;
  client = new Redis({ url, token });
  return client;
}

export const SUBMISSIONS_KEY = "tamil-ocr-bench:submissions";
export const ARENA_ELO_KEY = "tamil-ocr-bench:arena-elo";
