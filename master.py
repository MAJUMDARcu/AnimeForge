import cv2 as cv
import numpy as np
import subprocess as sp
from pathlib import Path
import json
from foley import mix

cv.setNumThreads(2)
W,H=832,480
grid=np.stack(np.meshgrid(np.arange(W),np.arange(H)),axis=-1).astype("float32")
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
flow.setUseSpatialPropagation(True)
def remap(x,coords):
    return cv.remap(x,coords,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)

class Tween:
    """Interpolate an adjacent pair only, preserving hard cuts and linework."""
    def __init__(self,a,b):
        self.a,self.b=a,b
        x,y=[cv.resize(cv.cvtColor(k,cv.COLOR_BGR2GRAY),(416,240),interpolation=cv.INTER_AREA) for k in (a,b)]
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

def frames(i):
    cap=cv.VideoCapture(f"site/duel-v1/{i:02}.mp4")
    data=[]
    while True:
        ok,frame=cap.read()
        if not ok:break
        data.append(frame)
    cap.release()
    assert len(data)>40
    return data

# Source take, in/out seconds, end time on master, two framing keys (zoom, x, y).
wide=(1.03,.50,.50)
shots=[
 (0,.03,2.29,2.60,wide,(1.46,.35,.37)),
 (1,.07,.87,4.00,(1.88,.70,.32),(1.64,.66,.37)),
 (1,.87,2.97,6.00,(1.20,.52,.46),wide),
 (2,.06,2.96,8.80,wide,(1.14,.5,.45)),
 (3,.04,2.38,11.50,(1.14,.50,.45),(1.36,.43,.54)),
 (4,.62,2.97,14.50,(1.54,.34,.39),(1.08,.5,.50)),
 (5,.04,.71,15.25,(1.12,.5,.50),(1.35,.46,.58)),
 (5,.71,1.43,16.20,(1.80,.49,.72),(1.72,.47,.70)),
 (6,1.46,2.96,17.80,(1.38,.50,.56),wide),
 (7,.05,2.55,19.40,(1.87,.28,.34),(1.75,.29,.42)),
 (8,.08,1.72,21.50,(1.93,.72,.31),(1.53,.65,.43)),
 (8,1.72,2.96,23.30,(1.20,.53,.47),wide),
 (12,1.51,2.96,25.20,(1.71,.60,.40),(1.95,.58,.41)),
 (9,.05,2.95,28.70,(1.37,.55,.42),(1.07,.50,.48)),
 (10,.05,1.92,31.40,(1.08,.50,.48),(1.57,.55,.41)),
 (10,1.92,2.98,32.60,(1.11,.5,.45),wide),
 (11,.03,1.47,34.40,wide,(1.03,.5,.50)),
 (11,1.47,2.94,38.00,(1.03,.5,.50),(1.34,.52,.59))
]
# Shared cues drive both the camera and the soundtrack.
hits=[(2.44,.30,-.5),(4.30,1,.1),(5.43,.46,.2),(6.25,.38,-.5),
      (8.68,.73,.04),(9.51,.42,-.37),(11.47,.44,-.18),(12.68,.62,.19),
      (14.32,.90,.23),(15.13,.47,-.27),(15.80,.36,.33),(16.85,1,.06),
      (17.44,.49,.5),(19.29,.45,-.48),(22.95,.92,.12),(24.22,.67,.17),
      (25.28,.77,.15),(27.16,.49,.12),(31.54,1.17,.1),(32.27,.83,-.3),
      (33.76,.77,-.29),(34.03,.68,.38)]
rush=[(1.30,.82,.54,.07),(2.57,.52,.66,.12),(4.26,.52,.8,.23),(5.54,.45,-.53,.16),
      (8.60,.71,.74,.23),(9.24,.33,-.52,.18),(11.50,.45,.61,.15),(12.67,.36,.55,.16),
      (14.26,.68,.76,.2),(15.10,.32,-.55,.18),(16.85,.54,.65,.22),(17.52,.63,-.67,.18),
      (19.29,.62,.78,.21),(22.90,.74,.72,.23),(24.20,.62,.64,.13),(25.20,.42,.8,.2),
      (31.53,.81,.62,.23),(32.56,.94,-.55,.20),(33.73,.60,.62,.17)]
mix(hits,rush,[(2.61,2.13,.08),(4.33,.94,.09),(19.44,3.55,.10),(22.91,3.61,.15),
               (25.25,6.34,.18)],[(4.33,1.14),(6.15,.6),(9.49,.66),(14.36,1.17),
                                  (16.95,1.2),(23.01,.9),(33.81,2.45)],31.57)
