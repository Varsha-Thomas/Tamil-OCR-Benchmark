"""Prompt / sampling sensitivity check for the two prompted engines (Gemini, Gemma).

Run from the project root (E:\\tamil-ocr-benchmark). Three steps:

  python scripts\\r_llm_sensitivity.py check              # no API calls: finds images, ground truth, primary outputs
  python scripts\\r_llm_sensitivity.py run --limit 3       # small test run (API calls)
  python scripts\\r_llm_sensitivity.py run                 # full run (resumable: just run it again if it stops)
  python scripts\\r_llm_sensitivity.py score               # no API calls: prints the comparison table

Conditions (all on the 4 census datasets, 364 images):
  rep1      same prompt, default sampling, a second independent run   -> run-to-run variation
  t0        same prompt, temperature = 0                              -> effect of sampling randomness
  altprompt a short neutral prompt, default sampling                  -> effect of the instruction
'primary' is the original run (the *_output_v2 folders), scored with the same scorer.
The API key is read from the environment exactly as in the original run scripts (genai.Client())."""
import os, sys, csv, time, random, argparse, unicodedata, collections
from pathlib import Path
import regex

PROMPT = ("Transcribe only the text exactly as it visually appears in this image, "
          "character by character. Do not translate, explain, describe, or add any "
          "commentary. Do not complete partial words or extend the text beyond what "
          "is visible, even if it looks like a fragment of a longer phrase or slogan "
          "- transcribe only the exact visible characters. If no readable text is "
          "visible anywhere in the image, output nothing at all: an empty response, "
          "not a description of the image or an explanation of why there is no text.")
ALT_PROMPT = "Extract the Tamil text from this image."
MODELS = {"gemini": "gemini-3.5-flash-lite", "gemma": "gemma-4-26b-a4b-it"}
CONDS = {"rep1": (PROMPT, None), "t0": (PROMPT, 0.0), "altprompt": (ALT_PROMPT, None)}
OUTROOT = Path("sensitivity_outputs")
RAW = Path("data/raw")
IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp")
# name, ground-truth folder, gt-key function, primary-output folder, extra image roots
DATASETS = [
    ("HW-Pages",    RAW/"self_collected_handwritten", lambda s: Path(s).stem,                RAW/"self_collected_handwritten", [RAW/"self_collected_handwritten"/"images"]),
    ("Synth-Text",  RAW/"synthetic_r_tamil_sample",   lambda s: Path(s).stem,                RAW/"synthetic_r_tamil_sample",   [RAW/"indicstr12_sample"/"images", Path("downloads")/"synthetic_r_tamil"]),
    ("HW-Words",    RAW/"hw_words_tamil_sample",      lambda s: Path(s).stem,                RAW/"hw_words_tamil_sample",      [Path("downloads")/"hw_words_tamil", RAW/"indicstr12_sample"/"images"]),
    ("Synth-Words", RAW/"synthetic_indicstr_tamil_sample", lambda s: "sit_"+s.strip(),       RAW/"indicstr12_sample",          [RAW/"indicstr12_sample"/"images", Path("downloads")/"synthetic_indicstr_tamil"]),
]

def strip_ext(name):
    return name[:-len(Path(name).suffix)] if name.lower().endswith(IMG_EXT) else name

_index_cache = {}
def image_index(roots):
    key = tuple(map(str, roots))
    if key in _index_cache: return _index_cache[key]
    idx = {}
    for r in roots:
        if not r.exists(): continue
        for dp, _, fs in os.walk(r):
            for f in fs:
                if f.lower().endswith(IMG_EXT):
                    idx.setdefault(strip_ext(f), Path(dp)/f)
    _index_cache[key] = idx
    return idx

def load_gt(folder, keyfn):
    gt = {}
    p = folder/"ground_truth.tsv"
    for row in csv.reader(open(p, encoding="utf-8-sig"), delimiter="\t"):
        if len(row) >= 2: gt[keyfn(row[0])] = row[1].strip()
    return gt

def items(ds):
    name, gtdir, keyfn, outdir, imgroots = ds
    gt = load_gt(gtdir, keyfn)
    idx = image_index(imgroots)
    out = []
    for k, ref in gt.items():
        img = idx.get(k) or idx.get(k[4:] if k.startswith("sit_") else "sit_"+k)
        out.append((k, ref, img))
    return out

def read_txt(p):
    try: return p.read_text(encoding="utf-8-sig")
    except FileNotFoundError: return None

