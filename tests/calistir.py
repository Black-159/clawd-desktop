"""Bütün testleri paralel çalıştırır: python tests/calistir.py"""
from concurrent.futures import ThreadPoolExecutor
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BODY = str(HERE.parent / "clawd" / "clawd_govde.py")
SPECIAL = {"test_total": [[p] for p in ("games", "save", "focus", "stage", "live")],
           "test_canli": [["davranis"], ["proje"]], "test_house": [[BODY]], "test_magic": [[BODY]]}
JOBS = [[sys.executable, str(f), *args] for f in sorted(HERE.glob("test_*.py")) for args in SPECIAL.get(f.stem, [[]])]
if shutil.which("node"):
    JOBS.append(["node", str(HERE / "test_ext.js")])


def run(job):
    try:
        p = subprocess.run(job, cwd=HERE, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, capture_output=True,
                           encoding="utf-8", errors="replace", timeout=280)
        code, out = p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        code, out = 1, "zaman aşımı"
    name = " ".join([Path(job[1]).name] + [a for a in job[2:] if a != BODY])
    print("OK  " if code == 0 else "HATA", name, "" if code == 0 else "\n" + out[-1500:], flush=True)
    return code != 0


sys.stdout.reconfigure(encoding="utf-8")
with ThreadPoolExecutor(8) as pool:
    failed = sum(pool.map(run, JOBS))
print(f"{len(JOBS) - failed}/{len(JOBS)} geçti")
sys.exit(bool(failed))
