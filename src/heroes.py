"""The eleven projectiles + physically-reshaping morph between consecutive ones."""
from lib import *; import scans as SC

# ---------- shared material recipes
def m_steel(col=(0.55,0.56,0.58),rough=0.3,scr=1.0,scale=6):
    def fn(n):
        p=n.obj(); a=n.noise(n.scale(p,(scale*.4,scale*9,scale*9)),3,6,.6); b=n.noise(p,scale*1.7,8,.65)
        r=n.math('ADD',n.math('MULTIPLY',a,0.22*scr),n.math('MULTIPLY_ADD',b,0.35,rough-.25),clamp=True)
        c=n.mix(n.rng(b,.45,.75),col,tuple(x*.55 for x in col))
        return n.bsdf(c,r,1.0,n.bump(a,0.08*scr,.01))
    return fn

def m_wood(n):
    p=n.obj(); g=n.noise(n.scale(p,(1.1,26,26)),2.2,8,.62,.6); k=n.noise(p,2.4,4)
    c=n.ramp(g,[(.25,(.045,.022,.010)),(.5,(.17,.085,.036)),(.75,(.33,.19,.088))])
    return n.bsdf(n.mix(n.rng(k,.4,.8),c,(.08,.04,.018)),n.math('MULTIPLY_ADD',g,.35,.42),0,n.bump(g,.45,.012))

def m_leather(n):
    p=n.obj(); g=n.noise(p,38,8,.7); v=n.noise(n.scale(p,(60,6,6)),2,4)
    return n.bsdf(n.ramp(g,[(.3,(.045,.017,.008)),(.7,(.20,.09,.04))]),.72,0,n.bump(n.math('ADD',g,v),.8,.02))

def m_rock(n):
    p=n.obj(); a=n.noise(p,2.6,12,.66); b=n.noise(p,17,10,.72); v=n('ShaderNodeTexVoronoi',Vector=p,Scale=34.0).outputs['Distance']
    c=n.ramp(a,[(.28,(.055,.045,.038)),(.48,(.21,.175,.14)),(.66,(.40,.34,.27)),(.8,(.52,.45,.36))])
    c=n.mix(n.rng(b,.52,.72),c,(.09,.075,.062)); c=n.mix(n.rng(n.noise(p,60,3),.62,.72),c,(.62,.58,.5))
    c=n.mix(n.rng(n.noise(p,1.3,5),.55,.7),c,(.30,.15,.07))
    h=n.math('ADD',n.math('MULTIPLY',b,1.0),n.math('MULTIPLY_ADD',v,.35,n.math('MULTIPLY',a,1.4)))
    return n.bsdf(c,n.math('MULTIPLY_ADD',b,-.35,.95),0,n.bump(h,.85,.05))

def m_flint(n):
    p=n.obj(); v=n('ShaderNodeTexVoronoi',dict(feature='SMOOTH_F1'),Vector=n.vmath('ADD',n.scale(p,(5,9,9)),n.scale(n.noise(p,6,4,out='Color'),(.7,.7,.7))),Scale=1.6,Smoothness=.18).outputs['Distance']
    w=n.math('SINE',n.math('MULTIPLY',v,60.0)); b=n.noise(p,7,8)
    c=n.ramp(b,[(.3,(.022,.020,.021)),(.55,(.075,.066,.06)),(.8,(.23,.2,.17))])
    return n.bsdf(c,n.math('MULTIPLY_ADD',b,.3,.12),0,n.bump(n.math('MULTIPLY_ADD',w,.02,v),1.0,.10),Coat_Weight=.4,Coat_Roughness=.15)

def m_feather(n):
    s=n.sep(n.obj()); q=n.math('SINE',n.math('MULTIPLY',n.math('ADD',s[0],n.math('MULTIPLY',n.vmath('LENGTH',n.scale(n.obj(),(0,1,1))),1.3)),420.0))
    c=n.mix(n.rng(n.noise(n.obj(),9,5),.4,.6),(.55,.50,.43),(.12,.085,.06))
    d=n.bsdf(c,.8,0,n.bump(q,.6,.01)); t=n('ShaderNodeBsdfTranslucent',Color=c).outputs[0]; return n.mixs(.45,d,t)

def m_iron(n):
    p=n.obj(); a=n.noise(p,5,10,.7); b=n.noise(p,28,8,.7); v=n('ShaderNodeTexVoronoi',Vector=p,Scale=16.0).outputs['Distance']; pit=n.rng(v,.0,.28)
    c=n.mix(n.rng(a,.45,.68),(.14,.135,.13),(.17,.062,.022)); m=n.rng(a,.68,.45)
    return n.bsdf(c,n.math('MULTIPLY_ADD',b,.45,.26),m,n.bump(n.math('MULTIPLY_ADD',pit,.9,n.math('MULTIPLY',b,.7)),.75,.035))

