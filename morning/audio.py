import numpy as np,subprocess as s
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
import json
cfg=json.load(open('config.json'));day=cfg['day'];kind=cfg['voice']
sr=44100;T=22.5;N=int(sr*T);rng=np.random.default_rng(day+55000)
def read(f):return np.frombuffer(s.check_output(['ffmpeg','-loglevel','error','-i',f,'-ar',str(sr),'-ac','1','-f','f32le','-']),'<f4')
voice=np.zeros(N);ratio,depth,center=[(.955,.08,135),(.93,.1,120),(.967,.04,190)][kind]
for i,delay in enumerate([1.04,4.8,9,13.28,17.95]):
 x=read(str(i)+'.mp3');x=x[:int((np.where(abs(x)>.004)[0][-1]/sr+.18)*sr)]; t=np.arange(int(len(x)/ratio))/sr; w=2*np.pi*t;sp=ratio*(1+.005*np.sin(4.7*w)+.003*np.sin(6.19*w)-.022*(t/t[-1])**3);a=np.interp(np.cumsum(sp),np.arange(len(x)),x);a=sosfilt(butter(2,62,'high',fs=sr,output='sos'),a);low=sosfilt(butter(2,[center*.68,center*1.52],'band',fs=sr,output='sos'),a);a+=.36*low
 if len(a)>3.15*sr:
  a=np.frombuffer(s.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af',f'atempo={len(a)/(sr*3.1)}','-f','f32le','-'],input=a.astype('<f4').tobytes()),'<f4').copy()
  t=np.arange(len(a))/sr;w=2*np.pi*t
 a*=1+depth*(.6*np.sin(w*41+2*np.sin(w*3.9))+.4*np.sin(w*57)+.45*np.interp(t,t[::230],rng.normal(size=len(t[::230]))));a=.58*np.tanh(a*.12/a.std()/.58);a*=.117/a.std();pos=int(sr*delay);voice[pos:pos+len(a)]=a
 print(i,round(delay+len(a)/sr,2))
v=voice.copy()
for ms,g in [(61,.037),(87,.028),(123,.024),(173,.016),(216,.012)]:k=int(sr*ms/1000);v[k:]+=g*voice[:-k]
m=np.zeros((N,2))
def note(start,p,vel,pan,pad=False):
 i=int(sr*start);p+=(-3,0,2,4,-1,3,1)[day%7];t=np.arange(min(N-i,7*sr))/sr;w=2*np.pi*440*2**((p-69)/12)*t
 if pad:z=(np.sin(w)+.4*np.sin(w*1.003)+.09*np.sin(2*w))*(1-np.exp(-t*1.25))*np.exp(-t*.41)
 else:
  z=sum(a*np.sin(w*h+.12*np.sin(t*3.6))*np.exp(-t*d) for a,h,d in [(1,1,.83),(.3,2.002,1.34),(.15,3.005,1.75),(.07,4.01,3),(.03,6.03,4),(.24,1.002,.93)])*(1-np.exp(-t*100))
 m[i:i+len(t)]+=z[:,None]*np.array([1-pan,1+pan])*vel
for j,c in enumerate([[41,48,57,60,64,67],[45,52,55,60,64,72],[38,45,53,60,65,69],[43,50,57,59,62,67],[36,43,52,55,60,64]]):
 for h in range(3):note(.08+j*4.3,c[h],.19,h*.21-.18,True)
 order=list(rng.permutation([2,3,4,4,5])) if j<4 else [4,5,3,4]
 for k,ix in enumerate(order):note(.19+j*4.3+[0,.61,1.27,2.58,3.28][k]+rng.uniform(-.07,.07),c[ix],[.54,.38,.42,.32,.24][k],.25*np.sin(k+j))
for d,g in [(.18,.13),(.39,.12),(.65,.11),(.94,.09),(1.3,.07)]:k=int(sr*d);m[k:]+=g*m[:-k,::-1]
t=np.arange(N)/sr;amb=read('stream.m4a');amb=sosfilt(butter(2,[110,5600],fs=sr,btype='band',output='sos'),amb);amb=np.resize(amb,N);a=np.column_stack([amb,np.roll(amb,1360)]);bed=m*.026/m.std()+a*(.006 if cfg['water'] else 0)/a.std();mix=bed*(np.minimum(1,t*3)*np.clip((T-t)/2.5,0,1))[:,None]+v[:,None];write('sound.wav',sr,(mix.clip(-.99,.99)*32767).astype('int16'));print(abs(mix).max())
