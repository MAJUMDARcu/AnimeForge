"""Build both clips independently and keep the last verified version on outages."""
import json
import os
from pathlib import Path
import subprocess
import sys
import requests

site = Path("site")
origin = "https://majumdarcu.github.io/AnimeForge/"

results = {}

def valid(path):
    if not path.is_file():
        return False
    try:
        duration = subprocess.check_output([
            "ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-select_streams", "v:0", "-show_entries", "stream=duration",
            "-of", "csv=p=0", str(path)], timeout=12)
        return 2.9 <= float(duration) <= 3.2
    except (ValueError, subprocess.SubprocessError):
        return False

def restore(path):
    with requests.get(origin+path.name, timeout=20, stream=True, allow_redirects=False) as r:
        if r.status_code != 200:
            return False
        with path.open("wb") as fp:
            for chunk in r.iter_content(65536):
                fp.write(chunk)
                if fp.tell()>32000000:
                    return False
    return valid(path)

status = site / "status.json"
temp = site / "model.mp4"
for key, filename in [("causvid","causvid.mp4"),("wan","model.mp4")]:
    env = dict(os.environ, TEST_MODEL=key)
    path = site / filename
    status.unlink(missing_ok=True)
    temp.unlink(missing_ok=True)
    if os.getenv("GITHUB_EVENT_NAME")=="push":
        try:
            if restore(path):
                results[key]="previous"
                continue
        except (requests.RequestException,OSError):
            pass
        path.unlink(missing_ok=True)
    reason = "Render unavailable"
    try:
        subprocess.run([sys.executable,"cloud.py"],env=env,timeout=360,check=True)
        reason = json.loads(status.read_text())["status"]
        if reason == "ready" and valid(temp):
            temp.replace(path)
            results[key] = "ready"
            continue
        if reason == "ready":
            reason = "Invalid clip duration"
    except (subprocess.SubprocessError, OSError, ValueError):
        pass
    temp.unlink(missing_ok=True)
    try:
        if restore(path):
            results[key] = "previous"
            continue
    except (requests.RequestException, OSError):
        pass
    path.unlink(missing_ok=True)
    results[key] = reason

print(results)
status.write_text(json.dumps(dict(model="wan",status=results["wan"],clips=results,run=os.environ["GITHUB_RUN_NUMBER"])))
