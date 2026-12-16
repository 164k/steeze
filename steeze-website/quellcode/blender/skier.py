import bpy, numpy as np, math, sys
from skimage import measure
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
V=lambda *a: np.array(a,float)
# ---------- joints (left = +x, facing -y)
J=dict(hips=V(0,0,.96),spine=V(0,0,1.08),chest=V(0,0,1.25),neck=V(0,.005,1.49),head=V(0,0,1.58),top=V(0,0,1.80),
 sh=V(.175,0,1.43),el=V(.375,0,1.23),wr=V(.555,0,1.05),hd=V(.625,0,.98),hip=V(.10,0,.94),kn=V(.14,0,.53),an=V(.165,0,.13))
MX=V(-1,1,1)
# ---------- SDF tools
def seg(P,a,b):
    ba=b-a; pa=P-a; h=np.clip((pa@ba)/(ba@ba),0,1); return np.linalg.norm(pa-h[:,None]*ba,axis=1),h
def cone(P,a,b,r1,r2,s=None):
    if s is not None: P=P*s; a=a*s; b=b*s
    d,h=seg(P,a,b); return d-(r1+(r2-r1)*h)
def ell(P,c,r):
    r=np.array(r); q=(P-c)/r; k=np.linalg.norm(q,axis=1); return (k-1)*r.min()
def box(P,c,h,rd=.01,R=None):
    q=P-c
    if R is not None: q=q@R
    q=np.abs(q)-(np.array(h)-rd); return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-rd
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def wob(P,f,s=0): # cheap smooth noise
    x,y,z=P.T*f; return (np.sin(x*1.3+1.7*np.sin(y*.9+s)+s)+np.sin(y*1.7+1.3*np.sin(z*1.1+s*2)+2*s)+np.sin(z*1.5+1.9*np.sin(x*.8-s)+s*3))/3
def ridge(x): return 1-2*np.abs(np.sin(x))**.7
MATS={}
def mat(n,c,r=.8,m=0):
    if n in MATS: return MATS[n]
    M=bpy.data.materials.new(n); M.use_nodes=True; b=M.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; MATS[n]=M; return M
def build(name,f,lo,hi,vox,tris,m,smooth=1):
    lo=np.array(lo,float);hi=np.array(hi,float); n=np.ceil((hi-lo)/vox).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*vox for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    d=np.concatenate([f(c) for c in np.array_split(g,max(1,len(g)//400000))]).reshape(n)
    v,fa,_,_=measure.marching_cubes(d,0,spacing=(vox,)*3); v=v+lo
    me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],fa[:,::-1].tolist()); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True)
    if smooth:
        s=o.modifiers.new('s','SMOOTH'); s.factor=.5; s.iterations=smooth
    if len(fa)>tris:
        s=o.modifiers.new('d','DECIMATE'); s.ratio=tris/len(fa)
    for x in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=x.name)
    # orient normals outward
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); o.select_set(False)
    print(name,len(me.vertices),len(me.polygons)); return o
OBJ={}
# ---------- pants
def seat(P,d,k=.06):
    for s in (1,-1):
        Q=P*V(s,1,1); d=smin(d,ell(Q,V(.082,.052,.800),(.111,.110,.128)),k); d=smin(d,cone(Q,V(.095,.040,.80),V(.130,.012,.60),.104,.108),k)
    return d
def pants(style):
    R=dict(baggy=(.128,.128,.150),cargo=(.124,.122,.135),slim=(.108,.100,.118))[style]
    A=dict(baggy=1.,cargo=.8,slim=.3)[style]
    zc=dict(baggy=.055,cargo=.075,slim=.095)[style]
    def leg(P,s):
        M=V(s,1,1); Q=P*M
        th=cone(Q,J['hip']+V(-.012,.0,.0),J['kn'],R[0]*.83,R[1]); sh=cone(Q,J['kn'],J['an']+V(.004,.012,-.04),R[1],R[2])
        d=smin(th,sh,.06)
        ang=np.arctan2(Q[:,1],Q[:,0]-.14); z=Q[:,2]
        stack=ridge(z*46+1.3*np.sin(ang*2+s)+.8*np.sin(ang*3+z*9))*sm(.42,.16,z)*.0105
        knee=ridge(z*30+2.2*np.sin(ang+.6*s))*np.exp(-((z-.53)/.11)**2)*.007
        diag=np.sin(z*17+ang*2.3+s)*sm(.55,.85,z)*.006
        vert=np.sin(ang*5+z*6+s)*.004
        return d-A*(stack+knee+diag+vert)-A*wob(Q,16,s)*.005
    def f(P):
        hp=ell(P*V(1,1,1),V(0,.012,.955),(.178,.138,.15)); hp=hp-A*.003*np.sin(np.arctan2(P[:,1],P[:,0])*9)
        d=np.minimum(smin(leg(P,1),hp,.07),smin(leg(P,-1),hp,.07))
        d=seat(P,d)
        d=d+.030*sm(.885,.935,P[:,2])
        for s in (1,-1): # back pockets, cargo pockets
            Q=P*V(s,1,1)
            pk=box(Q,V(.095,.13,.90),(.062,.05,.068),.012); d=np.where((pk<0)&(Q[:,1]>0),d-.006*sm(0,-.008,pk),d)
            if style=='cargo':
                pk=box(Q,V(.27,0,.62),(.09,.08,.09),.015); d=d-.022*sm(0,-.015,pk)
                fl=box(Q,V(.27,0,.70),(.09,.088,.022),.01); d=d-.008*sm(0,-.008,fl)
        d=smax(d,P[:,2]-1.075,.012)
        band=np.abs(P[:,2]-1.045)-.022; d=d-.004*sm(0,-.006,band)
        d=smax(d,zc-P[:,2]+.012*np.sin(np.arctan2(P[:,1],np.abs(P[:,0])-.165)*2),.01)
        for s in (1,-1):
            Q=P*V(s,1,1); d=smax(d,-cone(Q,V(.168,.012,.0),V(.160,.012,.26),R[2]-.026,R[2]-.036),.006)
        return d
    return f
den=mat('pants',(.12,.2,.36))
for s in ('baggy','cargo','slim'): OBJ['pants_'+s]=build('pants_'+s,pants(s),(-.36,-.24,.03),(.36,.26,1.10),.0075,9500 if s!='slim' else 6000,den)
# ---------- tops
def arm(P,s,r,fold):
    Q=P*V(s,1,1); a=cone(Q,J['sh'],J['el'],r[0],r[1]); b=cone(Q,J['el'],J['wr'],r[1],r[2]); d=smin(a,b,.05)
    ax=(J['wr']-J['sh']); L=np.linalg.norm(ax); ax=ax/L; t=((Q-J['sh'])@ax)/L
    n=Q-J['sh']-((Q-J['sh'])@ax)[:,None]*ax; ang=np.arctan2(n[:,1],n@V(.707,0,.707))
    return d,t,ang,fold
