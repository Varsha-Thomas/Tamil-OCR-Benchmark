import { NextResponse } from "next/server";
import seed from "@/data/seed-leaderboard.json";
import { getRedis, SUBMISSIONS_KEY } from "@/lib/redis";
import type { LeaderboardEngine, SubmittedEngine } from "@/lib/types";

export const dynamic = "force-dynamic";

export async function GET() {
  const engines: LeaderboardEngine[] = [...(seed.engines as LeaderboardEngine[])];

  const redis = getRedis();
  if (redis) {
    try {
      const submitted = await redis.lrange<SubmittedEngine>(SUBMISSIONS_KEY, 0, -1);
      // Latest submission per engine name wins (re-submitting updates your row).
      const byName = new Map<string, SubmittedEngine>();
      for (const row of submitted) byName.set(row.name, row);
      for (const row of byName.values()) engines.push(row);
    } catch (err) {
      // Redis misconfigured/unreachable — still serve the seed leaderboard.
      console.error("leaderboard: redis read failed", err);
    }
  }

  engines.sort((a, b) => a.median_cer - b.median_cer);
  return NextResponse.json({ engines, redis_configured: !!redis });
}
