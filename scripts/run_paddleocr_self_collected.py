import subprocess, sys
from pathlib import Path

IMAGES_DIR = Path("data/raw/self_collected_handwritten/images")
OUTPUT_DIR = Path("data/raw/self_collected_handwritten/paddleocr_output_v2")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
WORKER = Path("scripts/_paddle_worker.py")

BATCH_SIZE = 1
GPU_TIMEOUT = 600
CPU_TIMEOUT = 1200

all_image_paths = sorted(
    p for p in IMAGES_DIR.glob("*")
    if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
)
todo = [p for p in all_image_paths if not (OUTPUT_DIR / f"{p.stem}.txt").exists()]
print(f"{len(todo)} to process")

def run_batch(paths, device, timeout):
    args = [sys.executable, str(WORKER), device, str(OUTPUT_DIR)] + [str(p) for p in paths]
    try:
        result = subprocess.run(args, timeout=timeout, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        if result.returncode != 0:
            print(f"  [batch exited {result.returncode} on {device}] stderr tail:")
            print(result.stderr[-1500:])
    except subprocess.TimeoutExpired:
        print(f"  [batch TIMED OUT after {timeout}s on {device}]")

i = 0
batch_num = 0
while i < len(todo):
    batch = todo[i:i+BATCH_SIZE]
    i += BATCH_SIZE
    batch_num += 1
    print(f"\n--- batch {batch_num} ({len(batch)} images) on GPU ---", flush=True)
    run_batch(batch, "gpu", GPU_TIMEOUT)

    remaining = [p for p in batch if not (OUTPUT_DIR / f"{p.stem}.txt").exists()]
    if remaining:
        print(f"  {len(remaining)} still missing after GPU attempt, retrying on CPU one at a time", flush=True)
        for p in remaining:
            run_batch([p], "cpu", CPU_TIMEOUT)

done_count = sum(1 for p in all_image_paths if (OUTPUT_DIR / f"{p.stem}.txt").exists())
print(f"\nDone. {done_count}/{len(all_image_paths)} total complete.")
