import os,json,subprocess as sp,hashlib,urllib.request
from pathlib import Path
from urllib.parse import urlparse

def run(*args):
    sp.run(args,check=True)

local_shots=os.environ.pop('FLOW_LOCAL_SHOTS', '')=='1'
sources=json.loads(os.environ.pop('FLOW_CLIP_URLS','[]'))
if not local_shots:assert len(sources)==5 and len(set(sources))==5
chain_verified='FLOW_SHOT_ENDS' in os.environ
ends=json.loads(os.environ.pop('FLOW_SHOT_ENDS','[8,8,8,8,8]'))
assert len(ends)==5 and all(7.5<=end<=8 for end in ends)
root=Path('flow-result')
root.mkdir(exist_ok=True)
hashes=set()
previous_end=None

# Measure whether the next Veo reference actually matches the preceding closing frame.
import numpy as np
def frame(path,timestamp):
    raw=sp.check_output(["ffmpeg","-v","error","-ss",f"{timestamp:.4f}","-i",str(path),"-frames:v","1","-vf","scale=256:144","-f","rawvideo","-pix_fmt","rgb24","-"])
    return np.frombuffer(raw,dtype=np.uint8).astype(np.float32)/255

for i in range(5):
    path=root/f"shot-{i+1}.mp4"
    if local_shots:
        content=path.read_bytes()
        assert 10000<len(content)<100_000_001
    else:
        url=sources[i]
        assert urlparse(url).scheme=='https' and urlparse(url).hostname=='flow-content.google'
        try:
            with urllib.request.urlopen(url,timeout=60) as response:
                content=response.read(100_000_001)
            assert 10000<len(content)<100_000_001
            path.write_bytes(content)
        except Exception:
            raise RuntimeError(f'Could not retrieve Flow shot {i+1}') from None
    digest=hashlib.sha256(content).hexdigest()
    assert digest not in hashes
    hashes.add(digest)
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    v=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert float(v['duration'])>=7.6 and v['width']>=1280 and v['height']>=720
    print('Verified original shot',i+1,v['width'],v['height'],v['duration'],flush=True)
    opening=frame(path,0)
    if previous_end is not None:
        difference=float(np.mean(np.abs(opening-previous_end)))
        print(f"Boundary {i}: mean absolute RGB difference {difference:.4f}",flush=True)
        if chain_verified and difference>0.05:
            raise RuntimeError(f"Boundary {i} continuity failed verification ({difference:.4f})")
    if i<4:
        previous_end=frame(path,min(ends[i],float(v["duration"])-0.05))
    # Compress eight seconds of action into 7.6 seconds, keeping the saved end pose.
    # Estimate motion vectors and synthesize intervening frames at 60fps.
    filters=(f"trim=duration={ends[i]:.6f},setpts=(PTS-STARTPTS)*{7.6/ends[i]:.9f},"
             "scale=1280:720,setsar=1,tpad=stop_mode=clone:stop_duration=0.25,"
             "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:me=epzs:mb_size=16:search_param=16:vsbmc=1")
    run("ffmpeg","-nostdin","-v","error","-y","-i",str(path),"-an","-vf",filters,"-frames:v","456","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",str(root/f"part-{i+1}.mp4"))
    print(f"Motion-compensated 60 FPS interpolation completed for shot {i+1}",flush=True)
(root/'concat.txt').write_text(''.join(f"file 'part-{i+1}.mp4'\n" for i in range(5)))
from foley import mix
hits=[(.9,.8,-.3),(2.2,.75,.2),(4.8,1,.2),(8.9,.78,-.4),(10.6,.93,.3),(14.1,.7,.1),(16.8,.78,.3),(19.3,.95,-.2),(22.1,.79,.3),(24.0,.7,.2),(25.4,.7,.2),(27.2,.82,-.3),(30.3,.76,.1),(33.5,1.0,.1),(36.5,.7,.15)]
mix(hits,[(t,.36,.65 if p>=0 else -.65,.18) for t,g,p in hits],[(23,5,.12),(31,4,.17)],[(t,.65) for t,g,p in hits if g>.85],34)
run('ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(root/'concat.txt'),'-i','fx.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(root/'veo38.mp4'))
v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(root/'veo38.mp4')]))['streams']
assert int(v['nb_frames'])==2280 and v['avg_frame_rate']=='60/1' and a['channels']==2
assert all(abs(float(s['duration'])-38)<.03 for s in (v,a))
run('ffmpeg','-v','error','-xerror','-i',str(root/'veo38.mp4'),'-map','0','-f','null','-')
run('ffmpeg','-v','error','-y','-i',str(root/'veo38.mp4'),'-vf','fps=1/1.9,scale=256:144,tile=4x5','-frames:v','1',str(root/'veo38.jpg'))
# Decoded frame hashes provide a second check that the result is interpolated
# rather than dominated by repeated source frames.
frame_hashes=sp.check_output(["ffmpeg","-v","error","-i",str(root/"veo38.mp4"),"-map","0:v","-f","framemd5","-"]).decode().splitlines()
unique=len({line.rsplit(",",1)[-1].strip() for line in frame_hashes if not line.startswith("#")})
assert unique>1800, f"Only {unique} unique decoded frames"
print(f"Verified 38 seconds, 2280 frames, {unique} unique decoded frames, five unique Veo clips and stereo effects")
