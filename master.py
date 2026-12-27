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
    return cv.remap(x,coords.astype(np.float32,copy=False),None,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)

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
    cap=cv.VideoCapture(f"site/stunt{i-13}.mp4" if i>=13 else f"site/duel-v1/{i:02}.mp4")
    data=[]
    while True:
        ok,frame=cap.read()
        if not ok:break
        data.append(frame)
    cap.release()
    assert len(data)>40
    return data

wide=(1.03,.5,.5)
mid=(1.24,.5,.46)
low=(1.51,.5,.62)
left=(1.78,.32,.38)
right=(1.73,.67,.39)
shots=[]
marks={}
hits=[]
def cut(i,a,b,end,src=wide,dst=mid,hit=None,power=.8,pan=.12):
    start=shots[-1][3] if shots else 0
    if hit:
        frame,at=hit
        assert a<frame<b and start<at<end-.08
        marks[len(shots)]=((frame-a)/(b-a),(at-start)/(end-start))
        hits.append((at,power,pan))
    shots.append((i,a,b,end,src,dst))

cut(1,.12,1.61,1.05,mid,wide,(1.15,.66),.94)
cut(1,1.61,2.94,1.92,wide,low,(2.73,1.76),.43,-.35)
cut(2,1.63,2.98,2.68,left,mid)
cut(3,.02,1.56,3.54,mid,low,(.28,2.88),.48,-.31)
cut(3,1.56,2.41,4.08,low,left)
cut(4,.48,1.68,4.91,mid,wide,(1.25,4.58),.74)
cut(4,1.68,2.98,5.88,wide,mid,(2.25,5.35),1,.31)
cut(5,.05,.77,6.42,mid,low,(.47,6.22),.43,-.24)

# Low guard into a close-range flurry
cut(5,.77,1.42,6.82,low,(1.88,.48,.68),(1.08,6.62),.52)
cut(7,.12,2.48,8.15,left,mid,(1.16,7.54),.7)
cut(1,.84,1.48,8.55,right,(1.53,.54,.39),(1.16,8.34),.83)
cut(1,1.48,2.87,9.34,mid,wide)
cut(0,.67,2.88,10.66,wide,left)
cut(2,1.45,2.98,11.56,mid,wide)
cut(3,.05,1.35,12.36,wide,mid,(.31,11.79),.59,-.26)
cut(3,1.35,2.42,13.02,mid,right)
cut(6,1.45,2.92,14.21,mid,wide,(2.04,13.56),.98)
# Return from dust, aerial counter and follow-up
cut(7,.12,1.65,15,left,(1.43,.38,.4))
cut(4,.09,1.47,15.81,wide,mid,(1.25,15.61),.71)
cut(4,1.47,2.59,16.43,mid,(1.47,.58,.47),(2.25,16.21),.89,.27)
cut(4,2.59,2.98,16.72,mid,wide)
cut(5,.03,.72,17.19,wide,mid,(.36,16.94),.47,-.28)
cut(6,1.58,2.91,18.06,wide,mid,(2.04,17.54),1)
cut(0,.25,2.7,19.53,right,wide)
cut(2,1.31,2.96,20.54,wide,mid)
cut(7,.38,2.74,21.73,left,(1.54,.36,.45))
cut(8,.06,1.68,22.78,right,mid,(.72,22.14),.6,.24)
cut(8,1.68,2.96,23.67,mid,wide,(2.68,23.43),.91)
cut(12,1.58,2.96,24.54,(1.67,.57,.41),right)
# Parry, rush, break the barrier
cut(3,.13,1.43,25.31,mid,low,(.38,24.73),.6,-.25)
cut(3,1.43,2.34,25.87,low,left)
cut(7,.05,2.79,27.18,left,mid)
cut(12,.38,1.99,28.18,wide,mid,(1.65,27.92),.87)
cut(12,1.99,2.94,28.89,mid,(1.58,.58,.41))
cut(9,.09,1.48,30,wide,mid)
cut(9,1.48,2.96,31.25,mid,wide,(2.19,30.64),.66)
cut(10,.04,1.42,32.39,wide,(1.53,.53,.42))
cut(10,1.42,2.92,33.94,mid,wide,(2.03,33.03),1.18)
cut(11,.04,1.52,35.04,wide,mid,(1.04,34.64),.76,-.31)
cut(11,1.52,2.94,36.2,mid,low)
cut(2,1.72,2.97,36.91,left,mid)
cut(6,1.53,2.77,38,mid,wide,(2.04,37.34),1)
bolts=[(9.64,-1),(10.03,-1),(10.39,-1),(18.66,1),(19.04,1),(19.43,1),(26.18,1),(26.51,1),(26.88,1),(29.56,1),(29.82,1),(30.12,1)]
hits.extend((at,.48,.31*side) for at,side in bolts)
rush=[(at,.32 if s<.7 else .48,.73*np.sign(p),.13+.09*s) for at,s,p in hits]
mix(hits,rush,[(9.36,1.2,.09),(18.33,1.2,.09),(21.58,2.88,.12),(25.9,2.24,.1),(28.12,4.93,.17)],[(.69,.92),(5.39,.94),(13.6,.96),(17.6,.92),(23.48,.9),(34.66,1.42)],33.05)

