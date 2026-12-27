"""Assemble a silent 38 second duel on the hosted runner."""
import os, json, subprocess as sp, sys, shutil, hashlib
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageChops, ImageStat

site = Path("site")
root = "https://majumdarcu.github.io/AnimeForge/"
shots = [
    "Hold a tense standoff. Wind whips the robe and red hair. The woman lowers her weight. The camera creeps forward.",
    "The woman drives a straight punch into his blue palm shield, kicking up rocks.",
    "The defender pushes forward with his palm and sends the attacker sliding backward through a cloud of dust.",
    "Low angle. She catches herself with one hand against the floor and springs forward. Follow her movement.",
    "She pivots and sweeps a powerful high roundhouse kick toward him. He ducks low and leans back.",
    "He counters with a spinning palm thrust. She crosses both forearms to absorb the strike. A shock ring rips across the arena.",
    "Both leap backwards, landing apart as broken tiles fall. Wide shot of the ruined stone arena.",
    "The woman clenches her fist. Flame curls tightly around her orange sleeve. He braces with both hands.",
    "She charges. He projects a circular cyan energy shield. The punch strikes the center, blasting rocks outward.",
    "The cyan rings pulse rapidly, then crack into shards. Her fist forces a glowing orange fissure through the barrier.",
    "A powerful burst of orange and cyan throws both fighters apart. The camera shakes as clouds of white dust roll outward.",
    "At ground level, wind clears the dust between them. Both land in a crouch. Bits of stone bounce to a stop.",
    "Close-up on the barrier expanding from the defender's palm."
]
identity = ("Dynamic hand-drawn anime, same two adult fighters at sunset in a ruined mountain arena. "
            "Short red hair and orange jacket on the left, long dark ponytail and teal robe on the right. "
            "Preserve faces, clothing and positions. One continuous shot. ")
def ff(*args):
    sp.run(["ffmpeg","-nostdin","-y","-loglevel","error",*map(str,args)],check=True,timeout=100)

def usable(p):
    if not p.exists(): return False
    try:
        info=json.loads(sp.check_output(["ffprobe","-v","error","-protocol_whitelist","file","-select_streams","v:0","-show_entries","stream=duration,width,height","-of","json",p],timeout=10))["streams"][0]
        return 2.9 <= float(info["duration"]) <= 3.2 and info["width"]==832 and info["height"]==480
    except (ValueError, KeyError, IndexError, sp.SubprocessError): return False

def restore(name,p):
    try:
        with requests.get(root+name,timeout=15,stream=True,allow_redirects=False) as r:
            if r.status_code!=200: return False
            with p.open("wb") as dest:
                for part in r.iter_content(65536):
                    dest.write(part)
                    if dest.tell()>16000000: return False
        return usable(p)
    except requests.RequestException: return False

def render(i, source, target, engine):
    print("Rendering", i+1, engine, source, flush=True)
    with open("shot.json","w") as f:
        json.dump({"prompt":identity+shots[i],"model":engine},f)
    output=Path(f"take-{i:02}")
    output.mkdir(exist_ok=True)
    clip=output/"model.mp4"
    clip.unlink(missing_ok=True)
    env=dict(os.environ,SHOT_IMAGE=str(source),SHOT_DIR=str(output),SHOT_CONFIG="shot.json")
    sp.run([sys.executable,"-u","cloud.py"],env=env,check=True,timeout=320)
    if usable(clip):
        shutil.copyfile(clip,target)
        return True
    reason=json.loads((output/"status.json").read_text())["status"]
    print("No usable shot:",reason,flush=True)
    if any(w in reason.lower() for w in ("quota","limit","429","authentication")):
        return None
    return False

