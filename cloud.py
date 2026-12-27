"""Optional free-account comparison. No paid inference provider or fallback."""
import json, os, pathlib, subprocess
from urllib.parse import urlparse
import requests

site = pathlib.Path(os.getenv("SHOT_DIR","site"))

scene = json.load(open(os.getenv("SHOT_CONFIG","scene.json")))
model = os.getenv("TEST_MODEL") or scene["model"]
hosts = {"wan":"zerogpu-aoti-wan2-2-fp8da-aoti-faster", "causvid":"ysharma-wan2-1-fast"}
host = hosts[model]+".hf.space"
base = "https://"+host+"/gradio_api"
token=os.environ.pop("HF_TOKEN","")
def call(method,url,**kwargs):
    if token and url.startswith(base+"/"):
        kwargs["headers"]={"X-HF-Authorization":"Bearer "+token}
    res = requests.request(method,url,allow_redirects=False,timeout=(10,210),**kwargs)
    if res.status_code != 200:
        raise RuntimeError(f"HTTP {res.status_code} at {urlparse(url).path.split(chr(47))[2]}")
    return res

def compare():
    if token:
        profile=call("GET","https://huggingface.co/api/whoami-v2",headers={"Authorization":"Bearer "+token}).json()
        if profile.get("type")!="user" or profile.get("isPro") is not False or profile.get("canPay",False) is not False:
            return "Free quota eligibility unverified"
        print("Using verified free ZeroGPU account")
    api_name = "/generate-video" if model=="causvid" else "/generate_video"
    schema=call("GET",base+"/info").json()
    params=schema["named_endpoints"][api_name]["parameters"]
    with open(os.getenv("SHOT_IMAGE","opening.png"),"rb") as fp:
        path=call("POST",base+"/upload",files={"files":("opening.png",fp,"image/png")}).json()[0]
    data=dict(prompt=scene["prompt"],negative_prompt="blurry, static, extra limbs, captions, watermark, costume change, hair color change, clones, loop, camera cut",
              input_image={"path":path,"orig_name":"opening.png","meta":{"_type":"gradio.FileData"}},
              duration_seconds=3.0,guidance_scale=1,seed=scene.get('seed',42),randomize_seed='seed' not in scene)
    if model=="wan":
        data.update(steps=6,guidance_scale_2=1)
    else:
        data.update(steps=4,height=480,width=832,duration_seconds=3.1)
    body={"data":[data[p["parameter_name"]] for p in params]}
    endpoint=base+"/call"+api_name
    job=call("POST",endpoint,json=body).json()["event_id"]
    print("Job accepted by Space")
    with call("GET",endpoint+"/"+job,stream=True) as res:
        event=""
        for line in res.iter_lines(decode_unicode=True):
            if line.startswith("event:"):
                event=line[6:].strip()
            if not line.startswith("data:"):
                continue
            if event=="error":
                # Do not log raw provider errors, which can include secrets.
                failure=line.lower()
                if "authenticationerror" in failure:
                    return "Hosted app returned AuthenticationError after accepting the job"
                if "zerogpu" in failure and "quota" in failure:
                    return "ZeroGPU quota exhausted"
                for marker in ("quota", "runs limit", "authentication", "log in", "sign in", "invalid", "timeout"):
                    if marker in line.lower():
                        return "Space error: "+marker
                for marker in ("cuda","busy","queue","capacity","gpu","exception","expired","connection","null","runtime","rate limit","not enough","unavailable","aborted"):
                    if marker in failure:return "Space failure: "+marker
                return "Unclassified Space failure"
            if event!="complete":
                continue
            item=json.loads(line[5:])[0]
            url=item.get("video",item)["url"]
            if urlparse(url).scheme!="https" or urlparse(url).netloc!=host:
                raise ValueError("unexpected origin")
            with call("GET",url,stream=True) as video, open("candidate.mp4","wb") as fp:
                for chunk in video.iter_content(65536):
                    fp.write(chunk)
                    if fp.tell()>32000000:
                        raise ValueError("oversize output")
            return "candidate"
    return "No complete result"

try:
    status=compare()
except RuntimeError as exc:
    status=str(exc)
except Exception as exc:
    status="Cloud comparison skipped · "+type(exc).__name__
if status=="candidate":
    try:
        subprocess.run(["ffmpeg","-v","error","-protocol_whitelist","file","-i","candidate.mp4","-an","-t","3","-pix_fmt","yuv420p","-movflags","+faststart",str(site/"model.mp4")],check=True,timeout=45)
        status="ready"
    except Exception:
        (site/"model.mp4").unlink(missing_ok=True)
        status="Invalid model output"
print(status)
with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as summary:
    print("### AI comparison",model,status,file=summary)
(site/"status.json").write_text(json.dumps(dict(model=model,status=status,run=os.environ["GITHUB_RUN_NUMBER"])))
