"""
One-time cleanup: removes the broken "sarvam-gemma" entry from your Redis
submissions list (the one from the earlier failed Sarvam attempt, where all
30 calls errored out but the site saved it to the leaderboard anyway as
CER 1.0000 / WER 1.0000 — not a real measurement of anything).

This reads your Upstash credentials straight out of .env.local, the same
file your Next.js app already uses — nothing to paste in here, and this
script never prints your key.

Run once, from the project root (same folder as .env.local):
    python cleanup_bad_submission.py

Safe to delete this file afterwards — it's a one-off tool, not part of the
running site.
"""

import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

ENGINE_NAME_TO_REMOVE = "sarvam-gemma"
SUBMISSIONS_KEY = "tamil-ocr-bench:submissions"
ENV_FILE = pathlib.Path(__file__).parent / ".env.local"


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

    result = upstash_call(base_url, token, "lrange", SUBMISSIONS_KEY, "0", "-1")
    raw_items = result.get("result", [])
    print(f"Found {len(raw_items)} submission(s) in Redis.")

    kept = []
    removed = 0
    for raw in raw_items:
        row = json.loads(raw)
        if row.get("name") == ENGINE_NAME_TO_REMOVE:
            removed += 1
            print(f"  Removing: {row.get('label', row.get('name'))} (submitted_at={row.get('submitted_at')})")
        else:
            kept.append(raw)

    if removed == 0:
        print(f'No entry named "{ENGINE_NAME_TO_REMOVE}" found — nothing to do.')
        return

    # Rebuild the list, preserving original (newest-first) order.
    upstash_call(base_url, token, "del", SUBMISSIONS_KEY)
    for raw in kept:
        upstash_call(base_url, token, "rpush", SUBMISSIONS_KEY, raw)

    print(f"Removed {removed} entr{'y' if removed == 1 else 'ies'}. {len(kept)} submission(s) remain.")
    print("Refresh your leaderboard page to confirm it's gone.")


if __name__ == "__main__":
    main()