def hoodie(P):
    z=P[:,2]; ang=np.arctan2(P[:,1],P[:,0])
    s=V(1,1.30,1); t=cone(P,V(0,.014,.84),V(0,0,1.33),.254,.212,s)/1.15
    t=smin(t,cone(P,V(-.13,.0,1.40),V(.13,.0,1.40),.10,.10),.09)
    t=t-.008*np.sin(z*26+2*np.sin(ang*2))*sm(1.15,.9,z)-.004*np.sin(ang*7+z*5)-.006*wob(P,14)
    d=t
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.094,.086,.074),1)
        a=a-.009*ridge(u*17+1.1*np.sin(an+sg))*np.exp(-((u-.52)/.2)**2)-.008*ridge(u*26+an*.6)*sm(.72,.9,u)-.004*wob(P,18,sg)
        a=np.where(u>.955,a+.012,a); a=smax(a,(u-1.0)*.51,.008)
        d=smin(d,a,.045)
    pk=box(P,V(0,-.16,.99),(.125,.09,.075),.02); d=d-.011*sm(0,-.012,pk)*(P[:,1]<0)
    rib=np.abs(z-.858)-.028; d=d+.012*sm(.004,-.012,rib)-.0022*np.sin(ang*60)*(rib<0)
    d=smax(d,.832-z,.01); d=smax(d,-cone(P,V(0,.014,.72),V(0,.006,.96),.212,.194,s)/1.15,.008)
    # hood lying on the back + collar
    hood=ell(P,V(0,.105,1.475),(.135,.085,.095))-.006*ridge(z*34+P[:,0]*9)
    ring=np.sqrt((np.sqrt((P[:,0]/1.05)**2+(P[:,1]-.02)**2)-.098)**2+(z-1.505-.18*(P[:,1]))**2)-.036
    d=smin(d,smin(hood,ring,.03),.025)
    return smax(d,-cone(P,V(0,.0,1.50),V(0,-.015,1.85),.066,.085),.012)
def puffer(P):
    z=P[:,2]; s=V(1,1.30,1); t=cone(P,V(0,.014,.88),V(0,0,1.33),.250,.222,s)/1.12
    t=smin(t,cone(P,V(-.13,0,1.40),V(.13,0,1.40),.11,.11),.08)
    q=np.abs(np.sin((z-.80)*math.pi/.085))**.55; t=t-.022*q+.012-.004*wob(P,30)
    d=t
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.10,.094,.08),1)
        a=a-.02*np.abs(np.sin(u*math.pi*6))**.55+.010-.004*wob(P,30,sg); a=smax(a,(u-.985)*.51,.01); d=smin(d,a,.03)
    d=smax(d,.836-z,.012); d=smax(d,-cone(P,V(0,.014,.72),V(0,.006,.95),.222,.205,V(1,1.3,1))/1.12,.008)
    col=cone(P,V(0,.005,1.46),V(0,-.008,1.585),.115,.108)-.012*np.abs(np.sin((z-1.46)*math.pi/.06))**.6; col=smax(col,z-1.60,.015)
    d=smin(d,col,.02)
    zipr=np.where(P[:,1]<-.02,.006*np.exp(-(P[:,0]/.006)**2),0); d=d+zipr
    return smax(d,-cone(P,V(0,-.0,1.50),V(0,-.012,1.85),.078,.09),.01)
top=mat('top',(.8,.8,.78)); 
OBJ['top_hoodie']=build('top_hoodie',hoodie,(-.70,-.26,.74),(.70,.28,1.66),.0075,10500,top)
OBJ['top_puffer']=build('top_puffer',puffer,(-.70,-.26,.76),(.70,.28,1.66),.0075,10500,top)

def Rr(a): c,s_=math.cos(a),math.sin(a); return np.array([[c,0,s_],[0,1,0],[-s_,0,c]])
# ---------- v2: super baggy shell pants, shell jacket, belt strap, backpack
def wide(P):
    d=None; z=P[:,2]
    for s in (1,-1):
        Q=P*V(s,1,1); ang=np.arctan2(Q[:,1],Q[:,0]-.15)
        th=cone(Q,V(.092,.0,.93),V(.150,-.008,.53),.118,.150); sh=cone(Q,V(.150,-.008,.53),V(.172,.014,.16),.150,.158)
        l=smin(th,sh,.08); l=smin(l,ell(Q,V(.168,.0,.22),(.168,.165,.13)),.05)
        big=ridge(z*19+1.5*np.sin(ang*1.0+s)+.5)*sm(.62,.40,z)*.017          # large soft stacks over the boot
        fine=ridge(z*40+1.8*np.sin(ang*2+s*2))*sm(.34,.14,z)*.007
        kn=ridge(z*24+2.6*np.sin(ang*1.0-.6*s))*np.exp(-((z-.50)/.10)**2)*.010
        cr=ridge(Q[:,0]*16+z*13+s)*sm(.62,.80,z)*(Q[:,1]<.03)*.006
        l=l-big-fine-kn-cr-wob(P,13,s)*.007-.004*np.sin(ang*4+z*7+s)
        l=smax(l,.0035-Q[:,0],.004)
        hp=ell(P,V(0,.012,.955),(.180,.14,.15))-.0035*np.sin(np.arctan2(P[:,1],P[:,0])*13)*sm(.96,1.03,z)
        l=smin(l,smax(hp,-Q[:,0]-.06,.02),.07); d=l if d is None else np.minimum(d,l)
    d=seat(P,d); d=d+.032*sm(.885,.935,z)
    for s in (1,-1):
        Q=P*V(s,1,1); k=box(Q,V(.235,-.02,.80),(.05,.012,.085),.008); d=d-.006*sm(0,-.006,k)       # side zip flap
    d=smax(d,z-1.075,.012); d=d-.005*sm(0,-.006,np.abs(z-1.048)-.020)
    d=smax(d,.050-z+.014*np.sin(np.arctan2(P[:,1],np.abs(P[:,0])-.17)*2+.5),.012)
    for s in (1,-1): d=smax(d,-cone(P*V(s,1,1),V(.172,.012,.0),V(.166,.012,.24),.128,.112),.006)
    return d
OBJ['pants_wide']=build('pants_wide',wide,(-.38,-.24,.02),(.38,.26,1.10),.0075,11500,den)
def shell(P):
    z=P[:,2]; ang=np.arctan2(P[:,1],P[:,0]); s=V(1,1.32,1)
    t=cone(P,V(0,.012,.86),V(0,0,1.33),.252,.212,s)/1.14; t=smin(t,cone(P,V(-.13,0,1.40),V(.13,0,1.40),.100,.100),.08)
    t=t-.010*ridge(P[:,0]*9+z*11+1.2*np.sin(z*9))*sm(1.36,1.15,z)-.009*ridge(-P[:,0]*8+z*13+2+np.sin(P[:,1]*11))*sm(1.30,1.0,z)-.006*wob(P,12)
    d=t
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.096,.088,.070),1)
        a=a-.013*ridge(u*12+1.5*np.sin(an+sg))*np.exp(-((u-.50)/.22)**2)-.010*ridge(u*19+an*.8+sg)*sm(.66,.88,u)-.005*wob(P,17,sg)
        a=np.where(u>.93,a+.010,a); cf=np.abs(u-.955)-.018; a=a-.007*sm(.002,-.006,cf); a=smax(a,(u-.995)*.51,.006); d=smin(d,a,.04)
        pk=box(P*V(sg,1,1),V(.13,-.16,.98),(.010,.10,.085),.006,Rr(-.35)); d=d-.005*sm(0,-.005,pk)*(P[:,1]<0)
    d=d-.006*np.exp(-(P[:,0]/.008)**2)*(P[:,1]<-.02)-.004*np.exp(-((np.abs(P[:,0])-.030)/.004)**2)*(P[:,1]<-.02)*(z<1.5)
    hem=np.abs(z-.872)-.022; d=d+.010*sm(.004,-.010,hem)-.003*np.sin(ang*34)*(hem<0)
    d=smax(d,.848-z,.010); d=smax(d,-cone(P,V(0,.012,.74),V(0,.006,.96),.218,.194,s)/1.14,.008)
    col=cone(P,V(0,.008,1.46),V(0,-.006,1.570),.108,.098); col=smax(col,z-1.580+.10*P[:,1],.010); d=smin(d,col,.02)
    hood=ell(P,V(0,.118,1.470),(.142,.082,.105))-.009*ridge(z*25+P[:,0]*7+np.sin(P[:,0]*18)); d=smin(d,hood,.022)
    return smax(d,-cone(P,V(0,0,1.50),V(0,-.012,1.85),.075,.086),.010)