def cmd_check(a):
    for ds in DATASETS:
        it = items(ds); name, _, _, outdir, _ = ds
        miss_img = [k for k, _, i in it if i is None]
        for eng in MODELS:
            have = sum(1 for k, _, _ in it if (outdir/f"{eng}_output_v2"/f"{k}.txt").exists())
            print(f"{name:12s} {eng:7s} gt={len(it):3d} images_found={len(it)-len(miss_img):3d} primary_outputs_found={have:3d}")
        if miss_img: print("   missing images e.g.:", miss_img[:4])

def make_client():
    from google import genai
    from google.genai import types
    return genai.Client(http_options=types.HttpOptions(timeout=120000))  # 120 s per call, so nothing hangs

def call(client, model, uploaded, prompt, temp, tries=3):
    from google.genai import types
    cfg = types.GenerateContentConfig(temperature=temp) if temp is not None else None
    last = None
    for a in range(tries+1):
        try:
            r = client.models.generate_content(model=model, contents=[uploaded, prompt], config=cfg)
            return (r.text or "").strip()
        except Exception as e:
            last = e
            if a == tries: break
            d = min(10*(2**a), 60); print(f'    retry {a+1}/{tries} after error: {str(e)[:150]}', flush=True); time.sleep(d + random.uniform(0, d*0.1))
    raise last

