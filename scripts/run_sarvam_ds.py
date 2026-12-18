import os, sys, io, time, zipfile, requests
from pathlib import Path
from sarvamai import SarvamAI
IMAGES_DIR, OUT_DIR = Path(sys.argv[1]), Path(sys.argv[2])
OUT_DIR.mkdir(parents=True, exist_ok=True); (OUT_DIR / "_raw").mkdir(exist_ok=True)
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
images = sorted(p for p in IMAGES_DIR.glob("*") if p.suffix.lower() in MIME)
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
TERMINAL = {"completed", "partially_completed", "failed", "rejected"}
done = skipped = failed = streak = 0
def run_one(p):
    with open(p, "rb") as f:
        job = client.doc_ai.digitise(file=[(p.name, f, MIME[p.suffix.lower()])], language="ta-IN", output_format="md")
    for _ in range(100):
        st = client.doc_ai.get_status(job_id=job.job_id)
        if st.status.lower() in TERMINAL: break
        time.sleep(3)
    if st.status.lower() not in ("completed", "partially_completed"):
        raise RuntimeError("status " + st.status)
    dl = client.doc_ai.get_download_url(job_id=job.job_id)
    data = requests.request(dl.method, dl.url, timeout=120).content
    (OUT_DIR / "_raw" / f"{p.stem}.bin").write_bytes(data)
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data)); names = [n for n in z.namelist() if n.lower().endswith(".md")]
        return z.read(names[0]).decode("utf-8") if names else ""
    return data.decode("utf-8", errors="replace")
for i, p in enumerate(images, 1):
    out = OUT_DIR / f"{p.stem}.txt"
    if out.exists(): skipped += 1; continue
    for attempt in (1, 2):
        try:
            out.write_text(run_one(p).strip(), encoding="utf-8"); done += 1; streak = 0
            print(f"OK {i}/{len(images)} {p.name[:30]}", flush=True); break
        except Exception as e:
            if attempt == 2:
                failed += 1; streak += 1; print(f"FAIL {i}/{len(images)} {p.name[:30]} {type(e).__name__}: {str(e)[:150]}", flush=True)
            else: time.sleep(10)
    if streak >= 5: print("5 failures in a row, stopping (credits? network?)"); break
print(f"done={done} skipped={skipped} failed={failed}")
