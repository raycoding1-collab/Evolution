"""Global timeline (seconds after the rock leaves the hand)."""
import math
FPS=20.5   # frames per timeline second (film plays at 24 fps, so ~1.17x brisk)
XF=0.75
ORDER=['rock','spear','arrow','ball','bullet','ww2','v2','jet','moon','ship']
MORPH={('rock','spear'):(2.0,3.3),('spear','arrow'):(5.5,6.7),('arrow','ball'):(9.2,10.3),('ball','bullet'):(12.0,13.1),('bullet','ww2'):(16.0,17.3),
       ('ww2','v2'):(19.9,21.1),('v2','jet'):(22.8,24.0),('jet','moon'):(26.8,28.0),('moon','ship'):(31.0,32.4)}
COOL={('jet','moon'):False,('moon','ship'):True}
SCENES={'savanna':(0,6.2),'medieval':(6.2,9.8),'sea':(9.8,12.6),'industry':(12.6,16.6),'clouds':(16.6,23.4),'city':(23.4,27.4),'orbit':(27.4,36.0)}
def frames(sc):
    a,b=SCENES[sc]; first=sc=='savanna'; last=sc=='orbit'
    return int(round((a-(0 if first else XF/2))*FPS)), int(round((b+(0 if last else XF/2))*FPS))
S=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
# T, azimuth, elevation, distance, look-x, roll, lens
CAM=[(-.2,-24,12,3.6,0,0,35),(1.0,-52,9,4.0,0,2,35),(2.4,-80,5,4.7,.1,0,35),(4.0,-128,11,5.6,.35,-3,33),(5.8,-86,4,5.0,.3,0,35),(7.7,-30,8,4.7,.55,4,35),
 (9.6,-72,7,4.5,.1,0,36),(11.1,-118,13,4.3,.2,-3,34),(12.5,-82,3,3.9,0,0,36),(14.2,-50,6,3.7,.15,3,37),(15.7,-112,7,4.3,.1,-2,36),(17.2,-78,9,5.7,0,0,35),
 (19.0,-38,15,6.4,.2,-4,35),(20.6,-86,3,6.2,.1,0,35),(22.0,-140,-3,6.6,.3,4,33),(23.6,-98,7,6.7,.1,0,35),(25.4,-34,19,6.9,.2,-5,34),(27.2,-76,12,7.0,.1,0,35),
 (29.4,-132,15,8.4,.0,3,32),(31.6,-92,8,7.6,.1,0,34),(33.6,-40,15,7.6,.1,-4,34),(35.0,-120,15,7.8,.1,0,32),(35.9,-164,11,8.6,.6,0,28),(36.4,-172,9,9.2,1,0,24)]
def cam(T):
    k=CAM; i=max(1,min(len(k)-3,next((j for j in range(len(k)-1) if k[j+1][0]>T),len(k)-2))) if T>k[1][0] else 0
    i=min(max(i,0),len(k)-2); p0,p1,p2,p3=k[max(i-1,0)],k[i],k[i+1],k[min(i+2,len(k)-1)]
    h=p2[0]-p1[0]; u=min(1,max(0,(T-p1[0])/h)); out=[]
    for c in range(1,7):
        def tan(a,b,d):  # monotone-ish tangents
            s1=(b[c]-a[c])/max(1e-6,b[0]-a[0]); s2=(d[c]-b[c])/max(1e-6,d[0]-b[0])
            return 0.0 if s1*s2<=0 else 2*s1*s2/(s1+s2)
        m1=tan(p0,p1,p2)*h; m2=tan(p1,p2,p3)*h
        out.append((2*u**3-3*u*u+1)*p1[c]+(u**3-2*u*u+u)*m1+(-2*u**3+3*u*u)*p2[c]+(u**3-u*u)*m2)
    # hug the horizon: lower, wider, tilted up (eased off once we reach orbit)
    k=1-S(27.0,29.5,T); out[1]=out[1]*(1-.62*k)-1.2*k; out[5]*=.84
    return out
TILT=lambda T: 3.0-1.6*S(27.0,29.5,T)
def hero_rot(T):
    """(rx,ry,rz) radians, continuous across every scene"""
    w=1-S(.7,2.15,T); tp=2*math.pi
    rx=w*T*2.1; ry=w*T*3.3; rz=w*.8
    rx+=tp*1*S(3.0,5.6,T)*.0+tp*1*S(6.6,9.3,T); ry+=-tp*1.5*0; ry+=tp*2*S(10.2,12.1,T)
    rx+=tp*7*(lambda u:u*u*(3-2*u))(min(1,max(0,(T-12.9)/3.3)))
    rx+=.55*math.sin((T-17.0)*1.6)*S(17.1,17.9,T)*(1-S(19.4,20.4,T))
    rx+=tp*.5*S(20.8,23.2,T)
    rx+=tp*.5*S(23.2,24.2,T)*1.0+(-.75*math.sin((T-24.0)*1.7))*S(24.0,24.8,T)*(1-S(26.3,27.1,T))
    rx+=tp*.25*S(28.0,31.0,T)+(tp*.75)*S(31.0,32.3,T)+(-.4*math.sin((T-32.4)*1.5))*S(32.4,33.2,T)*(1-S(34.6,35.4,T))
    return rx,ry,rz
def hero_state(T):
    """list of (name,mode,p)"""
    for (a,b),(t0,t1) in MORPH.items():
        if t0<=T<t1: p=(T-t0)/(t1-t0); return [(a,'out',p),(b,'in',p)]
    cur='rock'
    for (a,b),(t0,t1) in MORPH.items():
        if T>=t1: cur=b
    return [(cur,'main',0)]
def level(name,T):
    """how switched-on an engine is"""
    i=ORDER.index(name); a=MORPH[(ORDER[i-1],name)]; b=MORPH.get((name,ORDER[i+1])) if i+1<len(ORDER) else None
    v=S(a[0]+.75*(a[1]-a[0]),a[1]+.25,T); 
    return v*(1-S(b[0]-.05,b[0]+.3*(b[1]-b[0]),T)) if b else v
