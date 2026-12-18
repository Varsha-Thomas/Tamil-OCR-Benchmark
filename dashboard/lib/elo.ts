// Standard Elo update for the Eval Arena's crowd-perception ranking — this is
// deliberately separate from the leaderboard's CER-based scores (see
// app/arena/page.tsx): it measures what a reader perceives as more accurate
// at a glance, not ground-truth character accuracy.

export const ARENA_DEFAULT_ELO = 1000;

export function updateElo(
  eloA: number,
  eloB: number,
  result: "a" | "b" | "tie",
  k = 24
): [number, number] {
  const expectedA = 1 / (1 + Math.pow(10, (eloB - eloA) / 400));
  const expectedB = 1 - expectedA;
  const scoreA = result === "a" ? 1 : result === "b" ? 0 : 0.5;
  const scoreB = 1 - scoreA;
  return [eloA + k * (scoreA - expectedA), eloB + k * (scoreB - expectedB)];
}
