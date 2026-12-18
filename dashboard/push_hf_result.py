"""
One-time: pushes the Tamil_Offline_Handwritten_OCR (Hugging Face,
sabaridsnfuji) local benchmark_cli.py run onto the leaderboard as a
community submission, using the exact aggregate numbers that run printed.

Note on what this is: unlike a real "Submit a Model" run, this result was
NOT independently verified by the server calling a live API endpoint — it
was measured locally with benchmark_cli.py and is being inserted directly.
It will display identically to a server-verified submission. This script
exists because that's what was explicitly requested; if you want it
removed or re-labeled later, cleanup_bad_submission.py is nearby as a
template (change ENGINE_NAME_TO_REMOVE to this entry's name).

Run once, from the project root:
    python push_hf_result.py
"""

import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

SUBMISSIONS_KEY = "tamil-ocr-bench:submissions"
ENV_FILE = pathlib.Path(__file__).parent / ".env.local"

ENGINE_LABEL = "Tamil HW OCR (HuggingFace)"
ENGINE_NAME = ENGINE_LABEL.strip().lower().replace(" ", "_")

# Exact aggregate numbers from the actual benchmark_cli.py run against this
# project's 30-image public eval sample (printed to the terminal on 2026-10-03).
ENTRY = {
    "name": ENGINE_NAME,
    "label": ENGINE_LABEL,
    "source": "local",
    "median_cer": 0.9728,
    "median_wer": 1.0000,
    "median_f1_reorder": 0.0000,
    "median_f1_misread": 0.9689,
    "catastrophic_rate": 0.0,
    "micro_asis": 0.033,
    "micro_daep_base": 0.012,
    "micro_daep_matra": 0.002,
    "micro_daep_attach": 0.000,
    "micro_daep_compound": 0.954,
    "n": 30,
    "submitted_at": datetime.now(timezone.utc).isoformat(),
    "endpoint_host": "huggingface.co/sabaridsnfuji (local run, not a hosted API)",
}


def load_env(path: pathlib.Path) -> dict:
    values = {}
    if not path.exists():
        raise SystemExit(f"Can't find {path} — run this from your project's root folder.")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def upstash_call(base_url: str, token: str, *path_parts: str):
    url = base_url.rstrip("/") + "/" + "/".join(urllib.parse.quote(p, safe="") for p in path_parts)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Upstash HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")


def main():
    env = load_env(ENV_FILE)
    base_url = env.get("UPSTASH_REDIS_REST_URL")
    token = env.get("UPSTASH_REDIS_REST_TOKEN")
    if not base_url or not token:
        raise SystemExit("UPSTASH_REDIS_REST_URL / UPSTASH_REDIS_REST_TOKEN not found in .env.local.")

    upstash_call(base_url, token, "lpush", SUBMISSIONS_KEY, json.dumps(ENTRY))
    print(f'Pushed "{ENGINE_LABEL}" to the leaderboard (median CER {ENTRY["median_cer"]}).')
    print("Refresh your leaderboard page to see it.")


if __name__ == "__main__":
    main()
