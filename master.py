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

def vortex():
    plate=cv.resize(cv.imread("opening.png"),(W,H))
    for t in np.linspace(0,1,72):
        layer=np.zeros_like(plate)
        for side,color in [(-1,(24,103,255)),(1,(255,164,31))]:
            def point(u):
                r=182*(1-min(1,u/.77)**3)
                theta=12*u*u
                return (int(416+side*r*np.cos(theta)),int(215+side*r*.73*np.sin(theta)))
            if t<.8:
                for j in range(46,0,-1):
                    u=max(0,t-j*.004)
                    cv.line(layer,point(u),point(u+.004),color,48-j,cv.LINE_AA)
                cv.circle(layer,point(t),17,(237,250,255),-1,cv.LINE_AA)
            if t>.76:
                r=int((t-.76)*1980)
                cv.ellipse(layer,(416,215),(r,r//2),side*36,0,360,color,7,cv.LINE_AA)
        img=cv.convertScaleAbs(plate,alpha=.69+.23*np.cos(t*6.28))
        yield cv.add(img,cv.addWeighted(layer,1,cv.GaussianBlur(layer,(45,45),11),1.65,0))

def frames(i):
    if i==-1:return list(vortex())
    cap=cv.VideoCapture(f"site/stunt{i-13}.mp4" if i>=13 else f"site/duel-v1/{i:02}.mp4")
    data=[]
    while True:
        ok,frame=cap.read()
        if not ok:break
        data.append(cv.resize(frame,(832,480)))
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


cut(1,.12,1.62,1.26,mid,wide,(1.15,.72),.98)
cut(1,1.62,2.97,2.45,wide,low,(2.75,2.21),.47,-.34)
cut(0,.42,2.94,4.53,right,wide)
cut(2,.09,1.72,5.91,wide,left)
cut(2,1.72,2.98,6.92,left,mid)
cut(3,.02,1.6,8.41,mid,low,(.29,7.24),.56,-.28)
cut(3,1.6,2.46,9.23,low,left)
cut(4,.05,1.72,10.97,wide,mid,(1.25,10.54),.81)
cut(4,1.72,2.98,12.46,mid,wide,(2.25,11.82),1,.3)
cut(5,.04,.75,13.26,wide,low,(.46,13.02),.46,-.25)
cut(5,.75,1.49,13.94,low,(1.75,.49,.68),(1.09,13.62),.52)
cut(6,1.15,2.98,15.6,mid,wide,(2.04,14.81),1)

cut(13 if Path("site/stunt0.mp4").exists() else -1,0,3,18.77,wide,mid)
cut(7,.06,2.88,21.14,left,(1.56,.4,.43))
cut(8,.1,1.56,23.00,right,mid,(.75,21.75),.61,.33)
cut(8,1.56,2.97,24.64,mid,wide,(2.67,24.21),.93)
cut(12,1.55,2.96,26.38,(1.44,.6,.41),(1.85,.56,.44),(1.88,25.08),.64)
cut(9,.12,1.52,28.39,mid,wide)
cut(9,1.52,2.96,30.46,wide,mid,(2.37,29.31),.72)
cut(10,.06,1.86,32.99,mid,(1.61,.55,.44))
cut(10,1.86,2.97,34.59,wide,mid,(2.06,33.38),1.19)
cut(11,.06,1.54,36.48,wide,mid,(1.04,35.81),.82,-.28)
cut(11,1.54,2.96,38.00,mid,low)
bolts=[(3.14,-1),(3.51,-1),(3.88,-1),(4.24,-1)]
hits.extend((at,.48,.31*side) for at,side in bolts)
hits.extend([(7.76,.71,-.4),(18.04,.94,.01),(19.62,.51,-.26),(35.92,.57,.4)])
rush=[(at,.32 if s<.7 else .48,.73*np.sign(p),.13+.09*s) for at,s,p in hits]
mix(hits,rush,[(2.77,1.65,.1),(11.42,.74,.12),(15.61,2.54,.14),(22.64,3.91,.13),(26.61,5.83,.17)],[(.73,.9),(7.24,1.13),(11.82,.97),(14.83,1.13),(24.79,.89),(35.82,2.1)],33.38)
# Check each edit in source time, before retiming, optical flow or effects.
def audit():
    seen={}
    signatures=[]
    for i,a,b,end,*_ in shots:
        assert 0<=a<b<=3 and a>=seen.get(i,0),("replayed range",i,a,b)
        seen[i]=b
    for i in seen:
        clip=frames(i)
        samples=np.stack([cv.resize(f,(64,36),interpolation=cv.INTER_AREA) for f in clip]).astype(np.float32)
        samples=samples[np.linspace(0,len(samples)-1,24).astype(int)]
        motion=np.mean(np.abs(np.diff(samples,axis=0)))
        assert motion>.25,("frozen take",i)
        for j,prev in signatures:
            assert np.mean(np.abs(samples-prev))>1.5,("near duplicate take",i,j)
        signatures.append((i,samples))
        del clip
    print("Verified non-overlapping ranges and distinct takes",len(signatures))
audit()

# Time measured in seconds relative to contact. Compress anticipation and
# add a two-frame hit stop. Source movement accelerates into contact.
def time_map(u,mark,contact):
    if mark is None:return u
    # 'contact' is the desired fraction of the shot, 'mark' its source fraction.
    return float(np.interp(u,[0,contact*.56,contact,contact+.025,contact+.45*(1-contact),1],
                     [0,mark*.26,mark,mark,mark+.78*(1-mark),1]))

def powers(img,t,k):
    fx=np.zeros_like(img)
    rng=np.random.default_rng(k//3)
    ice=(255,178,57)
    fire=(36,131,255)
    def glow(points,color,w):
        path=np.int32(points)
        for width,c in [(w,color),(max(1,w//3),(235,250,255))]:
            cv.polylines(fx,[path],False,c,width,cv.LINE_AA)
    if 7.15<t<8.22:
        # A travelling ridge of jagged basalt erupts beneath the guard.
        for j in range(8):
            u=(t-7.15-.079*j)*2.15
            if not 0<u<1:continue
            x=626-j*57
            h=int((113+11*j)*np.sin(np.pi*u)**.65)
            top=(x-h//3,421-h)
            cv.fillConvexPoly(img,np.int32([(x-37,465),top,(x+44,465)]),(68,54,56),cv.LINE_AA)
            cv.fillConvexPoly(img,np.int32([(x+12,465),top,(x+44,465)]),(115,82,73),cv.LINE_AA)
            glow([(x-37,465),top,(x+43,465)],ice,4)
    elif 11.43<t<12.21:
        # Crescent follows the high kick.
        u=(t-11.43)/.78
        for j in range(21):
            theta=np.linspace(4.0+u*3+j*.075,4.0+u*3+(j+1)*.075,6)
            glow(np.c_[383+201*np.cos(theta),263+177*np.sin(theta)],fire,1+int(19*np.sin(j*.15)*np.sin(u*np.pi)))
    elif 18.42<t<19.76:
        u=(t-18.42)/1.34
        for j in range(3):
            x=np.linspace(574,574-327*min(1,u*3.3),29)
            y=204+np.sin(np.linspace(0,6.28,29)+j*2+u*14)*25
            y+=rng.normal(0,11,29)
            glow(np.c_[x,y],ice,5)
    else:return img
    return cv.add(img,cv.addWeighted(fx,1,cv.GaussianBlur(fx,(31,31),7),1.35,0))
burst=cv.imread('burst.png',0) if Path('burst.png').exists() else None
burst_count=0
def discharge(img,t):
    global burst_count
    if burst is None:return img
    for at,x,y,spin in [(.72,440,180,1),(7.76,327,265,-1),(11.82,478,201,1),(14.81,413,200,-1),(18.04,416,216,1),(24.21,461,184,-1),(29.31,474,197,1),(33.38,432,192,-1)]:
        d=t-at
        if not -.08<=d<.44:continue
        u=(d+.08)/.52
        m=cv.getRotationMatrix2D((256,256),spin*(36*u+at*83),.15+1.85*u**.65)
        m[:,2]+=[x-256,y-256]
        l=cv.warpAffine(burst,m,(W,H))
        fall=np.maximum(0,1-((grid[:,:,0]-x)**2+(grid[:,:,1]-y)**2)/(37+400*u**.65)**2)
        l=np.uint8(l*fall*min(1,u*7)*(1-u)**1.4)
        layer=cv.merge([l//3,cv.convertScaleAbs(l,alpha=.7),l])
        if spin<0:layer=layer[:,:,::-1].copy()
        burst_count+=1
        return cv.add(img,layer)
    return img

def techniques(img,t,k):
    img=powers(img,t,k)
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
        y=202 if abs(at-35.81)>.05 else 305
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
        out=discharge(out,k/60)
        proc.stdin.write(out.tobytes())
        if k==(start+stop)//2:
            y=shot//3*120
            x=shot%3*208
            sheet[y:y+120,x:x+208]=cv.resize(out,(208,120),interpolation=cv.INTER_AREA)
    start=stop
    del clip
proc.stdin.close()
if burst is not None:
    assert burst_count>200
    print("Verified Horde effect frames",burst_count)
else:print("No fresh Horde output, standard edit only")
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
for j,(a,b) in enumerate([(6.5,12.5),(15.6,18.6),(32,35)]):
    parts.extend([f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{j}]",
                  f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={b-a-.08}:d=0.08[a{j}]"])
parts.append("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
sp.run(["ffmpeg","-nostdin","-v","error","-y","-i","site/duel60.mp4","-filter_complex",";".join(parts),
        "-map","[v]","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","16","-r","60","-c:a","aac","-movflags","+faststart","site/combo.mp4"],check=True)
assert int(sp.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=nb_frames","-of","csv=p=0","site/combo.mp4"]))==720
print("Verified 12s combo")
