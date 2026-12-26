"""Render a three-second procedural duel for the AnimeForge demo."""
import math, random, subprocess, os
from PIL import Image, ImageDraw

seed = int(os.getenv("GITHUB_RUN_NUMBER", "1"))
rng = random.Random(seed)
ink = "#100e23"
gold, ice = "#ff572f", "#35ece3"
W,H = 960,540
bg = Image.new("RGB",(W,H))
p = ImageDraw.Draw(bg)
for i in range(H):
    u = min(1,i/400)
    p.line((0,i,W,i),tuple(int(a+(b-a)*u) for a,b in zip((45,29,80),(255,159,105))))
p.ellipse((382,64,598,280),"#fff0be")
for k,color in enumerate(["#ae5972","#673958","#302349"]):
    y = 245+k*65
    p.polygon([(0,H)]+[(x,y+rng.randrange(-56,26)) for x in range(0,1000,40)]+[(W,H)],color)
for x in (46,147,779,880):
    y=rng.randint(96,260)
    p.rectangle((x,y,x+35,440),ink)
    p.rectangle((x-8,y,x+43,y+15),ink)
    p.rectangle((x+30,y+16,x+34,420),"#803351")
p.rectangle((0,425,W,H),ink)
for y in (426,444,479,532):
    p.line((0,y,W,y),"#5e3356",3)
for x in range(-800,1900,150):
    p.line((480+(x-480)*.32,425,x,540),"#5e3356",2)
particles=[(rng.random()*6.28,rng.uniform(5,23),rng.randrange(2,7)) for _ in range(74)]
def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

def actor(x,s,c,attack,crouch,air,pose):
    y=431-air
    def points(*args):return [(x+s*a,y+b) for a,b in args]
    def poly(color,*args): d.polygon(points(*args),color)
    def limb(color,width,*args):
        for col,w in [(ink,width+7),(color,width)]:
            d.line(points(*args),col,w,joint="curve")
    h=-103+crouch
    b=15+attack*38
    m=h-75
    d.ellipse((x-104,424,x+104,441),"#08091a")
    for side in (-1,1):
        knee=(side*51+17,h*.56-12-air*.45)
        foot=(side*(72+attack*20),-9-air*.24)
        limb("#28233d",33,(0,h),knee,foot)
        limb(ink,16,foot,(foot[0]+20,foot[1]+2))
        d.line(points((0,h-7),knee,foot),c,3)
    poly(c,(b,m),(b-70,m-6),(b-134,m-30+pose),(b-78,m+10))
    poly(ink,(-19,h+8),(b-28,m-9),(b+29,m-7),(20,h+7))
    poly(c,(b-24,m-5),(b+18,m),(18,h-8),(-17,h-16))
    poly("#292039",(b-16,m+6),(b+7,m+9),(0,h-15))
    limb("#39304d",19,(b,m+6),(b-42,m+47),(b+3,m+39))
    poly("#ffbd89",(b-14,m-39),(b+17,m-38),(b+21,m-15),(b+11,m-4),(b-12,m-11))
    poly(ink,(b+16,m-24),(b+26,m-44),(b+4,m-43),(b-24,m-57),(b-17,m-44),(b-49,m-45),(b-22,m-27),(b-31,m-18),(b-9,m-7),(b+8,m-31))
    d.line(points((b+8,m-22),(b+18,m-24)),ink,4)
    fist=(b+39+attack*72,m-18+attack*18)
    limb("#403049",22,(b,m+5),(b+20+attack*34,m+39-attack*38),fist)
    limb(c,23,(fist[0]-11,fist[1]+3),fist)
    return points(fist)[0]

pipe=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","960x540","-r","24","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart","site/fight.mp4"],stdin=subprocess.PIPE)
for f in range(72):
    im=bg.copy()
    d=ImageDraw.Draw(im)
    for a,v,r in particles:
        x=(v*49+f*r)%960
        y=(a*80-f*1.2)%435
        d.line((x,y,x+r,y-1),"#ffd582",2)
    for s,c,hit in [(1,gold,21),(-1,ice,42)]:
        rush=ease((f-11)/10)-ease((f-46)/13)
        strike=ease((f-hit+6)/6)-ease((f-hit-2)/7)
        block=ease((f-(63-hit)+5)/5)-ease((f-(63-hit)-2)/7)
        x=480-s*(330-164*rush)
        crouch=32*(ease(f/10)-ease((f-11)/7))+14*math.sin(f*.25)**2*(1-rush)
        if 13<=f<=20 or .2<strike<.99:
            for j in range(14):
                y=rng.randrange(210,407)
                d.line((x,y,x-s*rng.randrange(100,340),y),c,rng.randrange(1,5))
        actor(x,s,c,strike+block,crouch,math.sin(rush*math.pi)*35,12*math.sin(f*.42+s))
    for t,color in [(f-21,ice),(f-42,gold)]:
        if 0<=t<16:
            if t==0: im=Image.new("RGB",(W,H),ink);d=ImageDraw.Draw(im)
            r=20+t*15
            d.ellipse((480-r*.4,253-r,480+r*.4,253+r),outline=color,width=max(1,11-t))
            for a,v,z in particles:
                def ray(k):return (480+math.cos(a)*k*v,253+math.sin(a)*k*v+.46*t*t)
                d.line((ray(t+1),ray(t+1+z*.7)),color if z%2 else "#fffbd5",max(1,z-t//3))
    if seed%2==0: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    pipe.stdin.write(im.tobytes())
pipe.stdin.close()
assert pipe.wait()==0
