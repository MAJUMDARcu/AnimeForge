"""A public, free AI Horde request. No credentials or user files are sent."""
import requests,time,os,json,base64,io,hashlib
from PIL import Image
from pathlib import Path
from urllib.parse import urlparse
api="https://aihorde.net/api/v2/generate/"
headers={"apikey":"0000000000","Client-Agent":"AnimeForge:1.0:github.com/MAJUMDARcu/AnimeForge"}
body={"prompt":"dynamic anime energy explosion texture, white hot starburst of electricity in the center, blue and orange branching lightning tendrils radiating outward, pure black background, dramatic ink brush strokes, high contrast, abstract VFX sprite ### letters, text, watermark, characters, people",
      "params":{"width":512,"height":512,"steps":22,"n":1,"cfg_scale":7,"sampler_name":"k_euler_a"},
      "nsfw":False,"censor_nsfw":True,"r2":False,"shared":False}
r=requests.post(api+"async",json=body,headers=headers,timeout=30)
if not r.ok:raise RuntimeError((r.status_code,r.text[:200]))
job=r.json()["id"]
print("Accepted by AI Horde",flush=True)
for i in range(60):
    time.sleep(8)
    r=requests.get(api+"check/"+job,headers=headers,timeout=25)
    if not r.ok:continue
    state=r.json()
    if state.get("faulted"):raise RuntimeError("Horde job faulted")
    if state["done"]:break
else:
    requests.delete(api+"status/"+job,headers=headers,timeout=15)
    raise TimeoutError("No available free image worker")
g=requests.get(api+"status/"+job,headers=headers,timeout=30).json()["generations"][0]
assert not g.get("censored")
data=g["img"]
if data.startswith("https://"):
    assert urlparse(data).hostname.endswith((".r2.cloudflarestorage.com",".aihorde.net",".r2.dev"))
    response=requests.get(data,timeout=30,allow_redirects=False)
    response.raise_for_status()
    raw=response.content
else:raw=base64.b64decode(data)
im=Image.open(io.BytesIO(raw))
assert im.size==(512,512)
im.convert("L").save("burst.png")
info=dict(source="AI Horde",model=g.get("model"),worker_id=g.get("worker_id"),seed=g.get("seed"),sha256=hashlib.sha256(raw).hexdigest(),run=os.getenv("GITHUB_RUN_ID"))
print("Horde completed",info)
Path("site/horde.json").write_text(json.dumps(info))
