"""
Sarvam AI (gemma4, vision-capable) wired up as a benchmark_cli.py --model-file.

Why this exists: Sarvam's dedicated OCR model ("Sarvam Vision") is only reachable
through an async, job-based Document AI API (submit a job, poll, fetch results) —
it does not accept a single synchronous image-in/text-out call, so it can't be
plugged into the site's "Submit a Model" page (which POSTs one image per request
and expects an immediate JSON reply) or into this CLI's recognize() contract
without a much bigger rewrite. gemma4 is Sarvam's general-purpose vision-capable
chat model, reachable with one synchronous call — weaker at OCR specifically, but
the one that actually fits this project's "call it once per image" shape.

Setup:
    1. Get a key from https://dashboard.sarvam.ai (or wherever Sarvam issues keys)
       and paste it below, or set SARVAM_API_KEY as an environment variable.
    2. pip install nothing extra — this uses only the standard library.

Run:
    python benchmark_cli.py --model-file sample_model_sarvam.py --base-url https://your-deployment.vercel.app

Note: the eval set has a handful of PNGs mixed in with JPEGs. This always labels
the data URI as "image/jpeg" since the base64_content is what actually matters for
most providers' decoders — if Sarvam is strict about the declared mime matching the
real bytes, PNG images (the synthetic_r_tamil_sample ones) may be the one subset
that fails while the rest work; that's a real possibility to watch for, not a bug
in this script.
"""

import base64
import json
import os
import urllib.error
import urllib.request

SARVAM_API_KEY = os.environ.get("SARVAM_API_KEY", "YOUR_SARVAM_API_KEY_HERE")
ENDPOINT = "https://api.sarvam.ai/v2/chat/completions"
PROMPT = "Read the Tamil text in this image and return only the exact text you see, nothing else. Do not translate, explain, or add punctuation that is not in the image."


def recognize(image_path: str) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    payload = json.dumps(
        {
            "model": "gemma4",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": PROMPT},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    ],
                }
            ],
            # Sarvam's own documented example uses 0.1, not 0 — some providers
            # reject an exact 0 as an invalid parameter value, which would
            # explain a 400 on every single image rather than just some.
            "temperature": 0.1,
            "max_tokens": 300,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        ENDPOINT,
        data=payload,
        headers={"Content-Type": "application/json", "api-subscription-key": SARVAM_API_KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        # Surface Sarvam's actual error message instead of a bare status code —
        # the CLI prints repr(exception) per failing image, so this is what
        # will show up in the terminal.
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Sarvam HTTP {e.code}: {body}") from None

    return data["choices"][0]["message"]["content"]