def Rr(a): c,s_=math.cos(a),math.sin(a); return np.array([[c,0,s_],[0,1,0],[-s_,0,c]])
def tech(P):
    z=P[:,2]; ang=np.arctan2(P[:,1],P[:,0]); s=V(1,1.32,1)
    t=cone(P,V(0,.012,.82),V(0,0,1.33),.252,.212,s)/1.14; t=smin(t,cone(P,V(-.13,0,1.40),V(.13,0,1.40),.100,.100),.08)
    t=t-.0045*ridge(P[:,0]*9+z*11+1.2*np.sin(z*9))*sm(1.36,1.15,z)-.004*ridge(-P[:,0]*8+z*13+2+np.sin(P[:,1]*11))*sm(1.30,1.0,z)-.0025*wob(P,9)
    d=t
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.096,.088,.070),1)
        a=a-.007*ridge(u*12+1.5*np.sin(an+sg))*np.exp(-((u-.50)/.22)**2)-.005*ridge(u*19+an*.8+sg)*sm(.66,.88,u)-.002*wob(P,11,sg)
        a=np.where(u>.93,a+.010,a); cf=np.abs(u-.955)-.018; a=a-.007*sm(.002,-.006,cf); a=smax(a,(u-.995)*.51,.006); d=smin(d,a,.04)
        pk=box(P*V(sg,1,1),V(.13,-.16,.98),(.010,.10,.085),.006,Rr(-.35)); d=d-.005*sm(0,-.005,pk)*(P[:,1]<0)
    d=d-.006*np.exp(-(P[:,0]/.008)**2)*(P[:,1]<-.02)-.004*np.exp(-((np.abs(P[:,0])-.030)/.004)**2)*(P[:,1]<-.02)*(z<1.5)
    hem=np.abs(z-.852)-.012; d=d-.003*sm(.003,-.004,hem)
    d=smax(d,.835-z,.008); d=smax(d,-cone(P,V(0,.012,.70),V(0,.006,.95),.212,.188,s)/1.14,.008)
    col=cone(P,V(0,.010,1.46),V(0,-.008,1.590),.110,.104); col=smax(col,z-1.605+.16*P[:,1],.010); d=smin(d,col,.02)
    hood=smin(ell(P,V(0,.135,1.500),(.135,.088,.120)),ell(P,V(0,.160,1.400),(.105,.060,.110)),.05)-.004*ridge(z*15+P[:,0]*4)-.006*np.exp(-((np.abs(P[:,0])-.055)/.006)**2); d=smin(d,hood,.022)
    return smax(d,-cone(P,V(0,0,1.50),V(0,-.012,1.85),.075,.086),.010)
def Rr(a): c,s_=math.cos(a),math.sin(a); return np.array([[c,0,s_],[0,1,0],[-s_,0,c]])
OBJ['top_tech']=build('top_tech',tech,(-.70,-.28,.74),(.70,.30,1.70),.0072,12500,top)
OBJ['top_shell']=build('top_shell',shell,(-.70,-.28,.76),(.70,.30,1.66),.0072,12500,top)
def strapd(P): # long hanging webbing, comes out under the jacket hem
    h=.36; Q=P-V(-.112,-.150,.885); t=np.clip(-Q[:,2]/h,0,1); y=-.016-.016*np.sin(t*math.pi)-.012*t; q=np.stack([Q[:,0]+.06*t,Q[:,1]-y,Q[:,2]+h/2],1)
    return np.minimum(box(q,V(0,0,0),(.0165,.0040,h/2),.0015)*.8,box(q,V(0,0,-h/2+.012),(.021,.0075,.015),.003))
OBJ['belt']=build('belt',strapd,(-.22,-.25,.48),(.02,-.08,.92),.0035,3600,mat('belt',(.2,.17,.12),.8),0)
def bag(P):
    z=P[:,2]; b=box(P,V(0,.236,1.20),(.145,.084,.205),.07); b=b-.005*wob(P,14)-.006*np.exp(-((z-1.30)/.006)**2); fp=box(P,V(0,.304,1.13),(.105,.030,.110),.03); d=smin(b,fp,.015)
    rl=cone(P,V(-.10,.245,1.415),V(.10,.245,1.415),.045,.045); d=smin(d,rl,.03)
    for s in (1,-1):
        Q=P*V(s,1,1); pts=[V(.085,.185,1.42),V(.108,.07,1.515),V(.118,-.075,1.475),V(.122,-.182,1.34),V(.128,-.194,1.20),V(.165,-.145,1.08),V(.215,.00,1.02),V(.150,.20,1.04)]
        for a,c in zip(pts[:-1],pts[1:]): d=smin(d,cone(Q*V(1,1,1),a,c,.021 if c[2]>1.15 else .011,.021 if c[2]>1.15 else .011),.008)
    cs=cone(P,V(-.122,-.195,1.31),V(.122,-.195,1.31),.009,.009); bk=box(P,V(0,-.203,1.31),(.020,.010,.014),.004); wb=cone(P*V(1,1.28,1),V(0,.005,.985),V(0,.005,.986),.256,.256)/1.13; wb=smax(smax(wb,-(wb+.010),.002),np.abs(z-.985)-.016,.002)
    return np.minimum(np.minimum(d,np.minimum(cs,bk)),wb)
OBJ['bag']=build('bag',bag,(-.30,-.26,.92),(.30,.40,1.56),.0065,6000,mat('bag',(.05,.05,.055),.85))
# ---------- head
def head(P):
    d=ell(P,V(0,.008,1.695),(.077,.098,.105)); jaw=ell(P,V(0,-.03,1.632),(.056,.066,.062)); d=smin(d,jaw,.04)
    d=smin(d,cone(P,V(0,.012,1.46),V(0,.005,1.62),.058,.052),.03)
    nose=cone(P,V(0,-.088,1.695),V(0,-.112,1.662),.009,.0135); d=smin(d,nose,.018)
    d=smin(d,ell(P,V(0,-.085,1.628),(.026,.016,.009)),.012); d=smax(d,-ell(P,V(0,-.102,1.6285),(.026,.012,.0022)),.004)
    d=smin(d,ell(P,V(0,-.077,1.596),(.02,.018,.015)),.02)
    for s in (1,-1): d=smin(d,ell(P,V(.079*s,.015,1.675),(.011,.02,.03)),.008)
    return d
OBJ['head']=build('head',head,(-.11,-.14,1.44),(.11,.13,1.82),.0045,3600,mat('skin',(.75,.5,.38),.55))
def hair(P):
    d=ell(P,V(0,.018,1.67),(.094,.108,.125)); a=np.arctan2(P[:,1],P[:,0]); d=d-.009*np.abs(np.sin(a*11+3*np.sin(P[:,2]*28)))-.006*wob(P,55)
    d=smax(d,-(P[:,1]+.015-.35*(1.62-P[:,2])),.012); return smax(smax(d,P[:,2]-1.75,.01),1.535-P[:,2]+.012*np.sin(a*8),.012)
