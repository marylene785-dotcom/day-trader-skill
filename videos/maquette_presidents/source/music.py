import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
sr=44100;D=43.5;N=int(sr*D);bpm=144;b=60/bpm
rng=np.random.default_rng(3);L=np.zeros(N+sr*4);R=L.copy()
def add(x,t,g=1,p=0):
  i=int(t*sr)
  if i<0 or i>=N:return
  x=x[:len(L)-i];L[i:i+len(x)]+=x*g*(1-max(p,0));R[i:i+len(x)]+=x*g*(1+min(p,0))
def f(x,c,k):return sosfilt(butter(2,c,k,fs=sr,output='sos'),x)
T=lambda d:np.arange(int(d*sr))/sr
t=T(.45);kick=np.sin(2*np.pi*(48*t+ 110/28*(1-np.exp(-28*t))))*np.exp(-8*t)
t=T(.3);snare=f(rng.normal(size=len(t)),[900,7000],'band')*np.exp(-18*t)*.8+np.sin(2*np.pi*190*t)*np.exp(-25*t)*.5
t=T(.06);hat=f(rng.normal(size=len(t)),8000,'high')*np.exp(-70*t)
def bass(fr,d):
  t=T(d);x=np.sin(2*np.pi*fr*t)+.35*np.sin(4*np.pi*fr*t);return np.tanh(1.8*x)*np.minimum(1,t*200)*np.minimum(1,(d-t)*30)*np.exp(-1.2*t)
def pluck(fr,d=.5):
  t=T(d);return sum(np.sin(2*np.pi*fr*k*t)/k**1.4*np.exp(-(5+2*k)*t) for k in range(1,7))*np.minimum(1,t*400)
def pad(frs,d):
  t=T(d);x=sum(np.sign(np.sin(2*np.pi*fr*q*t)) for fr in frs for q in(.997,1.003));return f(x,520,'low')*np.minimum(1,t*2)*np.minimum(1,(d-t)*3)
n=lambda m:440*2**((m-69)/12)
bar=4*b;ch=[(38,[50,57,62,65]),(34,[46,53,58,62]),(36,[48,55,60,64]),(33,[45,52,57,61])]
k=0;tt=0
while tt<D:
  root,notes=ch[(k//2)%4];last=tt>=39.4
  if k%2==0: add(pad([n(m) for m in notes[1:]],2*bar),tt,.05)
  drums=k>=2 and not last
  if k>=1 and not last:
    for o,d in((0,1.4),(2.5,.9)): add(bass(n(root),d*b),tt+o*b,.42)
  for i,o in enumerate((0,1.5,3)if k%2==0 else(.5,2,3.5)):
    add(pluck(n(notes[(i+k)%4]+12)),tt+o*b,.13,(-1)**i*.4)
  if drums:
    for o in(0,1.5,2.75) if k%2 else (0,2.5): add(kick,tt+o*b,.75)
    add(snare,tt+2*b,.38)
    for i in range(8): add(hat,tt+i*b/2,.16 if i%2 else .1,.25)
    if k%4==3:
      for i in range(6): add(hat,tt+3*b+i*b/6,.12,-.2)
  tt+=bar;k+=1
t=T(2.2);boom=np.sin(2*np.pi*(36*t+60/9*(1-np.exp(-9*t))))*np.exp(-2.2*t)
for x in(0,6.9,21.9,26.45,31.83,36.05): add(boom,x,.6)
# whooshes on scene cuts
d=.45;t=T(d);w=f(rng.normal(size=len(t)),[500,5000],'band')*(t/d)**2
for x in (2.7,6.85,10.7,14.35,17.3,19.25,21.8,26.4,31.75,36.0,39.4): add(w,x-d,.22)
S=np.stack([L[:N],R[:N]],1);S=np.tanh(S*1.1);fo=int(1.5*sr);S[-fo:]*=np.linspace(1,0,fo)[:,None]
wavfile.write('music.wav',sr,(S/abs(S).max()*.9*32767).astype('int16'))
