import os, sys, io, time, zipfile, requests
from pathlib import Path
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None
IMAGES_DIR = Path("data/raw/indicstr12_sample/images")
OUT_DIR = Path("data/raw/indicstr12_sample/" + ("sarvam_output_test" if LIMIT else "sarvam_output"))
RAW_DIR = OUT_DIR / "_raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
images = sorted(p for p in IMAGES_DIR.glob("*") if p.suffix.lower() in MIME)
if LIMIT: images = images[:LIMIT]

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
TERMINAL = {"completed", "partially_completed", "failed", "rejected"}
done = skipped = failed = 0

for p in images:
    out = OUT_DIR / f"{p.stem}.txt"
    if out.exists():
        skipped += 1; continue
    try:
        with open(p, "rb") as f:
            job = client.doc_ai.digitise(file=[(p.name, f, MIME[p.suffix.lower()])],
                                         language="ta-IN", output_format="md")
        for _ in range(100):
            st = client.doc_ai.get_status(job_id=job.job_id)
            if st.status.lower() in TERMINAL: break
            time.sleep(3)
        if st.status.lower() not in ("completed", "partially_completed"):
            print("FAIL", p.name, st.status, flush=True); failed += 1; continue
        dl = client.doc_ai.get_download_url(job_id=job.job_id)
        data = requests.request(dl.method, dl.url, timeout=120).content
        (RAW_DIR / f"{p.stem}.bin").write_bytes(data)
        if data[:2] == b"PK":
            z = zipfile.ZipFile(io.BytesIO(data))
            names = [n for n in z.namelist() if n.lower().endswith(".md")]
            text = z.read(names[0]).decode("utf-8") if names else ""
        else:
            text = data.decode("utf-8", errors="replace")
        out.write_text(text.strip(), encoding="utf-8")
        done += 1; print("OK", p.name, flush=True)
    except (ApiError, requests.RequestException, KeyError, IndexError) as e:
        print("FAIL", p.name, type(e).__name__, str(e)[:200], flush=True); failed += 1

print(f"done={done} skipped={skipped} failed={failed}")
