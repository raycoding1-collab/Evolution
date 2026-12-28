"""python3 sound.py out.wav  -- fully synthesised score + effects, locked to the film timeline"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, timeline as TL
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000; F0=155; E0=F0+738; T0=E0+136; END=T0+84; DUR=END/24+1.2; N=int(DUR*SR); rng=np.random.default_rng(12)
ft=lambda T:(F0+T*TL.FPS)/24          # flight time -> film seconds
fr=lambda f:f/24
dry=np.zeros((N,2)); wet=np.zeros((N,2))
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[max(15,lo)/(SR/2),min(.98,hi/(SR/2))],'band',output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,min(.98,f/(SR/2)),'low',output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f/(SR/2),'high',output='sos'),x)
nz=lambda d:rng.normal(0,1,int(d*SR)); tt=lambda d:np.arange(int(d*SR))/SR
def put(x,t,g=1.0,pan=0.0,rev=.2):
    i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    x=x[:max(0,N-i)]; 
    if not len(x): return
    p=np.broadcast_to(np.asarray(pan,float),(len(x),)) if np.ndim(pan)==0 else np.interp(np.linspace(0,1,len(x)),np.linspace(0,1,len(pan)),pan); L=np.cos((p+1)*np.pi/4); R=np.sin((p+1)*np.pi/4); s=np.stack([x*L,x*R],1)*g; dry[i:i+len(x)]+=s; wet[i:i+len(x)]+=s*rev
def env(d,a=.01,r=.1,c=1.0): t=tt(d); return np.clip(t/max(a,1e-4),0,1)**c*np.clip((d-t)/max(r,1e-4),0,1)
def sweepnoise(d,f0,f1,q=.6,shape=None):
    """noise through a gliding band, in overlapping blocks"""
    n=int(d*SR); x=rng.normal(0,1,n); o=np.zeros(n); B=2048; w=np.hanning(B*2)
    for i in range(-B,n,B):
        u=np.clip((i+B)/n,0,1); f=f0*(f1/f0)**u; a,b=max(0,i),min(n,i+2*B); 
        if b-a<64: continue
        o[a:b]+=bp(x[a:b],f*(1-q/2),f*(1+q),1)*w[a-i:b-i]
    return o if shape is None else o*np.interp(np.linspace(0,1,n),np.linspace(0,1,len(shape)),shape)
hz=lambda m:440*2**((m-69)/12)
# ------------------------------------------------------------- instruments
def drum(f=62,d=1.1,click=.5,drop=1.6): t=tt(d); ph=2*np.pi*np.cumsum(f*(1+drop*np.exp(-t*34)))/SR; return np.tanh(1.7*(np.sin(ph)*np.exp(-t*4.6)+.35*np.sin(ph*1.51)*np.exp(-t*9)+click*bp(nz(d),300,2600)*np.exp(-t*60)))
def boom(d=3.0,f=38): t=tt(d); ph=2*np.pi*np.cumsum(f*(1+2.2*np.exp(-t*9)))/SR; return np.tanh(2.2*np.sin(ph)*np.exp(-t*1.5))+.8*lp(nz(d),420)*np.exp(-t*2.6)*4
def metal(d=2.2,b=310): t=tt(d); return sum(a*np.sin(2*np.pi*b*r*t+rng.uniform(0,6))*np.exp(-t*k) for r,a,k in((1,.6,2.0),(2.76,.5,3.2),(5.4,.35,5),(8.93,.22,8),(1.51,.4,2.6),(11.3,.12,12)))
def strings(m,d,a=.6,r=.8,br=1500,vib=5.2):
    t=tt(d); o=np.zeros(len(t))
    for dt in(-.08,-.03,.02,.07): f=hz(m+dt)*(1+.0025*np.sin(2*np.pi*vib*t+rng.uniform(0,6))); ph=np.cumsum(f)/SR+rng.random(); o+=2*(ph%1)-1
    return lp(o,br,3)*env(d,a,r)*.25
def brass(m,d,a=.09,r=.35):
    t=tt(d); f=hz(m)*(1-.012*np.exp(-t*22)); ph=2*np.pi*np.cumsum(f)/SR; b=1.0*np.clip(t/a,0,1)*(.65+.35*np.exp(-t*2)); return np.sum([np.sin(ph*k)*np.exp(-k*.42/np.maximum(b,.05)*.55)*b for k in range(1,14)],0)*env(d,a,r)*.8
def choir(m,d,a=1.2,r=1.6):
    t=tt(d); o=np.zeros(len(t))
    for dt in(-.10,-.04,.03,.09): f=hz(m+dt)*(1+.005*np.sin(2*np.pi*(4.6+rng.random())*t+rng.uniform(0,6))); o+=2*((np.cumsum(f)/SR+rng.random())%1)-1
    return (bp(o,560,900,1)+.7*bp(o,1000,1350,1)+.22*bp(o,2500,3100,1)+.25*lp(o,350))*env(d,a,r)*.55
def flute(m,d): t=tt(d); f=hz(m)*(1+.006*np.sin(2*np.pi*5*t)*np.clip(t*1.6-.3,0,1)-.03*np.exp(-t*18)); ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+.22*np.sin(2*ph)+.10*np.sin(3*ph)+.22*bp(nz(d),hz(m)*.8,hz(m)*3))*env(d,.07,.28)*.6
def pluck(m,d=.5,c=3200): t=tt(d); s=2*((hz(m)*t)%1)-1+.6*(2*((hz(m)*1.006*t)%1)-1); return (lp(s,c)*np.exp(-t*9)+lp(s,c*.3)*np.exp(-t*4)*.5)*env(d,.003,.05)
def piano(m,d=5): t=tt(d); f=hz(m); return sum(np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(.7+.55*k))/k**1.25 for k in range(1,10))*env(d,.003,.4)
# ============================================================= opening: savanna, breath, throw
o_end=ft(0); t=tt(o_end+4.2); wind=bp(nz(len(t)/SR),160,780,1)*(.55+.45*np.sin(t*.9)*np.sin(t*.37+1)); put(wind*env(len(t)/SR,1.6,3),0,.20,0,.1); put(bp(nz(len(t)/SR),2600,7000,1)*(.5+.5*np.sin(t*1.3))*env(len(t)/SR,1.6,3),0,.018,.4,.1)
cr=np.zeros(int(6.4*SR)); tc=np.arange(len(cr))/SR; cr=np.sin(2*np.pi*4350*tc)*(np.sin(2*np.pi*31*tc)>.2)*(np.sin(2*np.pi*1.35*tc)>.1)+.7*np.sin(2*np.pi*5120*tc)*(np.sin(2*np.pi*27*tc)>.3)*(np.sin(2*np.pi*.9*tc+2)>.2); put(cr*env(6.4,1.5,1.0),0,.010,-.6,.3)
for s,m,d,g in((.55,74,.62,.17),(1.12,77,.30,.15),(1.40,76,.36,.15),(1.76,69,1.5,.17)): put(flute(m,d),s,g,-.15,.9)
tr=tt(1.7); trum=np.sin(2*np.pi*np.cumsum(300+110*np.sin(tr*2.4)+16*np.sin(tr*60))/SR); trum=np.tanh(3*(trum+.5*np.sin(2*np.pi*np.cumsum(2*(300+110*np.sin(tr*2.4)))/SR)))*env(1.7,.2,.7); put(lp(trum,1700),1.15,.028,.55,1.6)
put(strings(38,o_end+1.2,2.5,.3,420),0,.30,0,.4); put(strings(45,o_end-1.5,2.2,.3,520),1.6,.18,0,.4)
hb=60/76; k=2.35
while k<o_end-1.0: put(drum(46,.5,.05,.6),k,.42,0,.2); put(drum(42,.5,.05,.6),k+.23,.27,0,.2); k+=hb*.86
for a,b in((2.7,.55),(3.75,.45)): put(bp(nz(b),500,1900,1)*np.sin(np.linspace(0,np.pi,int(b*SR)))**1.4,a,.050,-.1,.15)   # breath
rs=fr(60+36+4); put(sweepnoise(o_end-rs,180,2600,.7,[0,.05,.2,.55,1.0]),rs,.40,0,.5); put(sum(strings(m,o_end-rs,(o_end-rs)*.95,.03,2600,7) for m in(62,63,68,69)),rs,.13,0,.6)
th=fr(60+36+32+13); put(sweepnoise(.62,320,2300,.9,[0,.2,1,.35,0]),th,.95,[-.7,.5],.35); g=tt(.42); put(lp(np.tanh(3*(2*((np.cumsum(125+70*np.sin(g*7))/SR)%1)-1)),900)*env(.42,.04,.2),th-.02,.13,-.3,.4)
# ============================================================= flight: endless air rush (breathes with camera distance), hits on every morph
fl=ft(27.6)-ft(0); n=int(fl*SR); T=np.linspace(0,27.6,n); base=bp(nz(fl+.01)[:n],240,1300,1); hi=bp(nz(fl+.01)[:n],1300,5200,1); d=np.interp(T,[c[0] for c in TL.CAM],[c[3] for c in TL.CAM]); mod=(5.2/d)**1.3*(.75+.25*np.sin(T*2.1)); spin=1+.35*np.sin(2*np.pi*np.cumsum(np.where(T<2.4,3.2,np.where((T>13)&(T<16.3),24,.4)))/SR)
rush=(base*.8+hi*.28)*mod*spin*np.clip(T/.15,0,1)*np.clip((27.6-T)/1.1,0,1); put(rush,ft(0),.145,.25*np.sin(np.linspace(0,30,200)),.12); put(boom(2.4,44),ft(0)-.02,.60,0,.5)
for i,((a,b),(t0,t1)) in enumerate(TL.MORPH.items()):
    x0,x1=ft(t0),ft(t1); mid=x0+(x1-x0)*.42; cool=i==8; put(sweepnoise(x1-x0+.25,500 if not cool else 900,5200,.8,[0,.35,1,.6,0]),x0-.05,.34,[.5,-.6],.4); ck=nz(x1-x0)*(rng.random(int((x1-x0)*SR))>.9965)*6; put(hp(ck,2200)*env(x1-x0,.1,.4),x0,.30,-.2,.3)
    put(boom(2.6,40+i),mid,.62,0,.45); put(metal(2.4,[410,230,330,150,260,180,215,120,140,520][i]),mid,.16 if i else .10,.1,.8); put(sweepnoise(.8,300,3400,.6,[0,.1,.4,1]),mid-.8,.26,0,.4)
# ============================================================= score (D minor -> D major), pulse locks to the cuts
bpm=117.0; q=60/bpm; st=ft(0); en=ft(27.45); era=lambda x:next((i for i,s in enumerate(TL.SCENES) if TL.SCENES[s][0]<=x<TL.SCENES[s][1]),6); inv=lambda s:(s*24-F0)/TL.FPS
roots=[38,38,34,36,38,41,34,36]; s=st; k=0
while s<en:
    e=era(inv(s)); r=roots[(k//16)%8]; b=k%16; I=[.55,.66,.74,.80,.88,.96,1][e]
    if b in(0,6,10): put(drum(58 if b==0 else 72,1.0,.6),s,.55*I if b==0 else .36*I,-.15 if b==6 else .15,.3)
    if b in(3,8,13,14) or (e>=1 and b%2==0): put(drum(118+18*(b%3),.35,.9,.8),s,.13*I,[-.5,.5,.2][b%3],.25)
    if e>=1 and b%2==0: put(strings(r+12+(0,7,12,7,3,7,12,15)[b//2%8],q/4*1.5,.012,.09,1500+350*e),s,.27*I,-.25,.25)
    if e>=1 and b%2==1: put(strings(r+12,q/4*1.2,.01,.07,1200+300*e),s,.16*I,-.25,.25)
    if e>=2 and b==0: [put(brass(m,q*3.4),s,.15*I,.2,.45) for m in(r,r+12,r+19)]
    if e==3 and b%2==0: put(metal(.16,900+300*(b%4==0)),s,.055,.5,.3); 
    if e==3 and b%4 in(0,2): put(bp(nz(.16),500,2600)*env(.16,.006,.12),s,.16 if b%4==0 else .09,[-.6],.25)
    if e>=5: put(pluck(r+24+(0,7,12,15,19,15,12,7)[b%8],.4,3600),s,.085,.6*np.sin(k*.9),.5)
    if e>=5 and b%4==0: put(drum(48,.5,.9,3),s,.5,0,.05)
    s+=q/4; k+=1
def mel(ns,t0,f,g,p=0,rv=.7): [put(f(m,(d+.12)*u),t0+a*u,g,p,rv) for u in(q,) for a,d,m in ns]
hero=[(0,1.5,62),(1.5,.5,65),(2,.75,64),(2.75,.25,62),(3,1,57),(4,1.5,65),(5.5,.5,69),(6,2,67)]
mel(hero,ft(6.35),lambda m,d:strings(m+12,d,.10,.25,2600),.20,.1); mel(hero,ft(10.2),lambda m,d:brass(m,d,.07,.2),.17,.2)
cl=[(0,1.5,74),(1.5,.5,77),(2,1,76),(3,1,72),(4,1.5,77),(5.5,.5,81),(6,1,79),(7,1.6,82),(8.6,1.8,81)]; mel(cl,ft(17.2),lambda m,d:strings(m,d,.12,.3,3800)+.8*brass(m-12,d,.08,.25),.27,.0); [put(choir(m,ft(23.2)-ft(17)),ft(17),.10,p,.6) for m,p in((62,-.4),(69,.4),(65,0))]
mel(hero,ft(23.7),lambda m,d:pluck(m+12,d,5000)+strings(m+12,d,.05,.2,4200),.17,0)
# ============================================================= era effects
for x in(1.25,4.05,4.6): put(hp(nz(1.0)*(rng.random(SR)>.993)*4,700)*env(1,.3,.4)+.25*bp(nz(1.0),90,420)*env(1,.4,.5),ft(x)-.4,.17,[.4,-.7],.2)
for i in range(34): x=6.2+rng.random()*3.4; put(sweepnoise(.45,2600+rng.random()*1500,900,.35,[0,.7,1,.2,0]),ft(x),.055+.05*rng.random(),[rng.uniform(-1,1),rng.uniform(-1,1)],.3)
put(bp(nz(ft(9.9)-ft(6.1)),220,900,1)*env(ft(9.9)-ft(6.1),.7,.7)*(1+.4*np.sin(tt(ft(9.9)-ft(6.1))*5)),ft(6.1),.040,.3,1.2); [put(metal(.5,1500+rng.random()*1400),ft(6.5+rng.random()*3),.014,rng.uniform(-1,1),.9) for _ in range(26)]
for a in(6.9,8.4): h=tt(1.3); f=np.where(h<.35,147,196); ph=2*np.pi*np.cumsum(f)/SR; put(np.sum([np.sin(ph*k)/k**.8 for k in range(1,9)],0)*env(1.3,.05,.4),ft(a),.035,.6,1.8)
sd=ft(12.9)-ft(9.7); w=tt(sd); put(bp(nz(sd+.01)[:len(w)],120,2400,1)*(.5+.5*np.sin(w*2.1)**2)*env(sd,.6,.7),ft(9.7),.13,.3*np.sin(np.linspace(0,8,40)),.3)
for i in range(16): x=9.5+i*.23; put(boom(1.7,46+rng.random()*18),ft(x),.24+.12*rng.random(),rng.uniform(-.8,.8),.8)
for i in range(5): c=tt(.6); put(np.sin(2*np.pi*np.cumsum(240+60*np.sin(c*rng.uniform(20,34)))/SR)*bp(nz(.6),180,900)*env(.6,.15,.3),ft(10+i*.5),.05,rng.uniform(-.8,.8),.8)
wh=tt(1.7); put(sum(np.sin(2*np.pi*f*(1-.03*np.exp(-wh*5))*wh+rng.random()) for f in(370,466,554,698))*env(1.7,.12,.5)+.8*bp(nz(1.7),700,3200)*env(1.7,.1,.6),ft(13.35),.050,[-.7,.3],1.3)
x=ft(12.9); 
while x<ft(16.3): put(bp(nz(.22),180,1500)*env(.22,.012,.19),x,.27,-.3,.35); put(metal(.10,620),x+.06,.03,-.2,.2); x+=q/2
pd=ft(20.6)-ft(16.7); p=tt(pd); f=92+7*np.sin(p*1.6)+10*np.clip(p-pd+.8,0,1); ph=np.cumsum(f)/SR; eng=(2*(ph%1)-1)+.8*(2*((ph*.5)%1)-1)+.4*np.sign(np.sin(2*np.pi*ph*2)); put(lp(np.tanh(eng*1.4)*(1+.35*np.sin(2*np.pi*ph*.25)),1300)*env(pd,.5,.6),ft(16.7),.105,[-.3,.3,-.2],.25)
for i,x in enumerate((17.0,17.9,18.8)): p=tt(1.5); f=148-34/(1+np.exp(-(p-.75)*8)); put(lp(2*((np.cumsum(f)/SR)%1)-1,1500)*np.exp(-((p-.75)/.42)**2),ft(x),.10,[1,-1] if i%2 else [-1,1],.4)
def roar(a,b,g,lo=50,hi=1400,crk=.6): d=ft(b)-ft(a); m=int(d*SR); r=np.tanh(1.8*(lp(nz(d+.01)[:m],180)*5+bp(nz(d+.01)[:m],lo,hi,1)*1.3))+crk*hp(nz(d+.01)[:m]*(rng.random(m)>.994)*2.4,900); put(r*env(d,.25,.5),ft(a),g,0,.3)
roar(20.7,23.3,.26); roar(23.7,27.2,.15,120,3600,.2); j=tt(ft(27.2)-ft(23.7)); put(np.sin(2*np.pi*np.cumsum(2300+260*np.sin(j*1.4))/SR)*env(len(j)/SR,.6,.6),ft(23.7),.016,.1,.5); put(boom(2.6,52),ft(24.35),.6,0,.6)
for x in(24.6,25.3,26.2): put(sweepnoise(.55,900,2600,.4,[0,1,0]),ft(x),.13,[1,-1],.3)
roar(27.3,28.6,.30,40,900,.3); 
# ============================================================= space: the air goes, the choir stays
a,b=ft(27.9),ft(35.9); d=b-a; [put(choir(m,d,1.6,.5),a,g,p,.9) for m,g,p in((50,.17,0),(57,.14,-.4),(62,.15,.4),(66,.12,-.2),(69,.10,.2),(74,.08,0))]; put(lp(nz(d),95)*env(d,.8,.6)*4,a,.16,0,.1); put(strings(26,d,1.2,.4,240),a,.55,0,.2)
for i,(m,dl) in enumerate(((86,0),(81,.5),(78,1.0),(74,1.5),(81,2.0),(86,2.5),(90,3.0),(88,3.5),(86,4.2),(93,5.0))): put(piano(m,3.2),a+.7+dl*1.03,.075,.5*(-1)**i,1.3)
for x,f in((28.7,2525),(33.4,2475)): c=tt(.25); put(np.sin(2*np.pi*f*c)*env(.25,.005,.005),ft(x),.035,.3,.4)
vo=sum(np.sin(2*np.pi*k*(118+14*np.sin(tt(1.6)*5))*tt(1.6)) for k in range(1,14)); put(bp(vo*(np.abs(np.sin(tt(1.6)*11+np.sin(tt(1.6)*5)*2))**1.5),550,2300)*env(1.6,.02,.05)+bp(nz(1.6),800,2400)*.8,ft(28.85),.012,.3,.3)
put(boom(1.8,60),ft(29.92),.42,0,.7); put(metal(1.8,190),ft(29.92),.13,0,.9); hd=ft(34.9)-ft(32.0); h=tt(hd); put((np.sin(2*np.pi*55*h)+.6*np.sin(2*np.pi*82.4*h)+.35*np.sin(2*np.pi*110.6*h))*(1+.3*np.sin(h*9))*env(hd,.6,.4),ft(32.0),.15,0,.3)
wu=ft(35.92)-ft(34.5); w=tt(wu); put(np.sin(2*np.pi*np.cumsum(70*(26**(w/wu)**1.7))/SR)*env(wu,.5,.01)**1.5,ft(34.5),.15,0,.5); put(sweepnoise(wu,260,6500,.8,[0,.1,.35,1]),ft(34.5),.50,0,.4); put(boom(4.6,34),ft(35.9),1.0,0,.9); put(metal(4,95),ft(35.9),.22,0,1.2)
# ============================================================= another world: same wind, same heartbeat, same throw
e0=fr(E0); d=fr(136); t=tt(d+2); put(bp(nz(d+2),90,420,1)*(.6+.4*np.sin(t*.8))*env(d+2,1.4,1.8),e0+.3,.24,0,.4); [put(choir(m,d-.4,1.5,.4),e0+.5,g,p,.9) for m,g,p in((50,.10,0),(57,.08,-.3),(62,.07,.3))]
for a in(1.0,2.35,3.65): put(bp(nz(.55),420,1500,1)*np.sin(np.linspace(0,np.pi,int(.55*SR)))**1.3,e0+a,.075,0,.05); put(bp(nz(.6),300,900,1)*np.sin(np.linspace(0,np.pi,int(.6*SR)))**1.3,e0+a+.62,.055,0,.05)
for s,m,dd,g in((.9,74,.62,.17),(1.47,77,.30,.15),(1.75,76,.36,.15),(2.11,69,1.5,.17)): put(flute(m,dd),e0+s,g,.1,1.2)
k=e0+1.6
while k<e0+4.2: put(drum(46,.5,.05,.6),k,.42,0,.3); put(drum(42,.5,.05,.6),k+.23,.27,0,.3); k+=hb*.86
rl=fr(E0+112); put(sweepnoise(rl-e0-2.6,180,2400,.7,[0,.05,.25,.7,1]),e0+2.6,.32,0,.5); put(sum(strings(m,rl-e0-2.4,2.0,.05,2400,7) for m in(62,69,74,78)),e0+2.4,.11,0,.7); put(sweepnoise(.80,300,2100,.9,[0,.2,1,.6,.8]),rl-.18,.95,[-.6,.1],.35)
# cut to black: silence, then one chord
tb=fr(T0)-.30; cut=int(tb*SR); fade=np.ones(N); fade[cut:]=0; fade[cut-900:cut]=np.linspace(1,0,900); dry*=fade[:,None]; wet*=np.minimum(1,fade+.35)[:,None]
tt0=fr(T0)+.38; put(boom(3.4,37),tt0,.85,0,.8); [put(piano(m,4.6),tt0+dl,g,p,1.0) for m,dl,g,p in((38,0,.42,0),(50,0,.32,-.1),(57,.01,.24,.1),(62,.02,.24,-.2),(66,.03,.22,.2),(74,.9,.15,.3),(78,1.35,.12,-.3),(81,1.8,.10,.2))]; [put(choir(m,3.0,.8,1.8),tt0,.06,p,1.0) for m,p in((62,-.3),(66,.3),(69,0))]
# ============================================================= space + master
ir_t=tt(3.4); IR=np.stack([hp(lp(nz(3.4),6200),160)*np.exp(-ir_t*2.0)*np.clip(ir_t/.012,0,1) for _ in(0,1)],1); IR/=np.sqrt((IR**2).sum(0)); W=np.stack([fftconvolve(wet[:,c],IR[:,c])[:N] for c in(0,1)],1)
mix=dry+W*.55; mix=np.stack([hp(mix[:,c],24) for c in(0,1)],1)
e=np.sqrt(sosfilt(butter(1,6/(SR/2),'low',output='sos'),(mix**2).mean(1)).clip(1e-9)); ref=np.percentile(e,88); g=np.minimum(1,(ref/np.maximum(e,1e-6)))**.45; mix*=g[:,None]; mix/=np.percentile(np.abs(mix),99.7); mix=np.tanh(mix*.80)/np.tanh(1.25); mix*=.93/np.abs(mix).max(); f=int(.9*SR); mix[-f:]*=np.linspace(1,0,f)[:,None]**1.5
wavfile.write(sys.argv[1],SR,(mix*32767).astype(np.int16)); print('dur',DUR,'rms',[round(float(np.sqrt((mix[int(a*SR):int((a+4)*SR)]**2).mean())),3) for a in range(0,int(DUR)-4,4)])