OBJ['hair']=build('hair',hair,(-.13,-.09,1.50),(.13,.16,1.78),.005,2200,mat('hair',(.2,.12,.07),.7))
def beanie(P):
    a=np.arctan2(P[:,1]-.02,P[:,0]); z=P[:,2]; r=.003*np.abs(np.sin(a*24))
    d=ell(P,V(0,.026,1.768),(.123,.141,.160))-r-.005*ridge(z*30+1.3*np.sin(a*2+1))*sm(1.80,1.85,z)*sm(1.925,1.88,z); d=smax(d,1.742-z-.12*P[:,1],.01)
    e=(np.abs(P[:,0])/.131)**2+(np.abs(P[:,1]-.016)/.151)**2; cf=(np.sqrt(e)-1)*.135-r*1.5-.004*np.exp(-((z-1.765+.12*P[:,1])/.03)**2); cf=smax(cf,np.abs(z-1.767+.12*P[:,1])-.041,.013); d=smin(d,cf,.005)
    return smax(d,-ell(P,V(0,.014,1.69),(.100,.121,.150)),.004)
OBJ['head_beanie']=build('head_beanie',beanie,(-.16,-.17,1.67),(.16,.21,1.97),.0048,5600,mat('hat',(.8,.35,.1),.9))
def bommel(P):
    q=P-V(0,.034,1.959); l=np.linalg.norm(q,axis=1); u=q/(l[:,None]+1e-6); return l-.047-.010*wob(u*.09,90)-.006*np.abs(np.sin(u[:,0]*23+3*u[:,1])*np.sin(u[:,2]*21+2*u[:,0]))
OBJ['bommel']=build('bommel',bommel,(-.07,-.04,1.88),(.07,.11,2.04),.0045,2200,mat('pom',(.9,.9,.9),.95))
# ---------- summer clothes: T-shirt with bare arms, baggy shorts, legs, knee pads, flat shoes
def tee(P):
    z=P[:,2]; ang=np.arctan2(P[:,1],P[:,0]); s=V(1,1.30,1); t=cone(P,V(0,.014,.82),V(0,0,1.33),.262,.214,s)/1.15
    t=smin(t,cone(P,V(-.125,.0,1.405),V(.125,.0,1.405),.092,.092),.09)
    t=t-.007*ridge(P[:,0]*8+z*9+1.1*np.sin(z*8))*sm(1.34,1.05,z)-.005*ridge(-P[:,0]*9+z*12+2)*sm(1.28,.95,z)-.004*wob(P,11); d=t
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.098,.112,.112),1); a=a-.006*ridge(u*22+1.3*np.sin(an+sg))*sm(.06,.3,u)-.003*wob(P,15,sg)
        a=np.where(np.abs(u-.435)<.012,a-.002,a); a=smax(a,(u-.47)*.51,.006)
        Q=P*V(sg,1,1); ax=(J['wr']-J['sh']); L=np.linalg.norm(ax); ax=ax/L; a=smax(a,-cone(Q,J['sh']+ax*L*.36,J['sh']+ax*L*.60,.088,.104),.005); d=smin(d,a,.045)
    hem=np.abs(z-.842)-.010; d=d-.002*sm(.003,-.004,hem)
    d=smax(d,.822-z,.008); d=smax(d,-cone(P,V(0,.014,.70),V(0,.006,.95),.222,.198,s)/1.15,.008)
    ring=np.sqrt((np.sqrt((P[:,0]/1.04)**2+(P[:,1]-.008)**2)-.088)**2+(z-1.486-.20*P[:,1])**2)-.0105; d=smin(d,ring,.010)
    return smax(d,-cone(P,V(0,.0,1.45),V(0,-.015,1.85),.072,.090),.008)
def arms(P):
    out=None
    for sg in (1,-1):
        a,u,an,_=arm(P,sg,(.058,.045,.034),1); Q=P*V(sg,1,1)
        a=smin(a,cone(Q,J['sh']+(J['el']-J['sh'])*.35,J['sh']+(J['el']-J['sh'])*.7,.050,.049),.03); a=smin(a,cone(Q,J['el']+(J['wr']-J['el'])*.15,J['el']+(J['wr']-J['el'])*.45,.046,.043),.03)
        a=smax(a,(u-1.02)*.51,.004); out=a if out is None else np.minimum(out,a)
    return out
OBJ['top_tee']=build('top_tee',tee,(-.70,-.26,.74),(.70,.28,1.60),.0072,10500,top)
OBJ['arms']=build('arms',arms,(-.72,-.14,.90),(.72,.14,1.50),.006,4200,mat('arms',(.75,.5,.38),.55))
def shorts(P):
    def leg(P,s):
        Q=P*V(s,1,1); z=Q[:,2]; ang=np.arctan2(Q[:,1],Q[:,0]-.14); d=cone(Q,J['hip']+V(-.008,.0,.0),J['kn']+V(.004,.004,-.08),.112,.132)
        return d-.007*np.sin(z*17+ang*2.3+s)*sm(.50,.8,z)-.006*ridge(z*26+1.7*np.sin(ang+.6*s))*np.exp(-((z-.62)/.1)**2)-.004*np.sin(ang*5+z*6+s)-.004*wob(Q,16,s)
    hp=ell(P,V(0,.012,.955),(.178,.138,.15)); d=np.minimum(smin(leg(P,1),hp,.07),smin(leg(P,-1),hp,.07)); d=seat(P,d); d=d+.030*sm(.885,.935,P[:,2])
    for s in (1,-1):
        Q=P*V(s,1,1); pk=box(Q,V(.235,.0,.70),(.07,.075,.075),.015); d=d-.010*sm(0,-.012,pk); fl=box(Q,V(.235,0,.765),(.07,.08,.016),.008); d=d-.005*sm(0,-.006,fl)
    d=smax(d,P[:,2]-1.075,.012); d=d-.004*sm(0,-.006,np.abs(P[:,2]-1.045)-.022); hem=np.abs(P[:,2]-.485)-.014; d=d-.0025*sm(.003,-.004,hem); d=smax(d,.468-P[:,2]+.010*np.sin(np.arctan2(P[:,1],np.abs(P[:,0])-.165)*2),.008)
    for s in (1,-1): d=smax(d,-cone(P*V(s,1,1),J['kn']+V(.004,.004,-.12),J['kn']+V(0,.002,.10),.122,.098),.006)
    return d
OBJ['pants_short']=build('pants_short',shorts,(-.36,-.24,.42),(.36,.26,1.10),.0072,8000,den)
def legs(P):
    out=None
    for s in (1,-1):
        Q=P*V(s,1,1); kn,an=J['kn'],J['an']; d=cone(Q,kn+V(-.004,.004,.085),kn,.056,.053); d=smin(d,cone(Q,kn,an,.052,.037),.03); d=smin(d,ell(Q,kn+(an-kn)*.30+V(0,.018,0),(.050,.052,.105)),.04); d=smax(d,.09-Q[:,2],.004); out=d if out is None else np.minimum(out,d)
    return out
OBJ['legs']=build('legs',legs,(-.28,-.14,.06),(.28,.16,.74),.0058,3600,mat('arms',(.75,.5,.38),.55))
def pads(P):
    out=None
    for s in (1,-1):
        Q=P*V(s,1,1); kn=J['kn']; a=cone(Q,kn+V(0,0,.085),kn+V(0,.0,-.12),.070,.060); cup=ell(Q,kn+V(0,-.030,-.005),(.056,.048,.074)); d=smin(a,cup,.018); d=d-.004*sm(.0,-.008,np.abs(np.abs(Q[:,2]-kn[2]+.01)-.075)-.012); z=Q[:,2]-kn[2]; d=smax(d,np.abs(z+.012)-.098,.006); out=d if out is None else np.minimum(out,d)
    return out