# Stable, cool shadows and warmer highlights across the generated takes.
lut=np.arange(256,dtype=np.float32)
grade=np.clip(np.stack([lut*1.02+5,lut*1.045-10,lut*1.08-20],axis=1),0,255).astype('uint8')[None,:,:]
shade=np.clip(1.036-.12*(((grid[:,:,0]-416)/416)**2+((grid[:,:,1]-230)/260)**2),.74,1)
shade=cv.merge([shade]*3)
def compose(frame,t,pose,k):
    zoom,x,y=pose
    shake=0
    for at,power,_ in hits:
        dt=t-at
        if 0<=dt<.28:shake+=power*np.exp(-dt*14)
    zoom+=.105*shake
    x+=.016*shake*np.sin(t*131)
    y+=.022*shake*np.cos(t*109)
    # Uniform magnification; never bend a character independently.
    dx=np.clip(W*(.5-zoom*x),W*(1-zoom),0)
    dy=np.clip(H*(.5-zoom*y),H*(1-zoom),0)
    img=cv.warpAffine(frame,np.array([[zoom,0,dx],[0,zoom,dy]]),(W,H),flags=cv.INTER_CUBIC)
    img=cv.LUT(img,grade)
    img=cv.multiply(img,shade,dtype=cv.CV_8U)
    if 19.4<t<32.45:
        # Select the luminous cyan shield, leaving orange clothing untouched.
        b,g,r=cv.split(img)
        mask=cv.subtract(cv.min(b,g),r)
        mask=cv.subtract(mask,42)
        strength=min(1,(t-19.4)/3,(32.45-t)*2)
        glow=cv.GaussianBlur(mask,(0,0),6)
        b=cv.addWeighted(b,1,glow,.42*strength,0)
        g=cv.addWeighted(g,1,mask,-.64*strength,0)
        r=cv.addWeighted(r,1,glow,.64*strength,0)
        img=cv.merge([b,g,r])
    for at,cx,cy in [(4.3,.53,.36),(14.32,.62,.42),(16.85,.49,.45),(22.95,.58,.39),(31.57,.54,.43)]:
        d=t-at
        if -.11<d<.21:
            rng=np.random.default_rng(k//2)
            overlay=img.copy()
            for _ in range(56):
                a=rng.uniform(0,6.2832)
                radius=rng.uniform(.55,1.3)+abs(d)*1.6
                def pt(r):return (int(W*cx+W*.5*r*np.cos(a)),int(H*cy+H*.5*r*np.sin(a)))
                cv.fillConvexPoly(overlay,np.array([pt(radius),pt(radius+1),pt(radius+.93)+(np.array([3,5]))],np.int32),(255,242,240),cv.LINE_AA)
            img=cv.addWeighted(img,.56,overlay,.44,0)
        if 0<=d<.095:
            a=(1-d/.095)*(.8 if at>31 else .39)
            img=cv.convertScaleAbs(img,alpha=1-a,beta=249*a)
    if t<.22 or t>37.32:
        img=cv.convertScaleAbs(img,alpha=max(0,min(1,t/.22,(37.98-t)/.66)))
    return img

proc=sp.Popen(["ffmpeg","-nostdin","-y","-v","error","-f","rawvideo","-pix_fmt","bgr24",
 "-s","832x480","-r","60","-i","-","-i","fx.wav","-map","0:v","-map","1:a",
 "-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
 "-movflags","+faststart","site/duel60.mp4"],stdin=sp.PIPE)
start=0
sheet=np.zeros((6*120,3*208,3),np.uint8)
for shot,(i,first,last,end,src,dst) in enumerate(shots):
    print("Editing",shot+1,"take",i+1,flush=True)
    clip=frames(i)
    stop=round(end*60)
    pair=-1
    for k in range(start,stop):
        u=(k-start)/(stop-start)
        pos=(first+(last-first)*u)*len(clip)/3
        n=min(len(clip)-2,int(pos))
        if n!=pair:
            tween=Tween(clip[n],clip[n+1])
            pair=n
        pose=np.array(src)+(np.array(dst)-src)*u*u*(3-2*u)
        out=compose(tween.at(pos-n),k/60,pose,k)
        proc.stdin.write(out.tobytes())
        if k==(start+stop)//2:
            y=shot//3*120
            x=shot%3*208
            sheet[y:y+120,x:x+208]=cv.resize(out,(208,120),interpolation=cv.INTER_AREA)
    start=stop
    del clip
proc.stdin.close()
assert proc.wait()==0 and start==2280
cv.imwrite("site/edit60.jpg",sheet)
cv.imwrite("site/opening.jpg",cv.resize(cv.imread("opening.png"),(832,480),interpolation=cv.INTER_AREA))
streams=json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-of","json","site/duel60.mp4"]))["streams"]
v,a=streams
assert int(v["nb_frames"])==2280 and v["avg_frame_rate"]=="60/1"
assert a["channels"]==2 and a["codec_name"]=="aac"
assert all(abs(float(s["duration"])-38)<.03 for s in streams)
print("Verified",v["nb_frames"],v["avg_frame_rate"],a["sample_rate"],a["channels"])
