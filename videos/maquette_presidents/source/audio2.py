import json,subprocess,numpy as np
from scipy.signal import butter,sosfilt
sr=44100;B=60/145;O=.25;D=43.4;N=int(D*sr)
def load(f):return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","2","-ar",str(sr),"-"],capture_output=True).stdout,'f4').reshape(-1,2).astype(float)
v=load("voice.mp3");m=load("tt3/snd.wav")[:N]
seg=[(0,.0,.82),(2,1.23,2.44),(6,2.84,3.83),(9,4.31,6.34),(14,6.9,8.27),(18,8.63,10.41),(24,10.77,12.71),(29,13.02,13.84),(32,14.4,16.98),(40,17.34,19.02),(46,19.32,20.1),(48,20.57,21.23),(52,21.89,22.58),(54,22.99,24.46),(58,24.76,26.15),(62,26.45,27.47),(65,27.83,28.77),(68,29.25,31.18),(74,31.83,33.8),(80,34.02,35.64),(86,36.05,37.13),(89,37.53,38.17),(91,38.29,39.11),(94,39.52,41.38)]
V=np.zeros((N,2));pe=0
for b,s,e in seg:
  a=max(0,int((s-.04)*sr));x=v[a:int((e+.1)*sr)].copy();f=int(.02*sr);x[:f]*=np.linspace(0,1,f)[:,None];x[-f*2:]*=np.linspace(1,0,f*2)[:,None]
  t=O+b*B-.04;assert t>=pe-.12,(b,t,pe);i=int(t*sr);V[i:i+len(x)]+=x;pe=t+len(x)/sr
V*=.16/np.sqrt((V[abs(V).max(1)>.02]**2).mean());V=np.tanh(V*1.15)
rng=np.random.default_rng(1);X=np.zeros((N+sr,2));T=lambda d:np.arange(int(d*sr))/sr
t=T(.35);w=sosfilt(butter(2,[700,6000],'band',fs=sr,output='sos'),rng.normal(size=len(t)))*(t/.35)**3
t=T(.7);h=np.sin(2*np.pi*(42*t+5*(1-np.exp(-16*t))))*np.exp(-6*t)
for k in(6,14,24,32,40,46,52,62,74,86,94):
  i=int((O+k*B)*sr);X[i-len(w):i]+=w[:,None]*.07;X[i:i+len(h)]+=h[:,None]*.3
for k in(0,48,70,81):
  i=int((O+k*B)*sr);X[i:i+len(h)]+=h[:,None]*.35
X=X[:N]
env=np.convolve(abs(V).max(1)[::100],np.ones(60)/60,'same');env=np.repeat(np.clip(env/.05,0,1),100)[:N]
M=m*(.62-.34*env)[:,None]
def out(a,f):
  a=a*1.;a[-sr//2:]*=np.linspace(1,0,sr//2)[:,None]
  subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(sr),"-ac","2","-i","-","-af","loudnorm=I=-14:TP=-1.5","-ar",str(sr),f],input=a.astype('f4').tobytes())
out(V+X+M,"mix2.wav");out(V+X,"voixseule.wav")