OBJ['pads']=build('pads',pads,(-.28,-.14,.36),(.28,.14,.68),.0052,2600,mat('pad',(.05,.05,.055),.75))
def shoes(P):
    out=None
    for s in (1,-1):
        Q=P*V(s,1,1)-V(.165,0,0); x,y,z=Q.T; w=.047-.010*sm(-.02,.07,y)+.004*np.exp(-((y+.10)/.05)**2); pl=np.maximum(np.abs(y+.048)-.112,0); out2=np.sqrt(np.maximum(0,np.abs(x+.004*np.sin(y*9))-w+.030)**2+pl**2)-.030; sole=smax(smax(out2-.004,.035-z,.004),z-.062,.004)
        top=np.interp(y,[-.17,-.13,-.07,-.02,.03,.09],[.078,.094,.118,.142,.150,.146]); up=smax(smax(out2+.003+.10*np.maximum(0,z-.07),z-top,.014),.05-z,.004); up=smin(up,cone(Q,V(0,.012,.10),V(0,.012,.168),.046,.044),.02); up=smax(up,-cone(Q,V(0,.012,.12),V(0,.012,.25),.034,.040),.004)
        lace=np.exp(-((x)/.022)**2)*sm(-.13,-.10,y)*sm(.0,-.02,y)*np.maximum(0,np.sin(y*230)); up=up-.0035*lace; d=np.minimum(sole,up); out=d if out is None else np.minimum(out,d)
    return out
OBJ['shoes']=build('shoes',shoes,(-.29,-.22,.02),(.29,.14,.26),.0048,5200,mat('boots',(.85,.85,.85),.35))
# ---------- hairstyles without a hat
def capline(P,fr,sd,bk): # hairline height: front, sides, back
    y=P[:,1]; return np.where(y<-.02,sd+(fr-sd)*sm(-.045,-.085,y),sd+(bk-sd)*sm(-.02,.09,y))
def scalp(P,o): return ell(P,V(0,.010,1.700),(.080,.101,.107))-o
def curls(P): # dense wet-look curls on top, short at the sides, a few falling over the forehead
    r0=np.random.default_rng(12); out=scalp(P,.010+.010*sm(1.70,1.78,P[:,2])); out=smax(out,capline(P,1.775,1.664,1.600)-P[:,2],.010); out=out-.004*wob(P,70)
    L=[]
    for k in range(470):
        a=r0.uniform(-math.pi,math.pi); t=r0.uniform(0,1)**.62; el=math.pi/2*(1-t*1.02); n=V(math.cos(el)*math.sin(a),-math.cos(el)*math.cos(a),math.sin(el)); p=V(0,.010,1.704)+n*np.array((.088,.110,.112)); side=1-n[2]
        if p[2]<(1.752 if p[1]<-.05 else 1.722 if p[1]<.03 else 1.684): continue
        L.append((p+n*r0.uniform(.004,.036)*(1.1-side*.70),n,r0.uniform(.011,.0225)*(1-.35*side)))
    for k in range(34): # fringe
        a=r0.uniform(-1.05,1.05); L.append((V(.082*math.sin(a),-.108*math.cos(a)-.004,r0.uniform(1.768,1.808)),V(math.sin(a),-math.cos(a),.2),r0.uniform(.011,.017)))
    for c,n,R in L:
        ax=n*r0.uniform(.2,1)+r0.normal(size=3)*.75; ax/=np.linalg.norm(ax); pitch=r0.uniform(-.25,.25); m=np.abs(P-c).max(1)<R+.016
        if not m.any(): continue
        q=P[m]-c; h=q@ax; rad=np.linalg.norm(q-h[:,None]*ax,axis=1); u=np.cross(ax,n+1e-3); u/=np.linalg.norm(u)+1e-9; w=np.cross(ax,u); ph=np.arctan2(q@w,q@u); t=np.sqrt((rad-R)**2+(h-pitch*R*ph/3)**2)-.0046*(1+.25*np.sin(ph*3+R*900)); out[m]=smin(out[m],t,.0028)
    return smax(out,-ell(P,V(0,-.075,1.700),(.066,.052,.066)),.006)
def crop(P): # short textured crop
    a=np.arctan2(P[:,1]-.01,P[:,0]); z=P[:,2]; d=scalp(P,.009+.017*sm(1.69,1.78,z)); d=d-.0065*np.abs(np.sin(P[:,0]*95+3*np.sin(P[:,1]*70)))*sm(1.70,1.77,z)-.005*wob(P,60)-.0012*np.sin(a*40)*sm(1.74,1.68,z)
    return smax(smax(d,capline(P,1.772,1.672,1.605)+.004*np.sin(P[:,0]*170)-z,.006),-ell(P,V(0,-.075,1.700),(.066,.052,.068)),.006)
def longh(P): # shoulder length, wavy
    x,y,z=P.T; a=np.arctan2(y-.015,x); t=sm(1.70,1.50,z); d=scalp(P,.017); low=(np.sqrt((x/(.093+.022*t))**2+((y-.018)/(.108+.004*t))**2)-1)*.10; low=smax(low,z-1.72,.03); d=smin(d,low,.03)
    fd=sm(.015,.075,np.hypot(x,y-.015)); d=d-.0065*fd*ridge(a*7+2.4*np.sin(z*34+a*2))*sm(1.82,1.76,z)-.0022*fd*np.sin(a*31+z*40); d=smax(d,1.478-z+.012*np.sin(a*9),.012)
    front=smax(np.abs(x)-.070-.10*np.maximum(0,1.70-z),y+.028,.01); d=smax(d,-np.where(z<1.770-.35*np.abs(x),front,1),.010)
    part=.010*np.exp(-((x-.012)/.006)**2)*sm(1.76,1.80,z); return smax(d+part,-cone(P,V(0,0,1.45),V(0,.0,1.60),.070,.066),.006)
def curtain(P): # middle parting, sweeping to both sides
    x,y,z=P.T; ax=np.abs(x); d=scalp(P,.014+.016*sm(1.69,1.77,z)); d=smin(d,np.minimum(ell(np.stack([ax,y,z],1),V(.052,-.070,1.782),(.046,.050,.036)),ell(np.stack([ax,y,z],1),V(.083,-.052,1.742),(.020,.040,.044))),.018)
    s2=ax*70+30*(z-1.75)+18*y; d=d-.0048*ridge(s2*1.1+1.2*np.sin(y*40))-.002*np.sin(ax*210+y*60); d=d+.013*np.exp(-(x/.0065)**2)*sm(1.755,1.785,z)
    return smax(smax(d,capline(P,1.752,1.668,1.598)+.02*np.exp(-(x/.03)**2)*(y<-.04)-z,.008),-ell(P,V(0,-.085,1.695),(.060,.050,.066)),.006)