# Time measured in seconds relative to contact. Compress anticipation and
# add a two-frame hit stop. Source movement accelerates into contact.
def time_map(u,mark,contact):
    if mark is None:return u
    # 'contact' is the desired fraction of the shot, 'mark' its source fraction.
    return float(np.interp(u,[0,contact*.56,contact,contact+.025,contact+.45*(1-contact),1],
                     [0,mark*.26,mark,mark,mark+.78*(1-mark),1]))

def techniques(img,t,k):
    for at,side in bolts:
        u=(t-at+.25)/.25
        if not 0<=u<=1.48:continue
        layer=np.zeros_like(img)
        color=(255,173,46) if side<0 else (32,117,255)
        y=174+int(at*100)%59
        def trace(v):
            return (int(416+side*155*(2*v-1)),int(y-36*np.sin(v*np.pi)))
        if u<=1:
            for j in range(8):
                v=max(0,u-j*.072)
                cv.line(layer,trace(v),trace(max(0,v-.075)),color,16-j*2,cv.LINE_AA)
            cv.line(layer,trace(u),trace(max(0,u-.22)),(255,255,255),6,cv.LINE_AA)
        else:
            cv.ellipse(layer,trace(1),(int(95*(u-1)),int(212*(u-1))),side*17,0,360,color,4,cv.LINE_AA)
        img=cv.add(img,cv.addWeighted(layer,1,cv.GaussianBlur(layer,(31,31),8),1.6,0))

    for at,strength,pan in hits:
        d=t-at
        if strength<.55 or d<-.19 or d>.31: continue
        x=int(416+pan*225)
        y=202 if abs(at-34.64)>.05 else 305
        direction=1 if pan>=0 else -1
        if d<-.018:
            # Directional smears drawn from the moving contour.
            f=max(0,np.sin((d+.19)/.19*np.pi))
            blurred=cv.blur(img,(35,1))
            img=cv.addWeighted(img,1-.22*f,blurred,.22*f,0)
            trail=img.copy()
            rnd=np.random.default_rng(k//2)
            for _ in range(46):
                yy=int(rnd.uniform(12,468))
                xx=int(rnd.uniform(0,832))
                length=int(rnd.uniform(28,176)*f)
                cv.line(trail,(xx,yy),(xx-direction*length,yy),(252,211,165) if pan<0 else (133,212,255),1,cv.LINE_AA)
            img=cv.addWeighted(img,.73,trail,.27,0)
        if 0<=d<.28:
            # Debris and sparks expand with ballistic falloff from the contact point.
            rng=np.random.default_rng(round(at*60))
            sparks=np.zeros_like(img)
            for q in range(38):
                a=rng.uniform(0,6.283)
                speed=rng.uniform(250,1620)
                def point(sec):
                    return (int(x+speed*sec*np.cos(a)),int(y+speed*sec*np.sin(a)*.72+575*sec*sec))
                color=(255,225,152) if pan<0 or t>20 else (100,192,255)
                cv.line(sparks,point(max(0,d-.042)),point(d+.01),color,1+int(q%7==0),cv.LINE_AA)
            img=cv.addWeighted(img,1,sparks,(1-d/.28)**1.3,0)
            if strength>.79:
                rad=int(25+1250*d)
                cv.ellipse(img,(x,y),(int(rad*.45),rad),-16*direction,-64,113,(235,235,255),max(1,round(4-15*d)),cv.LINE_AA)
    return img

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
    if 21.0<t<34.6:
        # Select the luminous cyan shield, leaving orange clothing untouched.
        b,g,r=cv.split(img)
        mask=cv.subtract(cv.min(b,g),r)
        mask=cv.subtract(mask,42)
        strength=min(1,(t-21.0)/3,(34.6-t)*2)
        glow=cv.GaussianBlur(mask,(0,0),6)
        b=cv.addWeighted(b,1,glow,.42*strength,0)
        g=cv.addWeighted(g,1,mask,-.64*strength,0)
        r=cv.addWeighted(r,1,glow,.64*strength,0)
        img=cv.merge([b,g,r])
    for at,cx,cy in [(a,.5+p*.27,.42) for a,s,p in hits if s>=.9]:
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
            a=(1-d/.095)*(.8 if at>33 else .39)
            img=cv.convertScaleAbs(img,alpha=1-a,beta=249*a)
    if t<.22 or t>37.32:
        img=cv.convertScaleAbs(img,alpha=max(0,min(1,t/.22,(37.98-t)/.66)))
    return img

proc=sp.Popen(["ffmpeg","-nostdin","-y","-v","error","-f","rawvideo","-pix_fmt","bgr24",
 "-s","832x480","-r","60","-i","-","-i","fx.wav","-map","0:v","-map","1:a",
 "-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
 "-movflags","+faststart","site/duel60.mp4"],stdin=sp.PIPE)
start=0
sheet=np.zeros((((len(shots)+2)//3)*120,3*208,3),np.uint8)
for shot,(i,first,last,end,src,dst) in enumerate(shots):
    print("Editing",shot+1,"take",i+1,flush=True)
    clip=frames(i)
    stop=round(end*60)
    pair=-1
    for k in range(start,stop):
        u=(k-start)/(stop-start)
        mark,contact=marks.get(shot,(None,None))
        pos=min(len(clip)-1,(first+(last-first)*time_map(u,mark,contact))*len(clip)/3)
        n=min(len(clip)-2,int(pos))
        if n!=pair:
            tween=Tween(clip[n],clip[n+1])
            pair=n
        pose=np.array(src)+(np.array(dst)-src)*u*u*(3-2*u)
        out=techniques(compose(tween.at(pos-n),k/60,pose,k),k/60,k)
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

# Preserve audio sync across the three excerpts.
parts=[]
for j,(a,b) in enumerate([(0,6.5),(15,18),(32.5,35)]):
    parts.extend([f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{j}]",
                  f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={b-a-.08}:d=0.08[a{j}]"])
parts.append("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
sp.run(["ffmpeg","-nostdin","-v","error","-y","-i","site/duel60.mp4","-filter_complex",";".join(parts),
        "-map","[v]","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","16","-r","60","-c:a","aac","-movflags","+faststart","site/combo.mp4"],check=True)
assert int(sp.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=nb_frames","-of","csv=p=0","site/combo.mp4"]))==720
print("Verified 12s combo")
