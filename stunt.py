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
disabled=set()
for i,prompt in enumerate(combos):
    file=Path(f"site/stunt{i}.mp4")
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
    if file.exists():
        sp.run(["ffmpeg","-loglevel","error","-y","-i",str(file),"-vf","fps=2,scale=160:100,tile=6x1","-frames:v","1","test.jpg"],check=True)
        sheet.paste(Image.open("test.jpg"),(0,i*110))
        print("Stunt ready",i)
sheet.save("site/stunts.jpg",quality=92)