hm=mat('hairm',(.2,.12,.07),.5)
OBJ['hs_locken']=build('hs_locken',curls,(-.15,-.16,1.58),(.15,.18,1.89),.0033,21000,hm,1)
OBJ['hs_kurz']=build('hs_kurz',crop,(-.13,-.15,1.58),(.13,.16,1.86),.0042,5200,hm)
OBJ['hs_lang']=build('hs_lang',longh,(-.16,-.15,1.45),(.16,.18,1.86),.0048,7500,hm)
OBJ['hs_scheitel']=build('hs_scheitel',curtain,(-.14,-.16,1.57),(.14,.16,1.86),.0042,7000,hm)
HE=V(0,.016,1.708); HR=np.array((.130,.156,.146))
def slot(P,c,h,yaw=0,tilt=0):
    R=Rr(tilt); Z=np.array([[math.cos(yaw),-math.sin(yaw),0],[math.sin(yaw),math.cos(yaw),0],[0,0,1]]); return box(P,c,h,.0055,Z@R)
def hshape(P,o): # rounded box: flat top and sides, soft corners
    c=V(0,.018,1.706); q=np.stack([np.abs(P[:,0])/.1285,(P[:,1]-c[1])/np.where(P[:,1]<c[1],.154,.166),(P[:,2]-c[2])/np.where(P[:,2]>c[2],.166,.150)],1)
    q=np.abs(q); hz=(q[:,0]**2.5+q[:,1]**2.5)**(1/2.5); return ((hz**3.3+q[:,2]**3.3)**(1/3.3)-1)*.134-o
def helmet(P): # smooth matte park shell: high crown, edge running down to the nape, few slim vents
    x,y,z=P.T; ax=np.abs(x); A=np.stack([ax,y,z],1); c=V(0,.018,1.710)
    d=hshape(P,0)
    d=d+.0035*np.exp(-((ax-.074-.10*np.maximum(0,y))/.016)**2)*sm(1.80,1.85,z)            # soft shoulders along the crown
    d=d-.0050*np.exp(-((z-1.770)/.009)**2)*(y<-.03)                                          # front lip
    d=smax(d,1.712-.044*sm(-.055,.030,y)-z,.010)                                          # lower edge, level just under the goggle strap
    d=smax(d,-box(P,V(0,-.175,1.590),(.1135,.135,.168),.045),.008)
    for c2,h,w,t in ((V(.076,-.112,1.806),(.032,.05,.0060),.42,-.03),(V(.052,-.020,1.880),(.0075,.046,.05),.06,.10),(V(.062,.118,1.850),(.0075,.030,.06),-.12,.20)):
        d=smax(d,-slot(A,c2,h,w,t),.003)
    return smax(d,-ell(P,V(0,.016,1.708),(.114,.140,.146)),.004)
OBJ['head_helmet']=build('head_helmet',helmet,(-.16,-.18,1.56),(.16,.22,1.92),.0046,7600,mat('helmet',(.05,.05,.06),.35))
def chin(P): # ear pads and the strap under the chin
    Q=P*V(1,1,1); Q=np.stack([np.abs(P[:,0]),P[:,1],P[:,2]],1)
    pad=box(Q,V(.101,.022,1.662),(.0125,.040,.052),.012,Rr(.10)); d=pad
    J1=V(.099,-.012,1.590)
    for a,b,r in ((V(.113,-.040,1.700),J1,.0062),(V(.106,.066,1.640),J1,.0062),(J1,V(.066,-.062,1.556),.0062),(V(.066,-.062,1.556),V(.0,-.084,1.541),.0062)): d=np.minimum(d,cone(Q,a,b,r,r))
    ln=ell(P,V(0,.016,1.708),(.1165,.1425,.1485)); ln=smax(ln,1.722-.046*sm(-.055,.030,P[:,1])-P[:,2],.006); ln=smax(ln,-box(P,V(0,-.175,1.590),(.118,.135,.174),.045),.004); d=np.minimum(d,ln)   # black padding behind the vents
    d=np.minimum(d,box(Q,J1,(.0075,.012,.011),.004)); return np.minimum(d,box(P,V(.030,-.077,1.546),(.016,.008,.010),.003))
OBJ['chin']=build('chin',chin,(-.14,-.16,1.51),(.14,.18,1.88),.0040,5200,mat('belt',(.2,.17,.12),.8))
def gcut(P,xh,zt,zb): # wide cylindrical goggle outline with nose arch
    e=box(P*V(1,0,1),V(0,0,(zt+zb)/2),(xh,1,(zt-zb)/2),.034); return smax(e,-ell(P*V(1,0,1),V(0,0,zb-.004),(.030,1,.034)),.012)
def gs(P,o): return ell(P,V(0,.012,1.700),(.1215+o,.1515+o,.175+o))
OBJ['goggle_frame']=build('goggle_frame',lambda P:smax(smax(smax(gs(P,.0015),gcut(P,.1085,1.7565,1.634),.004),-ell(P,V(0,0,1.70),(.083,.104,.118)),.003),P[:,1]+.040,.006),(-.14,-.17,1.60),(.14,.0,1.79),.004,2600,mat('frame',(.02,.02,.02),.5))
OBJ['goggle_lens']=build('goggle_lens',lambda P:smax(smax(smax(gs(P,.0060),gcut(P,.1045,1.7525,1.640),.003),-gs(P,-.006),.001),P[:,1]+.052,.004),(-.14,-.17,1.60),(.14,.0,1.79),.0038,2600,mat('lens',(.9,.3,.1),.05,.9))
def strap(P,r,c,z0):
    e=ell(P,c,r+.0045); i=ell(P,c,r-.001); return smax(smax(smax(e,-i,.001),np.abs(P[:,2]-z0)-.0185,.003),-P[:,1]-.058,.004)
OBJ['strap_helmet']=build('strap_helmet',lambda P:smax(smax(smax(hshape(P,.0062),-hshape(P,.0006),.001),np.abs(P[:,2]-1.700)-.0185,.003),-P[:,1]-.058,.004),(-.17,-.10,1.65),(.17,.21,1.75),.0042,2000,mat('strap',(.9,.3,.1),.8))
OBJ['strap']=build('strap',lambda P:strap(P,np.array((.1085,.1295,.141)),V(0,.014,1.708),1.706),(-.15,-.09,1.66),(.15,.18,1.76),.004,1500,mat('strap',(.9,.3,.1),.8))
def buff(P):
    d=ell(P,V(0,-.012,1.628),(.078,.104,.085)); d=smin(d,cone(P,V(0,.01,1.48),V(0,.0,1.60),.078,.074),.03)-.005*ridge(P[:,2]*45+5*P[:,0]+9*P[:,1]); return smax(d,P[:,2]-1.668-.25*np.maximum(0,-P[:,1]-.06),.008)
OBJ['buff']=build('buff',buff,(-.12,-.15,1.42),(.12,.14,1.72),.005,2600,mat('buff',(.1,.1,.1),.95))
# ---------- gloves, both hands in one mesh
fd=(J['wr']-J['el']);fd/=np.linalg.norm(fd); fn=V(0,-1,0); fu=np.cross(fn,fd) # along, forward, out
PD=(V(0,.62,0)*1+ -fd*.35 - fu*.0); PD=V(0,1,0) # rest pole direction: backwards (+y)
def glove(P):
    out=None
    for s in (1,-1):
        Q=P*V(s,1,1)-J['wr']; L=np.stack([Q@fd,Q@fn,Q@fu],1) # x along hand, y forward, z outside
        c=cone(L,V(-.05,0,0),V(.015,0,0),.060,.050); p=box(L,V(.055,0,.006),(.044,.046,.022),.018); d=smin(c,p,.02)
        for i,y in enumerate((-.034,-.011,.012,.034)):
            a,b,c2=V(.092,y,.006),V(.112,y,-.028),V(.082,y,-.052); d=smin(d,smin(cone(L,a,b,.0145,.014),cone(L,b,c2,.014,.013),.004),.006)
        d=smin(d,cone(L,V(.03,.04,-.01),V(.07,.045,-.052),.017,.0145),.01); d=d-.003*np.exp(-((L[:,0]+.005)/.006)**2)
        out=d if out is None else np.minimum(out,d)
    return out
