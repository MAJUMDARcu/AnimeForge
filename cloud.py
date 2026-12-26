"""Optional free-account comparison. No paid inference provider or fallback."""
import json, os, pathlib, subprocess
from urllib.parse import urlparse
import requests

site = pathlib.Path("site")
token = os.getenv("HF_TOKEN")
scene = json.load(open("scene.json"))
model = os.getenv("TEST_MODEL") or scene["model"]
hosts = {"wan":"zerogpu-aoti-wan2-2-fp8da-aoti-faster", "animegen":"aidealab-animegen-i2v"}
host = hosts[model]+".hf.space"
base = "https://"+host+"/gradio_api"
def call(method,url,**kwargs):
    res = requests.request(method,url,allow_redirects=False,timeout=(10,210),**kwargs)
    if res.status_code != 200:
        raise RuntimeError(f"HTTP {res.status_code} at {urlparse(url).path.split(chr(47))[2]}")
    return res

def compare():
    headers={}
    # Free personal profiles may omit canPay. Require explicit non-Pro status.
    if token and model=="animegen":
        profile = call("GET","https://huggingface.co/api/whoami-v2",headers={"Authorization":"Bearer "+token}).json()
        if profile.get("isPro") is not False or profile.get("type")!="user" or profile.get("canPay", False) is not False:
            return "Skipped · could not confirm a free account without billing"
        print("Hugging Face verified a free personal token")
        headers={"X-HF-Authorization":"Bearer "+token}
    elif model!="wan":
        return "AI comparison unavailable · no HF_TOKEN configured"
    else:
        print("Testing public Space without account credentials")
    schema=call("GET",base+"/info",headers=headers).json()
    assert "/generate_video" in schema["named_endpoints"]
    print("Generation endpoint available")
    with open("opening.png","rb") as fp:
        path=call("POST",base+"/upload",headers=headers,files={"files":("opening.png",fp,"image/png")}).json()[0]
    data={"prompt":scene["prompt"],"negative_prompt":"blurry, static, extra limbs, captions, watermark"}
    data["image" if model=="animegen" else "input_image"]={"path":path,"orig_name":"opening.png","meta":{"_type":"gradio.FileData"}}
    if model=="wan":
        data.update(steps=6,duration_seconds=3.0,guidance_scale=1,guidance_scale_2=1,seed=42,randomize_seed=True)
    # Wan runs Gradio 6.1, which takes ordered parameters at the v1 endpoint.
    if model=="wan":
        params=schema["named_endpoints"]["/generate_video"]["parameters"]
        body={"data":[data[p["parameter_name"]] for p in params]}
        endpoint="/call/generate_video"
    else:
        # Use the same ordered Gradio transport as the working Wan integration.
        params=schema["named_endpoints"]["/generate_video"]["parameters"]
        body={"data":[data[p["parameter_name"]] for p in params]}
        endpoint="/call/generate_video"
    job=call("POST",base+endpoint,headers=headers,json=body).json()["event_id"]
    print("Job accepted by Space")
    with call("GET",base+"/call/generate_video/"+job,headers=headers,stream=True) as res:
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
                return "Space returned an error without a recognized reason"
            if event!="complete":
                continue
            item=json.loads(line[5:])[0]
            url=item.get("video",item)["url"]
            if urlparse(url).scheme!="https" or urlparse(url).netloc!=host:
                raise ValueError("unexpected origin")
            with call("GET",url,headers=headers,stream=True) as video, open("candidate.mp4","wb") as fp:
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
        subprocess.run(["ffmpeg","-v","error","-protocol_whitelist","file","-i","candidate.mp4","-an","-t","3","-pix_fmt","yuv420p","-movflags","+faststart","site/model.mp4"],check=True,timeout=45)
        status="ready"
    except Exception:
        (site/"model.mp4").unlink(missing_ok=True)
        status="Invalid model output"
print(status)
with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as summary:
    print("### AI comparison",model,status,file=summary)
(site/"status.json").write_text(json.dumps(dict(model=model,status=status,run=os.environ["GITHUB_RUN_NUMBER"])))
