"""Render extra fighting takes on the existing free account, once per take."""
import os, sys, subprocess as sp, json, shutil
from pathlib import Path
import requests
from PIL import Image
combos=[
  "The orange fighter explodes into a lightning quick left jab, right cross, then a sharp rising uppercut. The teal fighter parries with his forearms. Extremely rapid close contact, many strikes.",
  "The teal fighter snaps a high spinning side kick. The orange fighter ducks beneath his foot, then sweeps his supporting leg. Full body side view.",
  "The orange fighter launches a jumping knee, he blocks, they exchange kicks in midair above the arena. Rapid aerial martial arts, low tracking camera.",
  "He blasts a volley of bright blue energy projectiles from his palm. She zigzags between shots, streaking toward him with fiery fists."
]
sheet=Image.new('RGB',(960,4*110))
import cv2 as cv, numpy as np
signatures=[]
report=[]
disabled=set() if os.getenv("GITHUB_EVENT_NAME")!="push" or os.getenv("TRY_FRESH")=="1" else {"wan","causvid"}
def validate(file):
    cap=cv.VideoCapture(str(file))
    seq=[]
    while True:
        ok,img=cap.read()
        if not ok:break
        seq.append(cv.resize(img,(64,36),interpolation=cv.INTER_AREA))
    cap.release()
    if len(seq)<42:return False
    seq=np.float32(seq)[np.linspace(0,len(seq)-1,24).astype(int)]
    ref=cv.resize(cv.imread("opening.png"),(64,36),interpolation=cv.INTER_AREA)
    if np.abs(seq[0]-ref).mean()>26:return False
    if np.abs(np.diff(seq,axis=0)).mean()<1.2:return False
    if any(np.abs(seq-other).mean()<4 for other in signatures):return False
    signatures.append(seq)
    return True
for i,prompt in enumerate(combos):
    file=Path(f"site/stunt{i}.mp4")
    status="Awaiting free render"
    r=requests.get("https://majumdarcu.github.io/AnimeForge/"+file.name,timeout=18)
    if r.status_code==200 and r.content[4:8]==b'ftyp':
        file.write_bytes(r.content)
    else:
        folder=Path("extra"+str(i))
        folder.mkdir(exist_ok=True)
        for engine in ("wan","causvid"):
            if engine in disabled:continue
            print("Trying",engine,i,flush=True)
            cfg={"prompt":"Continuous hand-drawn anime fight at sunset in the ruined arena. Keep the same two adults, red hair orange jacket left and long black ponytail teal robe right. "+prompt+" Preserve their faces and outfits. One continuous shot.","model":engine,"seed":718+i}
            Path("extra.json").write_text(json.dumps(cfg))
            env=dict(os.environ,SHOT_CONFIG="extra.json",SHOT_DIR=str(folder))
            try:
                sp.run([sys.executable,"-u","cloud.py"],env=env,timeout=300,check=True)
                status=json.loads((folder/"status.json").read_text())["status"]
            except sp.SubprocessError:status="timeout"
            if status=="ready":
                shutil.copyfile(folder/"model.mp4",file)
                break
            disabled.add(engine)
            if any(x in status.lower() for x in ("quota","limit","eligibility","401","429")):
                disabled.update(("wan","causvid"))
    if file.exists() and not validate(file):
        file.unlink()
        status="Rejected by motion or reference check"
    report.append(dict(id=i,ready=file.exists(),status="ready" if file.exists() else status))
    if file.exists():
        sp.run(["ffmpeg","-loglevel","error","-y","-i",str(file),"-vf","fps=2,scale=160:100,tile=6x1","-frames:v","1","test.jpg"],check=True)
        sheet.paste(Image.open("test.jpg"),(0,i*110))
        print("Stunt ready",i)
sheet.save("site/stunts.jpg",quality=92)

Path("site/variations.json").write_text(json.dumps(report))