def m_copper(n):
    p=n.obj(); a=n.noise(n.scale(p,(3,40,40)),2,6); b=n.noise(p,7,8,.65)
    c=n.mix(n.rng(b,.45,.75),(.95,.50,.27),(.55,.24,.12))
    return n.bsdf(c,n.math('ADD',n.math('MULTIPLY',a,.18),n.math('MULTIPLY',b,.28)),1.0,n.bump(a,.12,.01))

def panel(n,p,sx,sy,offs=.5,w=.012):
    """panel seam mask in cylindrical coords (x, theta)"""
    s=n.sep(p); th=n.math('ARCTAN2',s[2],s[1]); v=n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',s[0],sx),_1=n.math('MULTIPLY',th,sy)).outputs[0]
    b=n('ShaderNodeTexBrick',dict(offset=offs),Vector=v,Color1=(0,0,0,1),Color2=(1,1,1,1),Mortar=(.5,.5,.5,1),Scale=1.0,Mortar_Size=w*.35,Mortar_Smooth=.3,Bias=0.0,Brick_Width=1.0,Row_Height=.5)
    return b.outputs['Fac'],n.sep(b.outputs['Color'])[0]

def m_paint(col,rough=.38,metal=.0,sx=3,sy=1.3,wear=.5,var=.12,extra=None):
    def fn(n):
        p=n.obj(); f,r=panel(n,p,sx,sy); a=n.noise(p,3,9,.68); st=n.noise(n.scale(p,(.8,9,9)),3,7,.65)
        c=col(n) if callable(col) else n.mix(0.0,col,col)
        s=n.sep(p); th=n.math('ARCTAN2',s[2],s[1]); bw=n('ShaderNodeTexBrick',dict(offset=.5),Vector=n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',s[0],sx),_1=n.math('MULTIPLY',th,sy)).outputs[0],Scale=1.0,Mortar_Size=.050,Mortar_Smooth=0.0,Brick_Width=1.0,Row_Height=.5).outputs['Fac']
        riv=n.math('MULTIPLY',n.math('MULTIPLY',bw,n.math('SUBTRACT',1.0,f)),n.rng(n.math('MULTIPLY',n.math('COSINE',n.math('MULTIPLY',s[0],2*math.pi*22)),n.math('COSINE',n.math('MULTIPLY',th,math.pi*2*6))),.72,.88)); wav=n.noise(n.scale(p,(2.2,3,3)),2.0,2,.4); sm=SC.tx(n,'blue_metal_plate','r',n.scale(p,(.9,.9,.9)))
        c=n.mix(n.math('MULTIPLY',r,var),c,(0,0,0)); c=n.mix(n.math('MULTIPLY',n.rng(st,.48,.75),.55*wear),c,(.03,.026,.022))
        chip=n.math('MULTIPLY',n.rng(n.noise(p,22,8,.75),.66,.70),wear); c=n.mix(chip,c,(.5,.5,.5)); c=n.mix(n.math('MULTIPLY',f,.5),c,(.03,.03,.03))
        if extra: c=extra(n,c)
        c=n.mix(n.math('MULTIPLY',riv,.30),c,(.05,.05,.05)); ro=n.math('ADD',n.math('MULTIPLY_ADD',sm,.30,-.12),n.math('ADD',n.math('MULTIPLY',st,.22),n.math('MULTIPLY_ADD',r,.10,rough-.12)),clamp=True)
        return n.bsdf(c,ro,n.math('MAXIMUM',chip,metal),n.bump(n.math('ADD',n.math('MULTIPLY_ADD',riv,.35,n.math('MULTIPLY',f,-1.0)),n.math('MULTIPLY',wav,.55)),.6,.012),Coat_Weight=.15,Coat_Roughness=.2)
    return fn

m_glass=lambda n: n.bsdf((.012,.017,.022),.04,0,Coat_Weight=1.0,Coat_Roughness=.02)
m_dark=lambda n: n.bsdf((.02,.02,.022),.5,.4)
def m_glow(col,st): return lambda n: n.emit(col,st)
def m_flame(cols,st,power=1.6,shock=0.0):
    """additive exhaust: u attr 0=nozzle..1=tip. fades by facing + length"""
    def fn(n):
        u=n.attr('fu'); lw=n('ShaderNodeLayerWeight',Blend=.35).outputs['Facing']; fc=n.math('POWER',n.math('SUBTRACT',1.0,lw),power)
        ns=n.noise(n.vmath('ADD',n.scale(n.obj(),(1.3,6,6)),n('ShaderNodeCombineXYZ',_0=n('ShaderNodeValue',dict(name='FT',label='FT')).outputs[0]).outputs[0]),2.2,6,.6)
        k=n.math('MULTIPLY',n.math('MULTIPLY',n.math('POWER',n.math('SUBTRACT',1.0,u,clamp=True),1.7),fc),n.rng(ns,.25,.75,.35,1.5))
        if shock: k=n.math('MULTIPLY',k,n.math('MULTIPLY_ADD',n.math('POWER',n.math('ABSOLUTE',n.math('COSINE',n.math('MULTIPLY',u,shock))),4.0),1.6,.4))
        return n.adds(n.transp(),n.emit(n.ramp(u,cols),n.math('MULTIPLY',k,st)))
    return fn

# ---------- builders: each returns (Geo, mats, L, profile(u))
def prof(pts):
    us=np.array([p[0] for p in pts]); rs=np.array([p[1] for p in pts]); return lambda u: np.interp(u,us,rs)
def body(pts,L,n=72,sq=None,dense=90):
    us=np.unique(np.concatenate([np.linspace(0,1,dense)]+[[p[0]] for p in pts])); P=prof(pts); return revolve((us-.5)*L,np.maximum(P(us),1e-4),n,True,sq)
def ogive(u0,r,k=12): return [(u0+(1-u0)*t, r*math.sqrt(max(0,1-t**2.0))) for t in np.linspace(0,1,k)]

def rock():
    v,f=ico(6); rng=random.Random(4); planes=[(Vector((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized(),rng.uniform(.70,.93)) for _ in range(20)]
    out=[]
    for q in v:
        d=Vector(q); r=1.0
        for a,o in planes:
            c=d.dot(a)
            if c>1e-3: r=min(r,o/c)
        r+=.09*fbm(d*1.6,5)+.030*fbm(d*6,5,.8); out.append((d.x*r*.80,d.y*r*.60,d.z*r*.56))
    g=Geo().add(out,f); L=1.5
    P=lambda u: .60*np.sqrt(np.maximum(1e-4,1-(2*np.clip(u,0,1)-1)**2))
    return g,[m_rock],L,P

def spear():
    L=4.6; g=Geo(); sh=[(0,.038),(.2,.046),(.6,.044),(.86,.036)]
    us=np.linspace(0,.875,80); g.add(*revolve((us-.5)*L,prof(sh)(us)*(1+.05*np.sin(us*55)+.03*np.sin(us*131)),20),m=0)
    # knapped flint blade
    v,f=ico(5); out=[]
    for q in v:
        t=(q[0]+1)/2; w=.185*(np.sin(np.pi*min(1,t**.62))**.8 if t<1 else 0)*(1.0-.12*t); d=Vector(q)
        ed=1+.09*fbm((q[0]*7,q[1]*3,1),4); yy=q[1]/max(1e-3,math.sqrt(max(1e-6,1-q[0]**2))); zz=q[2]/max(1e-3,math.sqrt(max(1e-6,1-q[0]**2)))
        out.append((2.3-.92+t*.92, yy*w*ed, zz*.052*(np.sin(np.pi*min(1,t**.7)))*(1+.4*fbm(d*5,4))))
    g.add(out,f,m=1)
    for i in range(9): x=1.42+i*.040; g.add(*revolve(x+np.array([-.022,-.012,0,.012,.022]),[.046,.064,.070,.064,.046],20,False),m=2)
    for s in (-1,1): g.add(*tube([(1.40-.10*k*.9,s*.05+.03*math.sin(k*1.3+s),-.05-.045*k) for k in range(7)],[.012]*7,6),m=2,app=1)
    return g,[m_wood,m_flint,m_leather],L,prof([(0,.04),(.79,.045),(.8,.07),(.85,.17),(.9,.17),(1,.002)])

def arrow():
    L=4.0; g=Geo(); us=np.linspace(0,.9,60); g.add(*revolve((us-.5)*L,np.full(60,.034),20),m=0)
    # broadhead
    h=[(1.40,.036),(1.50,.045),(1.58,.044)]; g.add(*revolve([a for a,_ in h],[b for _,b in h],20),m=1)
    def blade(M):
        o=[(2.0,0),(1.80,.085),(1.50,.165),(1.42,.215),(1.50,.10),(1.52,.03)]; v=[];f=[]; k=len(o)
        for y in(1,-1): 
            for z in (1,-1):
                b=len(v); v+=[(a,y*c,z*(.030*(1-(a-1.42)/.58)*(1-c/.24)+.001)) for a,c in o]; v+=[(a,0,z*(.034*(2.0-a)/.58+.0012)) for a,_ in o]
                f+=[(b+i,b+i+1,b+k+i+1,b+k+i) if y*z<0 else (b+i+1,b+i,b+k+i,b+k+i+1) for i in range(k-1)]
        g.add(v,f,m=1,smooth=False,M=M)
    blade(Matrix()); blade(Matrix.Rotation(math.pi/2,4,'X'))
    for k in range(3):
        nn=26; v=[];f=[]
        for i in range(nn):
            t=i/(nn-1); x=-1.88+t*.80; hh=.03+.17*(1-t)**.55*min(1,(t+.03)*9)
            for j in range(6): v.append((x-.10*(j/5),hh*j/5+.03*(j<1)*0+.03,.012*math.sin(j*1.1+t*4)))
        for i in range(nn-1):
            for j in range(5): a=i*6+j; f.append((a,a+6,a+7,a+1))
        g.add(v,f,m=2,app=1,M=Matrix.Rotation(k*2*math.pi/3+.5,4,'X'))
    for x0 in(-1.10,-1.92,1.36): 
        for i in range(5): x=x0+i*.016; g.add(*revolve(x+np.array([-.009,0,.009]),[.034,.043,.034],16,False),m=3)
    return g,[m_wood,m_steel(rough=.28),m_feather,m_leather],L,prof([(0,.05),(.5,.05),(.84,.045),(.94,.03),(1,.002)])

def ball():
    v,f=ico(6); R=.66; return Geo().add([tuple(q*R*(1+.006*fbm(q*3,4))) for q in v],f),[m_iron],2*R,lambda u: R*np.sqrt(np.maximum(1e-5,1-(2*np.clip(u,0,1)-1)**2))

def bullet():
    L=2.7; R=.44
    P=[(0,.33),(.004,.35),(.12,R),(.30,R),(.305,R*.965),(.335,R*.965),(.34,R),(.46,R)]+ogive(.46,R)[1:]
    P=[(u,r if r>0 else .02) for u,r in P]
    def sq(x,t):
        u=x/L+.5; e=smooth(.02,.10,u)*(1-smooth(.44,.52,u)); a=(t*6/(2*math.pi)+u*1.1)%1; return 1-.045*e*(smooth(.30,.36,a)-smooth(.64,.70,a))
    g=Geo().add(*body(P,L,180,sq,150)); g.add(*revolve(np.array([0,.001])-L/2-.002,[.27,.27],48),m=1)
    return g,[m_copper,m_steel((.28,.28,.3),.45)],L,prof(P)

def fighter_ww2():
    L=3.7; P=[(0,.015),(.08,.075),(.3,.17),(.5,.245),(.62,.265),(.8,.262),(.895,.225),(.90,.17),(.94,.13),(.975,.07),(1,.004)]
    sq=lambda x,t: 1+.16*abs(math.sin(t))**2*(1 if math.sin(t)<0 else .55)*smooth(-1.6,.2,x)
    g=Geo().add(*body([p for p in P if p[0]<=.895]+[(.8951,.2)],L*1.0,72,sq,80) if False else revolve((np.linspace(0,.895,80)-.5)*L,prof(P)(np.linspace(0,.895,80)),72,True,sq),m=0)
    us=np.linspace(.90,1,16); g.add(*revolve((us-.5)*L,.165*np.sqrt(np.maximum(1e-4,1-((us-.9)/.1)**2)),40),m=3)
    for s in(1,-1):
        S=[((.62-.30*(1-math.sqrt(max(0,1-t*t)))*.9, s*(.1+2.05*t), -.13+.20*t),.95*math.sqrt(max(.004,1-t**2.4)),(0,-s*.09,1)) for t in np.sin(np.linspace(0,math.pi/2,16))]
        g.add(*wing(S,.13),m=1,app=1)
        S=[((-1.28-.08*t, s*.72*t, .06),.42*math.sqrt(max(.01,1-t**2.4)),(0,0,1)) for t in np.sin(np.linspace(0,math.pi/2,9))]; g.add(*wing(S,.10),m=1,app=1)
        for q in(.62,.80): g.add(*tube([(.55,s*q,-.075),(.86,s*q,-.072)],.020,10),m=4,app=1)
        for i in range(6): g.add(*tube([(.95-.13*i,s*.262,.03),(.91-.13*i,s*.315,.02),(.84-.13*i,s*.325,.01)],.024,8),m=4,app=1)
        g.add(*box((-.05,s*.55,-.17),(.42,.20,.10)),m=1,app=1)
    S=[((-1.28-.20*t,0,.04+.66*t),.48*math.sqrt(max(.01,1-t**2.6)),(0,1,0)) for t in np.sin(np.linspace(0,math.pi/2,9))]; g.add(*wing(S,.10),m=0,app=1)
    v,f=ico(4); g.add([(q[0]*.44-.10,q[1]*.15,q[2]*.20+.22) for q in v],f,m=2,app=1)
    for x in(-.32,-.05,.14): 
        a=np.linspace(0,math.pi,14); h=math.sqrt(max(.01,1-((x+.10)/.44)**2)); g.add(*tube([(x,.152*h*math.cos(t),.22+.204*h*math.sin(t)) for t in a],.010,6),m=0,app=1)
    def camo(n):
        k=n.rng(n.noise(n.obj(),1.15,2,.4),.48,.52); c=n.mix(k,(.030,.042,.018),(.075,.045,.022)); nz=n.sep(n('ShaderNodeTexCoord').outputs['Normal'])[2]; return n.mix(n.rng(nz,-.25,-.4),c,(.22,.28,.31))
    return g,[m_paint(camo,.5,0,2.6,1.3,.6),m_paint(camo,.5,0,2.6,1.3,.45),m_glass,m_paint((.45,.03,.015),.3,0,1,1,.25),m_dark],L,prof(P)

def prop_blades(parent):
    g=Geo()
    for k in range(4):
        S=[((.05,0,.08+1.0*t),.17*(1-.55*abs(t-.45)*1.6),(math.cos(.95-.7*t),math.sin(.95-.7*t)*1,0)) for t in np.linspace(0,1,9)]
        S=[(a,c,(0,1,0)) for a,c,_ in S]; v,f=wing(S,.16,8); v=np.array(v)
        tw=(1.05-.75*np.clip((v[:,2]-.08),0,1)); y=v[:,1]; x=v[:,0]; v[:,0]=x*np.cos(tw)-y*np.sin(tw); v[:,1]=x*np.sin(tw)+y*np.cos(tw)
        g.add(v,f,M=Matrix.Rotation(k*math.pi/2,4,'X'))
    def fn(n):
        r=n.vmath('LENGTH',n.scale(n.obj(),(0,1,1))); return n.bsdf(n.mix(n.rng(r,.96,.965),(.015,.015,.016),(.75,.42,.03)),.4)
    o=g.obj('prop',[mat('prop',fn,False)],parent); o.location=(1.60,0,0); return o

def flame_cone(name,parent,x,r0,r1,l,m,yz=(0,0)):
    us=np.linspace(0,1,40); v,f=revolve(-us*l,r0+(r1-r0)*np.sin(us*math.pi*.5)**.8*(1-us**3),40,False)
    o=mesh(name,v,f,[m],parent=parent,attrs={'fu':np.repeat(us,40)}); o.location=(x,*yz); o.visible_shadow=False; return o

def v2():
    L=4.4; R=.37; P=[(0,.20),(.02,.215),(.25,.335),(.42,R)]+[(.42+.58*t,R*(1-t**1.9)+.002) for t in np.linspace(.05,1,18)]
    g=Geo().add(*body(P,L,72,None,100))
    for k in range(4):
        M=Matrix.Rotation(k*math.pi/2+math.pi/4,4,'X')
        S=[((-.95,0,.18),1.22,(0,1,0)),((-1.35,0,.42),.86,(0,1,0)),((-1.72,0,.74),.52,(0,1,0)),((-1.78,0,.80),.44,(0,1,0))]; g.add(*wing(S,.07),m=0,app=1,M=M)
        g.add(*box((-2.22,0,.23),(.12,.03,.14)),m=1,app=1,M=M)
    g.add(*revolve(np.linspace(-2.32,-2.1,12),np.linspace(.185,.10,12),40,False),m=1)
    def chk(n):
        s=n.sep(n.obj()); th=n.math('ARCTAN2',s[2],s[1]); a=n.math('SINE',n.math('MULTIPLY',th,2.0)); b=n.math('SUBTRACT',n.math('FLOORED_MODULO',n.math('MULTIPLY',s[0],.62),1.0),.5)
        q=n.rng(n.math('MULTIPLY',a,b),-.006,.006,smooth=False); return n.mix(q,(.78,.77,.73),(.022,.022,.024))
    return g,[m_paint(chk,.36,0,2.2,1.3,.35,.08),m_dark],L,prof(P)

def jet():
    L=4.8; P=[(0,.17),(.02,.19),(.2,.25),(.45,.27),(.62,.235),(.78,.165),(.9,.085),(.97,.03),(1,.003)]
    def sq(x,t):
        u=x/L+.5; e=smooth(1,.72,u); w=1+.75*e*abs(math.cos(t))**3*(1-smooth(.0,.0,u)*0); return w*(1-.18*e*abs(math.sin(t)))
    g=Geo().add(*body(P,L,96,sq,110),m=0)
    for s in(1,-1):
        g.add(*wing([((.72,s*.26,.0),2.05,(0,0,1)),((.35,s*.55,.0),1.62,(0,0,1)),((-.62,s*1.62,-.01),.50,(0,0,1)),((-.70,s*1.68,-.01),.36,(0,0,1))],.045),m=0,app=1)
        g.add(*wing([((-1.45,s*.36,-.01),.86,(0,0,1)),((-1.95,s*.98,-.02),.36,(0,0,1))],.05),m=0,app=1)
        g.add(*wing([((-1.02,s*.30,.12),.92,(0,1,0)),((-1.62,s*.56,.86),.36,(0,1,0))],.05),m=0,app=1)
        # intakes
        xs=[.72,.60,.3,-.2]; 
        v,f=box((.22,s*.335,-.055),(1.10,.23,.27)); v=np.array(v); v[:,0]+=np.where(v[:,0]>.5,(v[:,2]+.05)*.9,0); g.add(v,f,m=0,app=1,smooth=False)
        v,f=box((.76,s*.335,-.055),(.05,.19,.22)); v=np.array(v); v[:,0]+=(v[:,2]+.05)*.9; g.add(v,f,m=2,app=1,smooth=False)
        g.add(*tube([(-.45,s*1.05,-.10),(.15,s*1.05,-.10),(.26,s*1.05,-.10)],[.034,.034,.004],10),m=1,app=1)
        g.add(*tube([(-.95,s*1.70,-.01),(-.2,s*1.70,-.01),(-.08,s*1.70,-.01)],[.030,.030,.003],10),m=1,app=1)
        g.add(*revolve(np.linspace(-2.50,-2.18,10),np.linspace(.115,.150,10),32,False),m=3,app=1,M=Matrix.Translation((0,s*.17,.0)))
    v,f=ico(4); g.add([(q[0]*.52+1.02-.05*q[2],q[1]*.125,q[2]*.17+.155) for q in v],f,m=4,app=1)
    g.add(*tube([(2.36,0,0),(2.62,0,0)],[.012,.005],8),m=3,app=1)
    grey=lambda n: n.mix(n.rng(n.noise(n.obj(),.9,2,.4),.47,.53),(.20,.225,.25),(.115,.135,.155))
    def canopy(n): return n.bsdf((.10,.055,.012),.06,.65,Coat_Weight=1.0,Coat_Roughness=.02)
    return g,[m_paint(grey,.42,.1,3.0,2.0,.30,.10),m_paint((.6,.6,.58),.4,0,1,1,.2),m_dark,m_steel((.35,.31,.28),.35),canopy],L,prof(P)

def moonrocket():
    L=5.6; R=.29
    P=[(0,.29),(.05,.30),(.06,R),(.42,R),(.421,R),(.60,R),(.635,.205),(.80,.205),(.82,.185),(.86,.125),(.895,.10),(.93,.02),(.94,.016),(.985,.016),(1,.003)]
    g=Geo().add(*body(P,L,80,None,140))
    for y,z in[(0,0),(.17,.17),(-.17,.17),(.17,-.17),(-.17,-.17)]:
        t=np.linspace(0,1,12); g.add(*revolve(-2.80-t*.24,.045+.062*np.sqrt(t),28,False),m=1,app=1,M=Matrix.Translation((0,y,z)))
    for k in range(4): g.add(*wing([((-2.35,0,.26),.46,(0,1,0)),((-2.58,0,.50),.20,(0,1,0))],.08),m=0,app=1,M=Matrix.Rotation(k*math.pi/2,4,'X'))
    for k in range(3): g.add(*tube([(2.12,.08*math.cos(k*2.1),.08*math.sin(k*2.1)),(2.44,.015*math.cos(k*2.1),.015*math.sin(k*2.1))],.007,6),m=1,app=1)
    def col(n):
        s=n.sep(n.obj()); th=n.math('ARCTAN2',s[2],s[1]); q=n.rng(n.math('SINE',n.math('MULTIPLY',th,4.0)),-.03,.03)
        def band(a,b): return n.math('MULTIPLY',n.rng(s[0],a,a+.004,smooth=False),n.rng(s[0],b,b-.004,smooth=False))
        k=n.math('MULTIPLY',n.math('ADD',n.math('ADD',band(-2.30,-1.75),band(-.85,-.50)),band(.45,.60)),q); k=n.math('MAXIMUM',k,n.math('ADD',band(-.44,-.36),band(.70,.76)),clamp=True)
        return n.mix(k,(.80,.80,.78),(.02,.02,.022))
    return g,[m_paint(col,.33,0,2.0,1.3,.12,.05),m_steel((.30,.26,.24),.35)],L,prof(P)

def starship():
    L=5.4; P=[(0,.22),(.03,.27),(.15,.33),(.3,.31),(.45,.27),(.55,.30),(.70,.29),(.85,.19),(.95,.07),(1,.004)]
    def sq(x,t):
        u=x/L+.5; c=math.cos(t); s=math.sin(t); e=smooth(1.0,.6,u); k=1+.95*e*abs(c)**4-.32*e*abs(s)**2
        st=1-.05*(math.sin(u*46)>.55)*smooth(.08,.12,u)*(1-smooth(.62,.66,u)); return k*st
    g=Geo().add(*body(P,L,160,sq,220),m=0); rng=random.Random(9)
    for s in(1,-1):
        g.add(*wing([((.35,s*.42,.0),2.3,(0,0,1)),((-.55,s*.95,-.05),1.45,(0,0,1)),((-1.55,s*1.55,-.16),.62,(0,0,1)),((-1.75,s*1.62,-.17),.35,(0,0,1))],.06),m=0,app=1)
        g.add(*wing([((-1.55,s*1.50,-.14),.7,(0,1,0)),((-2.05,s*1.62,.32),.36,(0,1,0))],.07),m=0,app=1)
        # engine nacelles
        M=Matrix.Translation((0,s*.62,.02)); xs=np.linspace(-2.72,-.55,40); u=(xs+2.72)/2.17
        g.add(*revolve(xs,.150+.035*np.sin(u*3)-.10*np.maximum(0,u-.75)/.25*1.0,48),m=0,app=1,M=M)
        for i in range(6): x=-2.35+i*.21; g.add(*revolve(x+np.array([-.035,-.02,.02,.035]),[.17,.200,.200,.17],48,False),m=1,app=1,M=M)
        g.add(*revolve([-2.74,-2.735],[.125,.125],40),m=2,app=1,M=M)
        g.add(*tube([(.9,s*.33,.045),(-.2,s*.47,.05),(-1.2,s*.52,.06)],.012,6),m=3,app=1)
    g.add(*revolve([-2.72,-2.715],[.19,.19],48),m=2)
    for i in range(170):  # greebles along spine / flanks
        x=rng.uniform(-2.4,.9); a=rng.choice([1,-1])*rng.uniform(.02,.24); r=prof(P)(x/L+.5)*.72; g.add(*box((x,a,rng.choice([1,1,-1])*r*math.sqrt(max(0,1-(a/.5)**2))),(rng.uniform(.03,.17),rng.uniform(.015,.06),rng.uniform(.02,.055))),m=rng.choice([0,1,1]),app=1,smooth=False)
    v,f=ico(4); g.add([(q[0]*.40+1.42-.12*q[2],q[1]*.15,q[2]*.075+.135) for q in v],f,m=4,app=1)
    def win(n,c): return c
    def hull(n):
        p=n.obj(); f,r=panel(n,p,5.5,3.5,.37,.02); f2,r2=panel(n,p,13,8,.6,.02); a=n.noise(p,2.5,8,.65); c=n.mix(r,(.50,.53,.58),(.38,.41,.46)); c=n.mix(n.math('MULTIPLY',n.rng(r2,.93,.95),.55),c,(.045,.05,.058)); c=n.mix(n.math('MULTIPLY',n.rng(a,.55,.8),.10),c,(.12,.12,.13))
        c=n.mix(n.math('MAXIMUM',n.math('MULTIPLY',f,.8),n.math('MULTIPLY',f2,.16)),c,(.01,.01,.012)); sh=n.bsdf(c,n.math('MULTIPLY_ADD',r2,.12,.28),.70,n.bump(n.math('MULTIPLY_ADD',r2,.05,n.math('MULTIPLY',f,-1.0)),.35,.012),Coat_Weight=.2)
        w=n.math('MULTIPLY',n.rng(n.sep(n('ShaderNodeTexWhiteNoise',Vector=n.vmath('FLOOR',n.scale(p,(34,1,34)))).outputs['Color'])[0],.86,.87),n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',n.sep(p)[2],.02)),.055,.05,smooth=False),n.math('MULTIPLY',n.rng(n.math('FLOORED_MODULO',n.math('MULTIPLY',n.sep(p)[0],34.0),1.0),.45,.5),n.rng(n.math('FLOORED_MODULO',n.math('MULTIPLY',n.sep(p)[2],34.0),1.0),.45,.5))))
        return n.adds(sh,n.emit((1,.72,.42),n.math('MULTIPLY',w,7.0)))
    return g,[hull,m_steel((.22,.23,.25),.35),m_glow((.25,.60,1.0),40.0),m_glow((.2,.65,1.0),9.0),lambda n:n.bsdf((.01,.02,.035),.03,.3,Coat_Weight=1.0,Coat_Roughness=.01)],L,prof(P)

HERO=dict(rock=rock,spear=spear,arrow=arrow,ball=ball,bullet=bullet,ww2=fighter_ww2,v2=v2,jet=jet,moon=moonrocket,ship=starship)

# ---------- morph
def clip_post(side,cool):
    """side=+1: new object, visible ahead of the front; -1: old object, visible behind it"""
    def post(n,sh):
        th=n('ShaderNodeValue',dict(name='TH',label='TH')).outputs[0]; heat=n('ShaderNodeValue',dict(name='HEAT',label='HEAT')).outputs[0]
        p=n.obj(); ns=n.math('ADD',n.math('MULTIPLY',n.noise(p,2.6,3,.5),.26),n.math('MULTIPLY',n.noise(p,13,4,.6),.10))
        k=n.math('SUBTRACT',n.math('ADD',n.attr('u'),n.math('SUBTRACT',ns,.18)),th); a=n.math('ABSOLUTE',k)
        w=.20 if side>0 else .07
        g=n.rng(a,w,0.0); core=n.rng(a,.035,0.0)
        hot=n.ramp(g,[(0,(0,0,0)),(.35,(.10,.006,0) if not cool else (0,.012,.07)),(.7,(1,.30,.03) if not cool else (.02,.25,1)),(1,(1,.66,.22) if not cool else (.45,.8,1))])
        e=n.emit(hot,n.math('MULTIPLY',heat,n.math('MULTIPLY_ADD',core,16.0,n.math('MULTIPLY',g,3.6))))
        full=n.adds(sh,e); vis=n.math('GREATER_THAN',n.math('MULTIPLY',k,float(side)),0.0)
        return n.mixs(vis,n.transp(),full)
    return post

_cache={}
class Hero:
    """One projectile, with shape keys that press it into the silhouette of its neighbours."""
    def __init__(s,name,parent,prev=None,nxt=None,cool_in=False,cool_out=False):
        s.name=name; g,ms,L,P=HERO[name](); s.L=L; V=g.V(); A=g.A()
        s.side={}; s.objs=[]
        def make(tag,other,side,cool):
            mats=[mat(f'{name}_{tag}{i}',m,False,post=clip_post(side,cool) if other else None) for i,m in enumerate(ms)]
            o=g.obj(f'{name}_{tag}',mats,parent); me=o.data
            u=np.clip(V[:,0]/L+.5,0,1); me.attributes.new('u','FLOAT','POINT').data.foreach_set('value',u.astype(np.float32))
            if other:
                _,_,L2,P2=_cache.setdefault(other,HERO[other]())
                r=np.hypot(V[:,1],V[:,2]); R=np.maximum(P(u),1e-3); q=r/R; q=np.where(A>0,np.minimum(q,.96),np.minimum(q,1.45))
                r2=q*P2(u); s2=r2/np.maximum(r,1e-6); K=np.stack([(u-.5)*L2,V[:,1]*s2,V[:,2]*s2],1)
                o.shape_key_add(name='Basis'); sk=o.shape_key_add(name='M'); sk.data.foreach_set('co',K.astype(np.float32).ravel())
            return o
        s.oin=make('in',prev,+1,cool_in) if prev else None
        s.oout=make('out',nxt,-1,cool_out) if nxt else None
        s.omain=make('main',None,0,False)
        s.objs=[o for o in(s.oin,s.oout,s.omain) if o]
    def state(s,mode,p=0.0,w=None):
        """mode main/in/out/off. p 0..1 progress of transition"""
        for o,t in((s.oin,'in'),(s.oout,'out'),(s.omain,'main')):
            if o: o.hide_render=o.hide_viewport=(t!=mode)
        o=dict(**{'in':s.oin,'out':s.oout}).get(mode)
        if o:
            e=smooth(0,1,p); v=1-e if mode=='in' else e; kb=o.data.shape_keys.key_blocks['M']; kb.value=v
            for m in o.data.materials:
                nd=m.node_tree.nodes; nd['TH'].outputs[0].default_value=1.12-1.26*p; nd['HEAT'].outputs[0].default_value=min(1,p*8,(1-p)*8)

def sparks(parent,seed=0,n=900):
    """streaking embers mesh rebuilt each frame"""
    m=mat('spark',lambda n: n.emit(n.mix(n.attr('h'),(1,.30,.03),(1,.70,.30)),n.math('MULTIPLY',n.attr('h'),26.0)),False)
    mc=mat('sparkc',lambda n: n.emit(n.mix(n.attr('h'),(.05,.25,1),(.6,.85,1)),n.math('MULTIPLY',n.attr('h'),22.0)),False)
    me=bpy.data.meshes.new('sparks'); me.materials.append(m); o=link(bpy.data.objects.new('sparks',me),parent); o.visible_shadow=False
    rng=np.random.default_rng(seed); q=dict(b=rng.random(n),th=rng.random(n)*6.283,sp=rng.uniform(2.5,9,n),lat=rng.uniform(.1,1.5,n)**1.6,life=rng.uniform(.25,.9,n),sz=rng.uniform(.002,.0065,n),h=rng.uniform(.35,1,n))
    def update(t,t0,t1,La,Lb,cool=False):
        """t seconds; transition spans t0..t1"""
        born=t0+(t1-t0)*(.02+.96*q['b']); a=t-born; k=(a>0)&(a<q['life'])
        me.clear_geometry(); o.hide_render=not k.any()
        if not k.any(): return
        a=a[k]; b=q['b'][k]; L=La+(Lb-La)*b; x0=(1.12-1.26*b-.5)*L; r=.08+q['lat'][k]*a*2.2; th=q['th'][k]+a*2; sp=q['sp'][k]
        X=x0-sp*a*(.35+a); ln=np.minimum(.022*sp*(.4+a)*2,.30); f=1-a/q['life'][k]; s=q['sz'][k]*(.4+.6*f); y=r*np.cos(th); z=r*np.sin(th)-a*a*.5
        N=len(X); dr=q['lat'][k]*2.2*ln/np.maximum(sp*(.35+2*a),.3); yf,zf=(r-dr*.5)*np.cos(th),(r-dr*.5)*np.sin(th)-a*a*.5; yb,zb=(r+dr*.5)*np.cos(th),(r+dr*.5)*np.sin(th)-a*a*.5
        P=np.stack([np.stack([X+ln*.5,yf,zf],1),np.stack([X,y+s,z],1),np.stack([X,y-s*.5,z+s*.87],1),np.stack([X,y-s*.5,z-s*.87],1),np.stack([X-ln*.5,yb,zb],1)],1).reshape(-1,3)
        F=np.array([(0,1,2),(0,2,3),(0,3,1),(4,2,1),(4,3,2),(4,1,3)])[None]+np.arange(N)[:,None,None]*5
        me.from_pydata(P.tolist(),[],F.reshape(-1,3).tolist()); me.materials.clear() if len(me.materials)>1 else None
        if not me.materials: me.materials.append(m)
        me.materials[0]=mc if cool else m
        me.attributes.new('h','FLOAT','POINT').data.foreach_set('value',np.repeat(q['h'][k]*f,5).astype(np.float32)); me.update()
    return update
