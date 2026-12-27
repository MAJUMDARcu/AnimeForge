"""Synthesize original non-musical combat Foley at 48 kHz in the cloud."""
import numpy as np
from scipy.signal import butter, sosfilt
import wave
R=48000
rng=np.random.default_rng(118)
bus=np.zeros((38*R,2))
def axis(d):return np.arange(round(d*R))/R
def place(start,y,pan=0):
    i=round(start*R)
    if i<0:y=y[-i:];i=0
    if i>=len(bus):return
    y=y[:len(bus)-i]
    a=np.broadcast_to(np.asarray(pan), (len(y),)) if np.isscalar(pan) else pan[:len(y)]
    bus[i:i+len(y)]+=y[:,None]*np.sqrt(np.stack([1-a,1+a],1)*.5)

def air(t,lo,hi):
    z=sosfilt(butter(2,[lo,hi],fs=R,btype="band",output="sos"),rng.normal(size=len(t)))
    return z/(z.std()+1e-8)

def swipe(at,d=.42,p=.6,g=.16):
    t=axis(d)
    u=t/d
    wavelet=np.sin(np.pi*u)**3
    place(at-.74*d,g*wavelet*(air(t,120,570)+.33*air(t,1200,4400)*u+.75*np.sin(6.283*(330*t-120*t*u))),p*(2*u-1))

def impact(at,g=1,p=0):
    t=axis(1.8)
    env=(1-np.exp(-t*1600))
    thump=np.sin(6.283*(48*t+5*(1-np.exp(-t*45))))*np.exp(-t*10)
    crack=(air(t,480,6100)*.48+air(t,110,390)*.85)*np.exp(-t*47)
    tail=air(t,42,143)*np.exp(-t*4)*.34
    place(at,g*env*(thump+crack+tail),p)

def rubble(at,d,g=.17):
    for _ in range(int(20*d)):
        u=rng.random()
        t=axis(.23)
        freq=rng.uniform(320,2800)
        z=air(t,480,5100)*.65+np.sin(freq*t*6.283)
        place(at+d*u,g*rng.uniform(.35,1)*(1-u)**1.4*z*np.exp(-t*60),rng.uniform(-.9,.9))

def plasma(at,d,g=.13):
    t=axis(d)
    u=t/d
    phase=6.283*(87*t+93*u*t+1.4*np.sin(t*18))
    crackle=air(t,2800,8500)*np.maximum(0,np.sin(77*t)*np.sin(113*t))**5
    z=(np.sin(phase)+.26*np.sin(phase*3.13)+.4*air(t,220,830)+.56*crackle)
    place(at,g*np.sin(np.pi*u)**.6*z,np.sin(4*t)*.38)

def bloom(at,g):
    t=axis(3.6)
    place(at,g*(air(t,35,105)+.34*air(t,120,710)+.12*air(t,2000,4300))*np.exp(-t*1.32)*(1-np.exp(-t*44)))
    rubble(at+.25,2.8,.32)

def mix(hits,whooshes,energies,stones,blast):
    t=axis(38)
    for side in (-.8,.8):
        place(0,.019*(air(t,77,360)+.22*air(t,620,1800))*(.68+.28*np.sin(.84*t+side)),side)
    for args in hits:impact(*args)
    for args in whooshes:swipe(*args)
    for args in energies:plasma(*args)
    for args in stones:rubble(*args)
    bloom(blast,.58)
    # Short reflections and a diffuse, decaying canyon tail.
    dry=bus.copy()
    for delay,gain in ((.041,.13),(.084,.095),(.133,.072),(.23,.045),(.39,.024)):
        n=int(delay*R)
        bus[n:]+=dry[:-n,::-1]*gain
    bus[:4800]*=np.linspace(0,1,4800)[:,None]
    bus[-48000:]*=np.linspace(1,0,48000)[:,None]
    samples=(np.tanh(bus*1.5)*26500).astype("<i2")
    with wave.open("fx.wav","wb") as out:
        out.setparams((2,2,R,0,"NONE","not compressed"))
        out.writeframes(samples.tobytes())
