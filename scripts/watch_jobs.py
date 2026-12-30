"""Live view of the background jobs. Reads the logs only; stops nothing. Ctrl-C to close."""
import os
import re
import subprocess
import time
from pathlib import Path

LOGS = Path(os.environ.get("EARTHMINE_DATA_DIR", "D:/earthmine_data")) / "logs"
IMAGE_STAGES = ["image", "report", "wide_only", "scrambled", "report"]
CPU_JOBS = ["app_tables", "robust", "cellsize", "repro_original", "repro_wide", "copy_drilled",
            "copy_replay", "copy_sensore", "copy_report"]
GPU_JOBS = ["copy_pretrain", "copy_yilgarn"]


def lines(name: str) -> list[str]:
    try:
        return (LOGS / name).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def last(name: str) -> str:
    keep = [x for x in lines(name) if x.strip() and "mlflow" not in x.lower()]
    return keep[-1][:150] if keep else "(no output yet)"


def image_chain() -> None:
    log = lines("image_model.log")
    done = [x for x in log if re.fullmatch(r"\w+ exit -?\d+", x.strip())]
    print(f"IMAGE MODEL CHAIN (graphics card): {len(done)} of {len(IMAGE_STAGES)} stages finished")
    for i, stage in enumerate(IMAGE_STAGES):
        if i < len(done):
            state = "finished" if done[i].strip().endswith("exit 0") else "FAILED: " + done[i].strip()
        elif i == len(done):
            state = "RUNNING NOW"
        else:
            state = "waiting"
        print(f"  {i + 1}. {stage:<10} {state}")
    if len(done) < len(IMAGE_STAGES):
        folds = [x for x in log if "done:" in x]
        current = IMAGE_STAGES[len(done)]
        n = sum(f" {current} done" in x for x in folds[-5:]) if current != "report" else 0
        if current != "report":
            print(f"  parts of '{current}' finished: {n} of 5")
        for x in folds[-3:]:
            print("    " + x[:110])
        print("  latest line: " + last("image_model.log"))


def queue(title: str, jobs: list[str]) -> None:
    q = lines("queue.log")
    print(title)
    for j in jobs:
        start = next((x for x in q if x.endswith(f"START {j}")), None)
        end = next((x for x in q if f"END {j} exit" in x), None)
        if end:
            ok = end.endswith("exit 0")
            print(f"  {j:<15} {'finished' if ok else 'FAILED'}  ({start.split()[0]} to {end.split()[0]})")
        elif start:
            print(f"  {j:<15} RUNNING NOW since {start.split()[0]}")
            print("      " + last(f"q_{j}.log"))
        else:
            print(f"  {j:<15} waiting")


def gpu() -> str:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
                              "--format=csv,noheader"], capture_output=True, text=True, timeout=10)
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "not available"


while True:
    os.system("cls" if os.name == "nt" else "clear")
    print(time.strftime("%H:%M:%S") + "   background jobs (refreshes every 5 s, Ctrl-C to close)\n")
    image_chain()
    print()
    queue("PROCESSOR QUEUE (one job at a time)", CPU_JOBS)
    print()
    queue("GRAPHICS-CARD QUEUE (starts when the image chain ends)", GPU_JOBS)
    print("\nGraphics card in use (load, memory): " + gpu())
    time.sleep(5)
