import manifestData from "@/data/eval-manifest.json";
import type { EvalItem } from "@/lib/types";
import { ENGINE_ORDER, ENGINE_LABEL, ENGINE_COLOR, ENGINE_GENERATION } from "@/lib/engines";
import { getRedis, ARENA_ELO_KEY } from "@/lib/redis";
import { ARENA_DEFAULT_ELO } from "@/lib/elo";
import ArenaRound from "@/components/ArenaRound";

export const dynamic = "force-dynamic";

const evalItems = manifestData as unknown as EvalItem[];

function pickRound() {
  const item = evalItems[Math.floor(Math.random() * evalItems.length)];
  const a = ENGINE_ORDER[Math.floor(Math.random() * ENGINE_ORDER.length)];
  let b = a;
  while (b === a) b = ENGINE_ORDER[Math.floor(Math.random() * ENGINE_ORDER.length)];
  return { item, engineA: a, engineB: b };
}

export default async function ArenaPage() {
  const { item, engineA, engineB } = pickRound();

  const redis = getRedis();
  let elos: Record<string, number> = {};
  if (redis) {
    try {
      elos = (await redis.hgetall<Record<string, number>>(ARENA_ELO_KEY)) ?? {};
    } catch {
      // fall through, standings just show the default Elo
    }
  }
  const standings = ENGINE_ORDER.map((name) => ({
    name,
    label: ENGINE_LABEL[name],
    color: ENGINE_COLOR[name],
    elo: elos[name] ?? ARENA_DEFAULT_ELO,
  })).sort((a, b) => b.elo - a.elo);

  return (
    <>
      <h1>Eval Arena</h1>
      <p className="subtitle">
        Read the Tamil text in the image yourself, then guess which of two anonymized engine outputs reads it
        more accurately, ground truth is hidden until you vote. This is a <strong>crowd-perception Elo</strong>,
        kept deliberately separate from the objective, CER-based{" "}
        <a href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>
          leaderboard
        </a>
        : it measures what looks right to a reader at a glance, not character-level ground truth.
      </p>

      <ArenaRound
        image_url={item.image_url}
        ground_truth={item.ground_truth}
        engineA={{
          name: engineA,
          label: ENGINE_LABEL[engineA],
          color: ENGINE_COLOR[engineA],
          prediction: item.predictions[engineA] ?? "",
        }}
        engineB={{
          name: engineB,
          label: ENGINE_LABEL[engineB],
          color: ENGINE_COLOR[engineB],
          prediction: item.predictions[engineB] ?? "",
        }}
      />

      <h2>Crowd Arena standings</h2>
      {!redis && (
        <p className="hint" style={{ marginBottom: 10 }}>
          Voting needs Upstash Redis configured, standings will populate once it's set up (see the README).
        </p>
      )}
      <table>
        <thead>
          <tr>
            <th>Engine</th>
            <th>Generation</th>
            <th className="num">Arena Elo</th>
          </tr>
        </thead>
        <tbody>
          {standings.map((s) => (
            <tr key={s.name}>
              <td>
                <span className="engine-dot" style={{ background: s.color }} />
                {s.label}
              </td>
              <td>
                <span className="badge" style={{ background: "var(--surface-alt)", color: "var(--ink-secondary)", border: "1px solid var(--border)" }}>
                  {ENGINE_GENERATION[s.name]}
                </span>
              </td>
              <td className="num">{Math.round(s.elo)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
