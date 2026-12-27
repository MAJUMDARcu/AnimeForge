"""Run Wan 2.2 once on the verified free tier. No billing calls."""
import os,time,requests,subprocess as sp,json,re
from pathlib import Path
from urllib.parse import urlparse
secret=os.environ.pop("MAGIC_HOUR_API_KEY")
def api(path,method="GET",**kw):
    r=requests.request(method,"https://api.magichour.ai/v1/"+path,headers={"Authorization":"Bearer "+secret},timeout=60,allow_redirects=False,**kw)
    if not r.ok:
        hints=[s for s in ('credits','model','duration','resolution','plan','payment','authentication','image_file_path','end_seconds','tier','verification','upgrade','unsupported') if s in r.text.lower()]
        raise RuntimeError((r.status_code,path.split('/')[0],hints))
    return r.json()
job=os.getenv("REUSE_MH_JOB")
if job:
    price=0
    cfg={"model":"wan-2.2"}
else:
    acc=api("account")
    if os.getenv("GITHUB_EVENT_NAME")=="schedule" and (acc.get("credits",0)<300 or acc.get("tier")!="free" or acc.get("subscription")):
        print("No new render: free balance below 300 or account no longer free")
        exit(0)
    print("Account",acc.get("tier"),acc.get("credits"),(acc.get("auto_reload") or {}).get("status"))
    assert acc["tier"]=="free" and not acc["subscription"] and (acc["auto_reload"] or {}).get("status","disabled") in ("disabled","inactive","off")
    cfg=dict(model="wan-2.2",resolution="480p",end_seconds=5)
    price=api("estimate/video",params=dict(tool="image-to-video",**cfg))["estimated_credits"]
    print("Estimate",price,flush=True)
    assert 0<price<=min(acc["credits"],150)
    cfg.update(name="AnimeForge counter "+os.environ["GITHUB_RUN_ID"],assets={"image_file_path":"https://majumdarcu.github.io/AnimeForge/opening.jpg"},style={"prompt":"Hand drawn Japanese anime martial arts, continuous wide shot. The adult red-haired fighter in orange springs forward into a flying knee. The adult dark-haired fighter in teal deflects her knee with both forearms and slides backwards through a shower of sparks. Keep their faces, outfits and ruined arena unchanged. Rapid sharp action."})
    job=api("image-to-video","POST",json=cfg)["id"]
assert re.fullmatch("[a-zA-Z0-9_-]+",job)
print("Wan 2.2 project",job,flush=True)
for _ in range(100):
    if _:time.sleep(10)
    res=api("video-projects/"+job)
    if res["status"]=="complete":break
    if res["status"] in ("error","failed","canceled"):raise RuntimeError(res["status"])
else:raise TimeoutError("No result")
url=res["downloads"][0]["url"]
assert urlparse(url).scheme=="https"
with requests.get(url,timeout=90,stream=True) as r,open('wan.mp4','wb') as stream:
    assert r.status_code==200
    for block in r.iter_content(65536):
        stream.write(block)
        assert stream.tell()<60000000
sp.run(['ffmpeg','-v','error','-i','wan.mp4','-t','3','-an','-vf','fps=24,scale=832:480','-pix_fmt','yuv420p','site/stunt0.mp4'],check=True)
Path('site/provider.json').write_text(json.dumps(dict(model=cfg['model'],provider='Magic Hour',credits=price,run=os.environ['GITHUB_RUN_ID'])))
if price:print("Remaining",api("account")["credits"])
with open(os.environ["GITHUB_OUTPUT"],"a") as out:print("ready=yes",file=out)