def assemble(clips):
    # 12 x 72 frames + 48 frames, hard cuts aligned with the shared poses.
    reel=Path("reel")
    reel.mkdir(exist_ok=True)
    frames=912
    lengths=[48 if i==12 else 72 for i,p in clips] if len(clips)==13 else [frames//len(clips)+(i<frames%len(clips)) for i in range(len(clips))]
    sheet=Image.new("RGB",(4*208,((len(clips)+3)//4)*135),"#100e20")
    draw=ImageDraw.Draw(sheet)
    entries=[]
    timeline=[]
    for j,(i,p) in enumerate(clips):
        n=lengths[j]
        vf="fps=24,scale=832:480,setsar=1"
        if i==12:
            vf+=",trim=start_frame=20,setpts=PTS-STARTPTS,crop=496:286:228:64,scale=832:480"
        if i==7:
            vf+=",crop=544:314:0:36,scale=832:480"
        if i in (4,7,8,12,9):
            vf+=",fade=t=in:s=0:n=4:color=white"
        if i==11:
            vf+=f",fade=t=out:s={n-12}:n=11"
        if n>72:
            vf+=f",setpts={n/72:.8f}*PTS,fps=24"
        vf+=",tpad=stop_mode=clone:stop_duration=1,format=yuv420p"
        ff("-i",p,"-an","-vf",vf,"-frames:v",n,"-c:v","libx264","-crf",16,"-preset","fast",reel/f"{j}.mp4")
        entries.append(f"file '{j}.mp4'")
        timeline.append(dict(shot=j+1,source=p.name,start_frame=sum(lengths[:j]),frames=n,action=shots[i]))
        ff("-ss","1.45","-i",reel/f"{j}.mp4","-frames:v",1,"-vf","scale=208:120","thumb.png")
        x,y=j%4*208,j//4*135
        sheet.paste(Image.open("thumb.png"),(x,y))
        draw.text((x+4,y+120),f"{j+1:02}   {sum(lengths[:j])/24:.1f}s",fill="white")
    sheet.save(site/"storyboard.jpg",quality=91)
    review=Image.new("RGB",(624,len(clips)*120))
    for j,(_,p) in enumerate(clips):
        for col,sec in enumerate(("0.22","1.25",str((lengths[j]-5)/24))):
            ff("-ss",sec,"-i",reel/f"{j}.mp4","-frames:v",1,"-vf","scale=208:120","thumb.png")
            review.paste(Image.open("thumb.png"),(208*col,j*120))
    review.save(site/"cuts.jpg",quality=90)
    (reel/"list.txt").write_text("\n".join(entries))
    movie=site/"duel.mp4"
    ff("-f","concat","-safe",1,"-i",reel/"list.txt","-an","-vf","setpts=N/(24*TB)","-r",24,"-c:v","libx264","-crf",16,"-movflags","+faststart",movie)
    ff("-xerror","-i",movie,"-f","null","-")
    probe=json.loads(sp.check_output(["ffprobe","-v","error","-show_entries","stream=duration,nb_frames,width,height","-of","json",movie]))["streams"][0]
    assert int(probe["nb_frames"])==912 and abs(float(probe["duration"])-38)<.001,probe
    print("Verified movie", probe,flush=True)
    return timeline

folder=site/"duel-v1"
folder.mkdir(exist_ok=True)
clips=[]
blocked=False
digests=set()
for i,action in enumerate(shots):
    p=folder/f"{i:02}.mp4"
    print("Shot",i+1,action,flush=True)
    ready=restore("duel-v1/"+p.name,p)
    if ready: print("Restored",i+1,flush=True)
    if not ready and i in (1,8):
        example=site/("model.mp4" if i==1 else "causvid.mp4")
        if usable(example):
            shutil.copyfile(example,p)
            ready=True
    if not ready and i==12 and usable(Path("alternate/causvid.mp4")):
        shutil.copyfile("alternate/causvid.mp4",p)
        ready=True
        print("Using alternate CausVid performance from build 9")
    if not ready and not blocked:
        source=Path("opening.png")
        if clips and clips[-1][0]==i-1 and i not in (1,4,7,8,12):
            # Decode the actual final frame, not a guessed timestamp.
            ff("-i",clips[-1][1],"-vf","reverse","-frames:v",1,"end.png")
            if ImageStat.Stat(Image.open("end.png").convert("L")).stddev[0]>21:
                source=Path("end.png")
        engines=("causvid","wan") if i in (2,3,7,9,10) else ("wan","causvid")
        for engine in engines:
            try:
                ready=render(i,source,p,engine)
            except (sp.SubprocessError,OSError) as exc:
                print(type(exc).__name__)
                ready=False
            if ready or ready is None:
                break
        blocked=not ready
    if ready:
        digest=hashlib.sha256(p.read_bytes()).digest()
        if digest not in digests:
            digests.add(digest)
            clips.append((i,p))
            continue
    p.unlink(missing_ok=True)
clips.sort(key=lambda item:8.5 if item[0]==12 else item[0])
print("Unique shots:",len(clips),flush=True)
timeline=assemble(clips) if len(clips)>=6 else []
(site/"film.json").write_text(json.dumps(dict(count=len(clips),timeline=timeline),indent=2))