OBJ['gloves']=build('gloves',glove,(-.74,-.10,.84),(.74,.10,1.16),.0055,5200,mat('gloves',(.06,.06,.07),.7))
def boots(P):
    out=None
    for s in (1,-1):
        Q=P*V(s,1,1)-V(J['an'][0],0,0); z=Q[:,2]
        sole=box(Q,V(0,-.03,.056),(.042,.155,.016),.008); ft=cone(Q,V(0,.065,.10),V(0,-.135,.085),.052,.040); ft=smax(ft,.05-z,.01)
        sh=cone(Q,V(0,.05,.10),V(0,.005,.36),.060,.074); sh=smax(sh,z-.35,.01); d=np.minimum(smin(smin(ft,sh,.04),box(Q,V(0,-.03,.07),(.044,.14,.02),.015),.015),sole)
        sp=cone(Q,V(0,.078,.13),V(0,.05,.32),.035,.033); d=smin(d,sp,.01)
        for y,h,w in ((-.10,.125,.03),(-.045,.16,.035),(-.055,.235,.05),(-.06,.305,.055)): d=np.minimum(d,box(Q,V(.035,y,h),(.03,.010,.009),.004))
        out=d if out is None else np.minimum(out,d)
    return smax(out,-np.minimum(cone(P,V(.165,.0,.33),V(.165,-.005,.45),.055,.06),cone(P,V(-.165,0,.33),V(-.165,-.005,.45),.055,.06)),.006)
OBJ['boots']=build('boots',boots,(-.29,-.22,.03),(.29,.16,.42),.0055,6500,mat('boots',(.85,.85,.85),.35))
# ---------- skis & poles (exact geometry)
def mesh(name,vs,fs,mats,mi=None,uv=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in vs],[],fs); me.update(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me)
    for i,f in enumerate(bm.faces): f.material_index=mi[i] if mi else 0; f.smooth=smooth
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    if uv is not None:
        l=me.uv_layers.new(name='UVMap')
        for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    return o
def ski(side):
    s=1 if side=='L' else -1; cx=.165*s; vs=[];uv=[];fs=[];mi=[]; N=60
    for i in range(N+1):
        t=.5-.5*math.cos(math.pi*i/N)*(1-.35*math.sin(math.pi*i/N)**2); y=-1.04+2.06*t; u=abs(2*t-1); w=.046+.016*min(1,u/.82)**2
        e=max(0,(u-.76)/.24); w*=max(0,1-e**2.3)**.62*.975+.025; z=(.082 if t<.5 else .050)*e**1.7
        for x,dz,k in ((-w,0,0),(w,0,1),(w,.013,1),(-w,.013,0)):
            vs.append((cx+x,y,z+dz)); uv.append((.5+x/.13,t))
    for i in range(N):
        a=i*4;b=a+4
        for k in range(4): k2=(k+1)%4; fs.append((a+k,a+k2,b+k2,b+k)); mi.append((1,2,0,2)[k])
    fs+= [(0,1,2,3),(N*4,N*4+1,N*4+2,N*4+3)]; mi+=[2,2]
    o=mesh('ski_'+side,vs,fs,[mat('skitop'+side,(.9,.9,.9),.3),mat('skibase',(.05,.05,.06),.3),mat('skiedge',(.6,.62,.65),.3,.9)],mi,uv)
    vv=[];ff=[]
    def bx(c,h):
        n=len(vv)
        for a in (-1,1):
            for b in (-1,1):
                for d in (-1,1): vv.append((cx+c[0]+a*h[0],c[1]+b*h[1],c[2]+d*h[2]*1))
        ff.extend([(n,n+1,n+3,n+2),(n+4,n+6,n+7,n+5),(n,n+4,n+5,n+1),(n+2,n+3,n+7,n+6),(n,n+2,n+6,n+4),(n+1,n+5,n+7,n+3)])
    bx((0,-.175,.028),(.03,.035,.016)); bx((0,-.205,.052),(.024,.022,.02)); bx((0,.145,.028),(.032,.05,.016)); bx((0,.155,.06),(.026,.03,.03)); bx((0,.20,.04),(.018,.03,.01))
    b=mesh('bind_'+side,vv,ff,[mat('binding',(.07,.07,.08),.4)],smooth=False)
    bm=b.modifiers.new('b','BEVEL'); bm.width=.005; bm.segments=2; bpy.context.view_layer.objects.active=b; bpy.ops.object.modifier_apply(modifier='b'); return o,b
def tube(a,b,r1,r2,n=10):
    a=Vector(a);b=Vector(b);d=(b-a).normalized(); x=d.orthogonal().normalized(); y=d.cross(x); vs=[];
    for p,r in ((a,r1),(b,r2)):
        for i in range(n): t=2*math.pi*i/n; vs.append(p+r*(x*math.cos(t)+y*math.sin(t)))
    return vs,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n)),tuple(range(n,2*n))]
def pole(side):
    s=1 if side=='L' else -1; g=(J['wr']+fd*.085-fu*.028)*V(s,1,1); d=V(0,1,0); vs=[];fs=[];mi=[]
    for a,b,r1,r2,m in ((-.085,.06,.0155,.0135,0),(.06,.94,.0075,.006,1),(.94,1.0,.006,.003,0),(.93,.94,.042,.038,0),(-.10,-.085,.019,.018,0)):
        v,f=tube(g+d*a,g+d*b,r1,r2,12 if m==0 else 8); n=len(vs); vs+=v; fs+=[tuple(i+n for i in q) for q in f]; mi+=[m]*len(f)
    return mesh('pole_'+side,vs,fs,[mat('grip',(.05,.05,.05),.8),mat('pole',(.85,.85,.87),.35,.6)],mi)
for s in 'LR':
    OBJ['ski_'+s],OBJ['bind_'+s]=ski(s); OBJ['pole_'+s]=pole(s)
# ---------- armature
ad=bpy.data.armatures.new('rig'); rig=bpy.data.objects.new('rig',ad); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
B={}
def bone(n,h,t,p=None):
    b=ad.edit_bones.new(n); b.head=h; b.tail=t; b.roll=0
    if p: b.parent=ad.edit_bones[p]
    B[n]=(np.array(h,float),np.array(t,float),p)
bone('hips',J['hips'],J['spine']); bone('spine',J['spine'],J['chest'],'hips'); bone('chest',J['chest'],J['neck'],'spine'); bone('neck',J['neck'],J['head'],'chest'); bone('head',J['head'],J['top'],'neck')
for s,k in (('L',1),('R',-1)):
    m=V(k,1,1); bone('arm_'+s,J['sh']*m,J['el']*m,'chest'); bone('fore_'+s,J['el']*m,J['wr']*m,'arm_'+s); bone('hand_'+s,J['wr']*m,J['hd']*m,'fore_'+s); bone('pole_'+s,J['hd']*m,J['hd']*m+V(0,.3,0),'hand_'+s)
    bone('thigh_'+s,J['hip']*m,J['kn']*m,'hips'); bone('shin_'+s,J['kn']*m,J['an']*m,'thigh_'+s); bone('foot_'+s,J['an']*m,J['an']*m+V(0,-.15,0),'shin_'+s); bone('ski_'+s,V(.165*k,0,0),V(.165*k,-.3,0),'foot_'+s)