def cmd_run(a):
    client = make_client(); fails = []; streak = collections.defaultdict(int); pauses = collections.defaultdict(int)
    jobs = []
    for ds in DATASETS:
        for k, ref, img in items(ds):
            if img is not None: jobs.append((ds[0], k, img))
    if a.limit:
        cnt = collections.Counter(); keep = []
        for j in jobs:
            cnt[j[0]] += 1
            if cnt[j[0]] <= a.limit: keep.append(j)
        jobs = keep
    engines = a.engines.split(","); conds = a.conds.split(",")
    todo = {(d, k, e, c): OUTROOT/d/f"{e}_{c}"/f"{k}.txt" for d, k, _ in jobs for e in engines for c in conds}
    print(f"{len(jobs)} images, {len(todo)} calls, {sum(p.exists() for p in todo.values())} already done", flush=True)
    for n, (d, k, img) in enumerate(jobs, 1):
        need = [(e, c) for e in engines for c in conds if not todo[(d, k, e, c)].exists()]
        if not need: continue
        try:
            up = client.files.upload(file=str(img))
        except Exception as e:
            fails.append((d, k, "upload", str(e)[:200])); print("upload failed", k, flush=True); continue
        for e, c in need:
            if pauses[e] > 6: continue
            prompt, temp = CONDS[c]; p = todo[(d, k, e, c)]; p.parent.mkdir(parents=True, exist_ok=True)
            try:
                p.write_text(call(client, MODELS[e], up, prompt, temp), encoding="utf-8"); streak[e] = 0
                print(f"  ok {d} {k} {e} {c}", flush=True)
            except Exception as ex:
                streak[e] += 1; fails.append((d, k, f"{e}_{c}", str(ex)[:300]))
                print(f"  FAILED {d} {k} {e} {c}: {str(ex)[:250]}", flush=True)
                if streak[e] >= 5:
                    pauses[e] += 1
                    if pauses[e] > 6:
                        print(f"  *** {e}: still failing after 6 pauses, skipping {e} for the rest of this run ***", flush=True)
                    else:
                        print(f"  *** {e}: 5 failures in a row; pausing 5 minutes (pause {pauses[e]}/6), then continuing ***", flush=True)
                        time.sleep(300); streak[e] = 0 if pauses[e] <= 6 else streak[e]
            time.sleep(1)
        print(f"  --- {n}/{len(jobs)} images done ---", flush=True)
    if fails:
        with open("sensitivity_failures.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["dataset", "image", "what", "error"]); w.writerows(fails)
        print(len(fails), "failures logged to sensitivity_failures.csv; run again to retry them")
    print("done")

# ---------------- scoring ----------------
def norm(t):
    t = unicodedata.normalize("NFC", t).replace("\u200d", "").replace("\u200c", "")
    return " ".join(t.split())
def clusters(t): return regex.findall(r"\X", norm(t))
def ops(ref, hyp):
    n, m = len(ref), len(hyp)
    dp = [[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1): dp[i][0] = i
    for j in range(m+1): dp[0][j] = j
    for i in range(1, n+1):
        for j in range(1, m+1):
            dp[i][j] = dp[i-1][j-1] if ref[i-1] == hyp[j-1] else 1+min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
    res = []; i, j = n, m
    while i > 0 or j > 0:
        if i and j and ref[i-1] == hyp[j-1] and dp[i][j] == dp[i-1][j-1]: i -= 1; j -= 1
        elif i and j and dp[i][j] == dp[i-1][j-1]+1: res.append(("sub", ref[i-1], hyp[j-1])); i -= 1; j -= 1
        elif i and dp[i][j] == dp[i-1][j]+1: res.append(("del", ref[i-1], None)); i -= 1
        else: res.append(("ins", None, hyp[j-1])); j -= 1
    return res

LATIN = regex.compile(r"[A-Za-z]")
def cmd_score(a):
    conds = ["primary"] + list(CONDS)
    stats = collections.defaultdict(lambda: collections.defaultdict(lambda: dict(N=0, S=0, D=0, I=0, cat=0, n=0, empty=0, lat=0, subs=0, same=0, cmp=0, cer=[])))
    for ds in DATASETS:
        name, _, _, outdir, _ = ds
        for k, ref, img in items(ds):
            R = clusters(ref)
            for e in MODELS:
                base = read_txt(outdir/f"{e}_output_v2"/f"{k}.txt")
                # compare like with like: only images for which the primary run and every variant exist
                if base is None or any(read_txt(OUTROOT/name/f"{e}_{c}"/f"{k}.txt") is None for c in CONDS): continue
                for c in conds:
                    txt = base if c == "primary" else read_txt(OUTROOT/name/f"{e}_{c}"/f"{k}.txt")
                    if txt is None: continue
                    st = stats[(e, c)][name]; H = clusters(txt); st["n"] += 1
                    if base is not None and c != "primary":
                        st["cmp"] += 1; st["same"] += int(norm(txt) == norm(base))
                    if not H: st["empty"] += 1
                    o = ops(R, H); S = sum(x[0]=="sub" for x in o); D = sum(x[0]=="del" for x in o); I = sum(x[0]=="ins" for x in o)
                    cer = (S+D+I)/len(R) if R else 0
                    if cer >= 5: st["cat"] += 1; continue
                    st["cer"].append(cer); st["N"] += len(R); st["S"] += S; st["D"] += D; st["I"] += I
                    for x in o:
                        if x[0] == "sub":
                            st["subs"] += 1; st["lat"] += int(bool(LATIN.search(x[2])))
    hdr = f"{'engine':7s} {'condition':10s} {'n':>4s} {'CER':>6s} {'r_sub':>6s} {'r_del':>6s} {'r_ins':>6s} {'empty%':>6s} {'Latin%':>6s} {'cat':>4s} {'same%':>6s}"
    print(hdr); rows = []
    for e in MODELS:
        for c in conds:
            D_ = stats[(e, c)]
            if not D_: continue
            def macro(f): 
                v = [f(s) for s in D_.values() if s["N"]]; return sum(v)/len(v) if v else float("nan")
            n = sum(s["n"] for s in D_.values()); cat = sum(s["cat"] for s in D_.values())
            cer = macro(lambda s: sum(s["cer"])/len(s["cer"]) if s["cer"] else 0)
            rs = macro(lambda s: 100*s["S"]/s["N"]); rd = macro(lambda s: 100*s["D"]/s["N"]); ri = macro(lambda s: 100*s["I"]/s["N"])
            em = 100*sum(s["empty"] for s in D_.values())/n
            lat = macro(lambda s: 100*s["lat"]/s["subs"] if s["subs"] else 0)
            cmp_ = sum(s["cmp"] for s in D_.values()); same = 100*sum(s["same"] for s in D_.values())/cmp_ if cmp_ else float("nan")
            print(f"{e:7s} {c:10s} {n:4d} {cer:6.3f} {rs:6.1f} {rd:6.1f} {ri:6.1f} {em:6.1f} {lat:6.1f} {cat:4d} {same:6.1f}")
            rows.append([e, c, n, round(cer,4), round(rs,2), round(rd,2), round(ri,2), round(em,2), round(lat,2), cat, round(same,2)])
    with open("sensitivity_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["engine","condition","n","cer","r_sub","r_del","r_ins","empty_pct","latin_pct_of_subs","catastrophic","identical_to_primary_pct"]); w.writerows(rows)
    print("\n(macro mean over the datasets; catastrophic outputs, CER >= 5, are excluded from rates and counted in 'cat'; 'same%' = share of images whose output is identical to the primary run)")
    print("saved sensitivity_summary.csv")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["check", "run", "score"])
    ap.add_argument("--limit", type=int, default=0, help="run only the first N images of each dataset (test)")
    ap.add_argument("--engines", default="gemini,gemma"); ap.add_argument("--conds", default="rep1,t0,altprompt")
    a = ap.parse_args(); {"check": cmd_check, "run": cmd_run, "score": cmd_score}[a.cmd](a)
