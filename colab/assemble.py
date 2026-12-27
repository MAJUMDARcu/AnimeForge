import cv2 as cv
import numpy as np
import subprocess as sp
from pathlib import Path
import json
from foley import mix

cv.setNumThreads(2)
W,H=512,288
grid=np.stack(np.meshgrid(np.arange(W),np.arange(H)),axis=-1).astype("float32")
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
flow.setUseSpatialPropagation(True)
def remap(x,coords):
    return cv.remap(x,coords.astype(np.float32,copy=False),None,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)

class Tween:
    """Interpolate an adjacent pair only, preserving hard cuts and linework."""
    def __init__(self,a,b):
        self.a,self.b=a,b
        x,y=[cv.resize(cv.cvtColor(k,cv.COLOR_BGR2GRAY),(256,144),interpolation=cv.INTER_AREA) for k in (a,b)]
        self.static=cv.mean(cv.absdiff(x,y))[0]<.6
        if self.static:return
        f=flow.calc(x,y,None)
        g=flow.calc(y,x,None)
        self.f=cv.resize(f,(W,H))*2
        self.g=cv.resize(g,(W,H))*2
    def at(self,t):
        if self.static or t<.02:return self.a
        if t>.98:return self.b
        a=remap(self.a,grid+t*self.g)
        b=remap(self.b,grid+(1-t)*self.f)
        err=cv.cvtColor(cv.absdiff(a,b),cv.COLOR_BGR2GRAY)
        # Prefer one original contour where the two motion estimates disagree.
        blend=cv.addWeighted(a,1-t,b,t,0)
        cv.copyTo(a if t<.5 else b,cv.threshold(err,23,255,cv.THRESH_BINARY)[1],blend)
        return blend


import requests
# T4 shots use positive IDs, archive entries are "Axx". Each appears once.
def read(key):
    if isinstance(key,int):
        name=f'AnimeForge-{key}.mp4'
    else:
        name=f'{key}.mp4'
        if not Path(name).exists():
            r=requests.get(f'https://majumdarcu.github.io/AnimeForge/duel-v1/{key[1:]}.mp4',timeout=45)
            r.raise_for_status()
            Path(name).write_bytes(r.content)
    cap=cv.VideoCapture(name)
    frames=[]
    while True:
        ok,img=cap.read()
        if not ok:break
        frames.append(cv.resize(img,(W,H),interpolation=cv.INTER_AREA))
    cap.release()
    assert len(frames)>=45,key
    return frames

plan=json.loads(Path('edit.json').read_text())
lengths=[round(s[3]*60) for s in plan]
assert sum(lengths)==2280 and len(set(s[0] for s in plan))==len(plan)
hits=[]
start=0
for (key,a,b,d,contact,pan),n in zip(plan,lengths):
    if contact:
        hits.append((start/60+contact,.82 if d>1.5 else .62,pan))
    start+=n
mix(hits,[(t,.42,.68 if p>=0 else -.68,.18) for t,g,p in hits],[(23,4,.1),(27,6.5,.15)],[(t,.77) for t,g,p in hits if g>.7],33.6)
proc=sp.Popen(['ffmpeg','-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','512x288','-r','60','-i','-','-i','fx.wav','-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','AnimeForge38.mp4'],stdin=sp.PIPE)
gallery=[]
seen=[]
start=0
for (key,a,b,d,contact,pan),n in zip(plan,lengths):
    data=read(key)
    clip=data[round(a*len(data)):round(b*len(data))]
    assert len(clip)>5
    samples=np.float32([cv.resize(clip[j],(48,27)) for j in np.linspace(0,len(clip)-1,16).astype(int)])
    assert all(np.abs(samples-x).mean()>2 for x in seen),key
    seen.append(samples)
    pair=-1
    for j in range(n):
        u=j/(n-1)
        pos=u*(len(clip)-1)
        p=min(int(pos),len(clip)-2)
        if p!=pair:
            tween=Tween(clip[p],clip[p+1]);pair=p
        img=tween.at(pos-p)
        delta=j/60-contact
        recoil=np.exp(-15*delta) if contact and 0<=delta<.25 else 0
        z=1.015+.058*(u if len(seen)%2 else 1-u)+.065*recoil
        mat=cv.getRotationMatrix2D((256+80*pan,140),0,z)
        mat[0,2]+=recoil*5*np.sin(j*1.8)
        mat[1,2]+=recoil*3*np.cos(j*2.1)
        img=cv.warpAffine(img,mat,(W,H),borderMode=cv.BORDER_REFLECT_101)
        gain=min(1,(start+j)/9,(2279-start-j)/28)
        img=cv.convertScaleAbs(img,alpha=gain,beta=36*recoil)
        if j==n//2:gallery.append(cv.resize(img,(160,90)))
        proc.stdin.write(img.tobytes())
    start+=n
    print('Cut',key,start,flush=True)
proc.stdin.close()
assert proc.wait()==0
while len(gallery)%4:gallery.append(np.zeros_like(gallery[0]))
cv.imwrite('review.jpg',np.vstack([np.hstack(gallery[i:i+4]) for i in range(0,len(gallery),4)]))
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json','AnimeForge38.mp4']))['streams']
v,a=info
assert int(v['nb_frames'])==2280 and v['avg_frame_rate']=='60/1' and a['channels']==2
assert all(abs(float(s['duration'])-38)<.03 for s in info)
sp.run(['ffmpeg','-v','error','-xerror','-i','AnimeForge38.mp4','-map','0','-f','null','-'],check=True)
print('Verified 38 seconds, 2280 frames, stereo AAC,',len(seen),'distinct shots')
