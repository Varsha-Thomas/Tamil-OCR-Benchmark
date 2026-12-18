import { NextResponse } from "next/server";
import { getRedis, ARENA_ELO_KEY } from "@/lib/redis";
import { ARENA_DEFAULT_ELO, updateElo } from "@/lib/elo";
import { ENGINE_ORDER } from "@/lib/engines";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  let body: { engine_a?: string; engine_b?: string; winner?: "a" | "b" | "tie" };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Request body must be JSON" }, { status: 400 });
  }

  const { engine_a, engine_b, winner } = body;
  if (
    !engine_a ||
    !engine_b ||
    engine_a === engine_b ||
    !ENGINE_ORDER.includes(engine_a) ||
    !ENGINE_ORDER.includes(engine_b)
  ) {
    return NextResponse.json({ error: "engine_a and engine_b must be two different known engines" }, { status: 400 });
  }
  if (winner !== "a" && winner !== "b" && winner !== "tie") {
    return NextResponse.json({ error: 'winner must be "a", "b", or "tie"' }, { status: 400 });
  }

  const redis = getRedis();
  if (!redis) {
    return NextResponse.json(
      { error: "Arena voting needs Upstash Redis configured (UPSTASH_REDIS_REST_URL/TOKEN)" },
      { status: 503 }
    );
  }

  try {
    const elos = (await redis.hgetall<Record<string, number>>(ARENA_ELO_KEY)) ?? {};
    const eloA = elos[engine_a] ?? ARENA_DEFAULT_ELO;
    const eloB = elos[engine_b] ?? ARENA_DEFAULT_ELO;
    const [newA, newB] = updateElo(eloA, eloB, winner);
    await redis.hset(ARENA_ELO_KEY, { [engine_a]: newA, [engine_b]: newB });
    return NextResponse.json({ ok: true, elo: { [engine_a]: newA, [engine_b]: newB } });
  } catch (err) {
    console.error("arena/vote: redis write failed", err);
    return NextResponse.json({ error: "Vote wasn't saved (storage error)" }, { status: 500 });
  }
}
