import os,json,subprocess as sp,hashlib,urllib.request
from pathlib import Path
from urllib.parse import urlparse

def run(*args):
    sp.run(args,check=True)

sources=json.loads(os.environ.pop('FLOW_CLIP_URLS'))
assert len(sources)==5 and len(set(sources))==5
root=Path('flow-result')
root.mkdir(exist_ok=True)
hashes=set()
for i,url in enumerate(sources):
    assert urlparse(url).scheme=='https' and urlparse(url).hostname=='flow-content.google'
    path=root/f'shot-{i+1}.mp4'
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
    run('ffmpeg','-nostdin','-v','error','-y','-ss','0.2','-i',str(path),'-an','-vf','scale=1280:720,setsar=1,fps=60','-frames:v','456','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',str(root/f'part-{i+1}.mp4'))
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
print('Verified 38 seconds, 2280 frames, five unique Veo clips and stereo effects')
