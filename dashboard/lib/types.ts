export interface EvalItem {
  dataset: string;
  stem: string;
  image_file: string;
  ground_truth: string;
  avg_cer: number;
  predictions: Record<string, string | null>;
  id: string;
  image_url: string;
}

export interface SeedEngine {
  name: string;
  label: string;
  // "benchmark" = one of the paper's seven engines; "added" = scored on the same
  // full corpus after the paper's engine list was fixed.
  source: "benchmark" | "added";
  median_cer: number;
  median_wer: number;
  median_f1_reorder: number;
  median_f1_misread: number;
  catastrophic_rate: number;
  micro_asis: number;
  micro_daep_base: number;
  micro_daep_matra: number;
  micro_daep_attach: number;
  micro_daep_compound: number;
  n: number;
}

export interface SubmittedEngine {
  name: string;
  label: string;
  // "submission" = a real Submit-a-Model run, independently verified by the
  // server calling the live endpoint. "local" = a result measured with the
  // local benchmark_cli.py and entered directly — not server-verified, and
  // displayed with its own distinct badge so the two are never confused.
  source: "submission" | "local";
  median_cer: number;
  median_wer: number;
  median_f1_reorder: number;
  median_f1_misread: number;
  catastrophic_rate: number;
  micro_asis: number;
  micro_daep_base: number;
  micro_daep_matra: number;
  micro_daep_attach: number;
  micro_daep_compound: number;
  n: number;
  submitted_at: string;
  endpoint_host: string;
}

export type LeaderboardEngine = SeedEngine | SubmittedEngine;

export interface SubmitRequest {
  engine_name: string;
  endpoint_url: string;
  method: "GET" | "POST";
  headers_json: string;
  body_template_json: string;
  response_path: string;
}
