"""Free, local music bed (96 bpm C-minor trap-lite) + SFX synth + ducked mix. Library used by build_audio.py.
CLI: python tools/audio.py music <dur> <out.wav> | sfx <events.json> <dur> <out.wav> | mix <voice.wav> <sfx.wav> <music.wav> <dur> <out.wav>
"""
import sys,json,numpy as np,wave
SR=48000
def save(p,a):
    a=np.clip(a,-1,1);w=wave.open(p,'w');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype(np.int16).tobytes());w.close()
def load(p):
    w=wave.open(p);a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
    if w.getnchannels()==2:a=a.reshape(-1,2).mean(1)
    return a
def env(n,a=0.005,r=None):
    e=np.ones(n);k=int(a*SR);e[:k]=np.linspace(0,1,k)
    if r:e*=np.exp(-np.arange(n)/(r*SR))
    return e
def lp(x,c):  # one-pole lowpass, c in Hz
    a=np.exp(-2*np.pi*c/SR);y=np.empty_like(x);s=0.0
    from scipy.signal import lfilter
    return lfilter([1-a],[1,-a],x)
def kick():
    n=int(0.5*SR);t=np.arange(n)/SR;f=45+120*np.exp(-t*30);ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*6)*0.9
def clap():
    n=int(0.25*SR);t=np.arange(n)/SR;x=np.random.randn(n)
    from scipy.signal import butter,lfilter
    b,a=butter(2,[900/(SR/2),3000/(SR/2)],'band');x=lfilter(b,a,x)
    e=np.exp(-t*25)+0.6*np.exp(-np.maximum(t-0.012,0)*30)*(t>0.012)
    return x*e*0.6
def hat():
    n=int(0.06*SR);t=np.arange(n)/SR;x=np.random.randn(n)
    from scipy.signal import butter,lfilter
    b,a=butter(2,7000/(SR/2),'high');return lfilter(b,a,x)*np.exp(-t*70)*0.25
def note(f,dur,kind='pad'):
    n=int(dur*SR);t=np.arange(n)/SR
    if kind=='pad':
        x=sum(np.sin(2*np.pi*f*d*t+np.sin(2*np.pi*0.3*t)*0.4) for d in (1,1.003,0.997,2.0*1.001))/4
        e=np.minimum(1,t/0.4)*np.minimum(1,(dur-t)/0.4);return x*e
    if kind=='bass':
        x=np.sin(2*np.pi*f*t)+0.2*np.sin(4*np.pi*f*t);return x*np.minimum(1,t/0.01)*np.exp(-t*1.5)
    if kind=='pluck':
        x=np.sign(np.sin(2*np.pi*f*t))*0.3+np.sin(2*np.pi*f*t);return lp(x,2500)*np.exp(-t*9)*0.5
def music(dur):
    np.random.seed(7);bpm=96;beat=60/bpm;N=int(dur*SR)+SR;out=np.zeros(N)
    def put(x,ts,g=1):
        i=int(ts*SR);
        if i>=N:return
        m=min(len(x),N-i);out[i:i+m]+=x[:m]*g
    K,C_,Hh=kick(),clap(),hat()
    prog=[(261.63,[261.63,311.13,392.0]),(207.65,[207.65,261.63,311.13]),(155.56,[311.13,392.0,466.16]),(233.08,[233.08,293.66,349.23])]
    bars=int(dur/(4*beat))+1
    for b in range(bars):
        t0=b*4*beat;root,ch=prog[(b//1)%4]
        for f in ch:put(note(f/2,4*beat,'pad'),t0,0.10)
        put(note(root/4,2*beat,'bass'),t0,0.35);put(note(root/4,1.5*beat,'bass'),t0+2.5*beat,0.3)
        arp=[ch[0],ch[1],ch[2],ch[1]*2]
        for s in range(8):put(note(arp[s%4],0.3,'pluck'),t0+s*beat/2,0.06)
        if b>=1:
            put(K,t0,0.8);put(K,t0+2.5*beat,0.6);put(K,t0+2*beat,0.0)
            put(C_,t0+beat,0.5);put(C_,t0+3*beat,0.5)
            for s in range(8):put(Hh,t0+s*beat/2,0.9 if s%2 else 0.5)
            if b%4==3:
                for s in range(6):put(Hh,t0+3*beat+s*beat/6,0.6)
    out=out[:int(dur*SR)];out/=np.abs(out).max()+1e-9
    f=int(1.5*SR);out[-f:]*=np.linspace(1,0,f);return out*0.9
def sfx(ev,dur):
    N=int(dur*SR)+SR;out=np.zeros(N);np.random.seed(3)
    from scipy.signal import butter,lfilter
    for kind,ts,*g in ev:
        g=g[0] if g else 1.0;i=int(ts*SR)
        if kind=='whoosh':
            n=int(0.45*SR);t=np.arange(n)/SR;x=np.random.randn(n);c=np.linspace(400,5000,n)
            y=np.zeros(n);
            for k in range(0,n,512):
                b,a=butter(2,min(c[k],20000)/(SR/2),'low');y[k:k+512]=lfilter(b,a,x[k:k+512])
            x=y*np.sin(np.pi*t/0.45)**2*0.5;i-=int(0.2*SR)
        elif kind=='pop':
            n=int(0.12*SR);t=np.arange(n)/SR;f=900*np.exp(-t*20)+300;x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*35)*0.45
        elif kind=='ding':
            n=int(0.8*SR);t=np.arange(n)/SR;x=(np.sin(2*np.pi*1568*t)+0.5*np.sin(2*np.pi*2349*t))*np.exp(-t*6)*0.22
        elif kind=='thud':
            n=int(0.5*SR);t=np.arange(n)/SR;f=60+90*np.exp(-t*25);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7)*0.9;x+=np.random.randn(n)*np.exp(-t*40)*0.2
        elif kind=='click':
            n=int(0.03*SR);t=np.arange(n)/SR;x=np.random.randn(n)*np.exp(-t*300)*0.3
        elif kind=='tick':
            n=int(0.05*SR);t=np.arange(n)/SR;x=np.sin(2*np.pi*2200*t)*np.exp(-t*120)*0.18
        elif kind=='riser':
            n=int(1.2*SR);t=np.arange(n)/SR;x=np.random.randn(n);b,a=butter(2,3000/(SR/2),'high');x=lfilter(b,a,x)*(t/1.2)**2*0.25;i-=n
        i=max(i,0);m=min(len(x),N-i);out[i:i+m]+=x[:m]*g
    return out[:int(dur*SR)]
def mix(v,s,mu,dur):
    N=int(dur*SR)
    pad=lambda a:np.pad(a,(0,max(0,N-len(a))))[:N]
    v,s,mu=pad(v),pad(s),pad(mu)
    e=lp(np.abs(v),3);e=e/(e.max()+1e-9);duck=1-0.55*np.clip(e*3,0,1)  # duck music under voice
    out=v*1.0+s*0.8+mu*0.16*duck
    return out/max(1,np.abs(out).max()/0.97)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='music':save(sys.argv[3],music(float(sys.argv[2])))
    elif m=='sfx':save(sys.argv[4],sfx(json.load(open(sys.argv[2])),float(sys.argv[3])))
    elif m=='mix':save(sys.argv[6],mix(load(sys.argv[2]),load(sys.argv[3]),load(sys.argv[4]),float(sys.argv[5])))