bpy.ops.object.mode_set(mode='OBJECT')
REST={b.name:np.array(b.matrix_local) for b in ad.bones}
# ---------- weights
RAD=dict(hips=.20,spine=.2,chest=.2,neck=.075,head=.1,arm=.088,fore=.08,hand=.05,thigh=.125,shin=.13,foot=.08)
def weights(o,bones,rad={}):
    me=o.data; P=np.array([v.co for v in me.vertices]); W=[]
    for b in bones:
        h,t,_=B[b]; 
        if b=='hips': h,t=V(-.09,0,.95),V(.09,0,.95)
        base=b.split('_')[0]; d,_=seg(P,h,t); W.append((1/(d/rad.get(base,RAD[base])+.12))**7)
    W=np.array(W).T
    for i,b in enumerate(bones):
        if b.endswith('_L'): W[:,i]*=sm(-.035,.035,P[:,0])+1e-6
        if b.endswith('_R'): W[:,i]*=sm(.035,-.035,P[:,0])+1e-6
    W/=W.sum(1,keepdims=True)
    if o.name.startswith('pants'):
        m=sm(-.05,.06,P[:,1])*sm(.63,.775,P[:,2]); m=np.maximum(m,sm(.90,.99,P[:,2])); i=bones.index('hips'); W*=(1-m*.96)[:,None]; W[:,i]+=m*.96
    if o.name.startswith('top'):
        m=sm(1.08,.96,P[:,2])*(np.abs(P[:,0])<.31)*.9; i=bones.index('hips'); W*=(1-m)[:,None]; W[:,i]+=m
    E=np.array([e.vertices[:] for e in me.edges])
    for _ in range(12 if o.name.startswith(('pants','top')) else 5):
        S=np.zeros_like(W); c=np.zeros(len(P)); np.add.at(S,E[:,0],W[E[:,1]]); np.add.at(S,E[:,1],W[E[:,0]]); np.add.at(c,E[:,0],1); np.add.at(c,E[:,1],1); W=.5*W+.5*S/np.maximum(c,1)[:,None]
    setw(o,bones,W)
WT={}
def hug(o,bones,W):
    # the lower jacket is fitted to the pants and takes over their skinning, so both always move as one
    from scipy.spatial import cKDTree
    PP,pb,PW=WT['pants_wide']; pm=OBJ['pants_wide'].data; T=BVHTree.FromPolygons([v.co for v in pm.vertices],[q.vertices[:] for q in pm.polygons]); kd=cKDTree(PP); P=np.array([v.co for v in o.data.vertices]); W=W.copy()
    for i,v in enumerate(o.data.vertices):
        x,y,z=P[i]
        if z>1.04 or abs(x)>.33: continue
        out=np.array([x,y*1.25-.01,0]); out/=np.linalg.norm(out)+1e-9; inner=float(np.dot(np.array(v.normal),out))<-.15
        t=float(sm(.985,.885,np.array(z))); c=Vector((0,.01,max(z,.80))); d=Vector(out.tolist()); hit=T.ray_cast(c+d*.5,-d,.6)
        if hit[0] is not None and t>0:
            q=hit[0]+d*(.005 if inner else .017); v.co=v.co.lerp(Vector((q.x,q.y,z)),t*.96)
        u=float(sm(1.04,.90,np.array(z))); dd,ix=kd.query([v.co.x,v.co.y,v.co.z],k=6); w=1/(dd+.004)**2; w/=w.sum(); pw=(PW[ix]*w[:,None]).sum(0); r=np.zeros(len(bones))
        for b,a in zip(pb,pw): r[bones.index(b)]+=a
        W[i]=W[i]*(1-u)+r*u
    o.data.update(); return W
def setw(o,bones,W):
    if o.name.startswith('pants'): WT[o.name]=(np.array([v.co for v in o.data.vertices]),list(bones),W.copy())
    if o.name.startswith('top'): W=hug(o,bones,W)
    top=np.argsort(-W,1)[:,:4]; gs=[o.vertex_groups.new(name=b) for b in bones]
    for i in range(len(W)):
        w=W[i,top[i]]; w=w/w.sum()
        for j,x in zip(top[i],w):
            if x>.004: gs[j].add([i],float(x),'REPLACE')
def rigid(o,fn):
    me=o.data; names=sorted({fn(v.co) for v in me.vertices}); gs={n:o.vertex_groups.new(name=n) for n in names}
    for v in me.vertices: gs[fn(v.co)].add([v.index],1,'REPLACE')
LR=lambda n:(n+'_L',n+'_R')
for s in ('baggy','cargo','slim','wide','short'): weights(OBJ['pants_'+s],['hips',*LR('thigh'),*LR('shin')])
for s in ('hoodie','puffer','shell','tech','tee'): weights(OBJ['top_'+s],['hips','spine','chest',*LR('arm'),*LR('fore'),*LR('thigh'),*LR('shin')],dict(thigh=.06,shin=.02))
weights(OBJ['head'],['neck','head']); weights(OBJ['buff'],['chest','neck','head'],dict(chest=.06))
for n in ('hair','bommel','hs_locken','hs_kurz','hs_lang','hs_scheitel','chin','head_beanie','head_helmet','goggle_frame','goggle_lens','strap','strap_helmet'): rigid(OBJ[n],lambda c:'head')
weights(OBJ['gloves'],[*LR('fore'),*LR('hand')],dict(fore=.05,hand=.07))
weights(OBJ['arms'],['chest',*LR('arm'),*LR('fore')],dict(arm=.05,fore=.045)); weights(OBJ['legs'],[*LR('thigh'),*LR('shin')],dict(thigh=.05,shin=.04)); weights(OBJ['pads'],[*LR('thigh'),*LR('shin')],dict(thigh=.05,shin=.04))
weights(OBJ['belt'],['hips',*LR('thigh')],dict(hips=.17,thigh=.13)); weights(OBJ['bag'],['hips','spine','chest'],dict(hips=.16))
def bw(o):
    P=np.array([v.co for v in o.data.vertices]); k=sm(.13,.30,P[:,2]); L=P[:,0]>0; W=np.stack([k*L*.8,(1-k*.8)*L,k*~L*.8,(1-k*.8)*~L],1); setw(o,['shin_L','foot_L','shin_R','foot_R'],W)
bw(OBJ['boots']); bw(OBJ['shoes'])
for s in 'LR':
    rigid(OBJ['ski_'+s],lambda c:'ski_'+s); rigid(OBJ['bind_'+s],lambda c:'ski_'+s); rigid(OBJ['pole_'+s],lambda c:'pole_'+s)
# ---------- ambient occlusion in vertex colour
rng=np.random.default_rng(1); D=rng.normal(size=(40,3)); D/=np.linalg.norm(D,axis=1)[:,None]
for n,o in OBJ.items():
    me=o.data; bvh=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]); ca=me.color_attributes.new('Color','BYTE_COLOR','POINT')
    for v in me.vertices:
        N=v.normal; h=0;t=0
        for d in D:
            d=Vector(d); c=d.dot(N)
            if c<0: d=-d;c=-c
            t+=c
            r=bvh.ray_cast(v.co+N*.004,d,.16)
            if r[0] is None: h+=c
            else: h+=c*min(1,r[3]/.16)*.7
        a=(h/max(t,1e-6))**1.15; ca.data[v.index].color=(a,a,a,1)
    o.parent=rig; m=o.modifiers.new('Armature','ARMATURE'); m.object=rig
exec(open('/home/claude/ski/blender/anim.py').read())
