from math import sin,cos,pi,radians as rd
def Rx(a): c,s=cos(a),sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=cos(a),sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=cos(a),sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def E3(e): p,r,y=[rd(x) for x in e]; return Rz(y)@Rx(p)@Ry(r)   # pitch fwd+, roll left+, yaw left+
def nrm(v): return v/(np.linalg.norm(v)+1e-9)
def frame(a,b): a=nrm(a); b=nrm(b-a*(a@b)); return np.stack([a,b,np.cross(a,b)],1)
def slerp(A,B_,t):
    a=Matrix(A.tolist()).to_quaternion(); b=Matrix(B_.tolist()).to_quaternion(); return np.array(a.slerp(b,t).to_matrix())
DEF=dict(hips=(0,.045,.865),hr=(10,0,0),cr=(24,0,0),he=(3,0,0),fl=(.165,0,0),fr=(-.165,0,0),sl=(0,0,0),sr=(0,0,0),kl=(.12,0),kr=(-.12,0),
 hl=(.50,-.27,.95),hrr=(-.50,-.27,.95),el=(.25,.7,-.3),er=(-.25,.7,-.3),pl=(.25,.70,-.60),pr=(-.25,.70,-.60))
def P_(**k): d={a:np.array(b,float) for a,b in DEF.items()}; d.update({a:np.array(b,float) for a,b in k.items()}); return d
def ik(root,target,l1,l2,hint):
    d=target-root; L=np.linalg.norm(d); Lm=(l1+l2)*.997; 
    if L>Lm: d=d*Lm/L; L=Lm
    L=max(L,abs(l1-l2)+.02); u=nrm(d); a=(l1*l1-l2*l2+L*L)/(2*L); h=math.sqrt(max(1e-8,l1*l1-a*a)); n=nrm(hint-u*(hint@u)); return root+u*a+n*h, root+u*L, n
LT=np.linalg.norm(J['kn']-J['hip']);LS=np.linalg.norm(J['an']-J['kn']);LA=np.linalg.norm(J['el']-J['sh']);LF=np.linalg.norm(J['wr']-J['el'])
PKT=V(.178,-.040,.800)
def solve(p):
    Q={};X={}; H=E3(p['hr']);C=E3(p['cr']);HE=E3(p['he'])
    Q['hips']=H;X['hips']=p['hips']+0.
    Q['spine']=slerp(H,C,.5);X['spine']=X['hips']+H@(J['spine']-J['hips'])
    Q['chest']=C;X['chest']=X['spine']+Q['spine']@(J['chest']-J['spine'])
    Q['neck']=slerp(C,HE,.5);X['neck']=X['chest']+C@(J['neck']-J['chest'])
    Q['head']=HE;X['head']=X['neck']+Q['neck']@(J['head']-J['neck'])
    sb='bc' in p
    if sb: BQ=E3(p['br'])
    for s,k in (('L',1),('R',-1)):
        m=V(k,1,1); l=s.lower(); F=E3(p['s'+l]); base=p['f'+l]
        if sb and not (s=='R' and p['free'][0]>.5): F=BQ@Rz(rd(p['st'][0 if k>0 else 1])); base=p['bc']+BQ@V(.255*k,0,0)
        an=base+F@(J['an']*m-V(.165*k,0,0)); hip=X['hips']+H@(J['hip']*m-J['hips'])
        ho=F@V(0,-1,0)+H@V(0,-.6,0)+V(p['k'+l][0],p['k'+l][1],0)
        kn,an2,n=ik(hip,an,LT,LS,ho); off=an2-an
        t0=(J['kn']-J['hip'])*m;s0=(J['an']-J['kn'])*m; f0=V(0,-1,0)
        Q['thigh_'+s]=frame(kn-hip,n)@frame(t0,f0).T; X['thigh_'+s]=hip
        Q['shin_'+s]=frame(an2-kn,n)@frame(s0,f0).T; X['shin_'+s]=kn
        Q['foot_'+s]=F; X['foot_'+s]=an2; Q['ski_'+s]=F; X['ski_'+s]=base+off
        if 'bk' in p: Q['ski_'+s]=E3(p['bR']); X['ski_'+s]=p['bo']+0.
        sh=X['chest']+C@(J['sh']*m-J['chest']); tgt=p['hl' if s=='L' else 'hrr']; e=p['e'+l]
        if 'pk' in p: # hand in the trouser pocket: wrist sits on the hip, fingers point down into the cloth
            o=X['hips']+H@(PKT*m-J['hips']); tgt=o; e=C@V(.95*k,.75,-.10)
        # tgt is the grip, wrist sits a hand length before it
        w=tgt-nrm(tgt-sh)*.07; el,wr,n=ik(sh,w,LA,LF,e); a0=(J['el']-J['sh'])*m; b0=V(0,1,0)
        Q['arm_'+s]=frame(el-sh,n)@frame(a0,b0).T; X['arm_'+s]=sh
        Q['fore_'+s]=frame(wr-el,n)@frame(a0,b0).T; X['fore_'+s]=el
        pd=nrm(p['p'+l]) if 'pk' not in p else H@nrm(V(.75*k,.65,.05)); fa=nrm(wr-el); d=fa-pd*(fa@pd); 
        Q['hand_'+s]=slerp(Q['fore_'+s],frame(pd,d+1e-4)@frame(V(0,1,0),a0).T,.85); X['hand_'+s]=wr
        Q['pole_'+s]=Q['hand_'+s]; X['pole_'+s]=wr+Q['hand_'+s]@((J['hd']-J['wr'])*m)
    if sb: # both board bones carry the board; then turn the whole rider so that the nose points forward
        for s in 'LR': Q['ski_'+s]=BQ@Rz(pi/2); X['ski_'+s]=p['bc']+0.
        R=Rz(rd(p['yw'][0]))
        for n in Q: Q[n]=R@Q[n]; X[n]=R@X[n]
    return Q,X
ORDER=[b.name for b in ad.bones]
def key(p,fr):
    Q,X=solve(p); W={}
    for n in ORDER:
        M=np.eye(4); M[:3,:3]=Q[n]@REST[n][:3,:3]; M[:3,3]=X[n]; W[n]=M
        pr=B[n][2]; pb=rig.pose.bones[n]
        loc=np.linalg.inv(REST[n])@M if pr is None else np.linalg.inv(np.linalg.inv(REST[pr])@REST[n])@np.linalg.inv(W[pr])@M
        l,q,_=Matrix(loc.tolist()).decompose(); pb.rotation_mode='QUATERNION'
        if n in LASTQ and LASTQ[n].dot(q)<0: q.negate()
        LASTQ[n]=q.copy(); pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=fr)
        if pr is None or n.startswith('ski'): pb.location=l; pb.keyframe_insert('location',frame=fr)
LASTQ={}; CL={}
def lerp(a,b,t): return {k:a[k]+(b[k]-a[k])*t for k in a}
def clip(name,fn,dur,step=2):
    LASTQ.clear(); act=bpy.data.actions.new(name); act.use_fake_user=True
    if not rig.animation_data: rig.animation_data_create()
    rig.animation_data.action=act; n=max(1,round(dur*30/step))
    for i in range(n+1): key(fn(i/n),i*step)
    CL[name]=act
    b=name.replace('sb_','')
    if b in ('idle','ride','switch','carveL','carveR','powder'):
        def pf(u):
            p={k:v.copy() for k,v in fn(u).items()}; p['pk']=V(1,0,0)
            if b=='ride': p['hips'][2]+=.035; p['cr'][0]-=7; p['hr'][0]-=4
            return p
        clip(name[:-len(b)]+'pk_'+b,pf,dur,step)
def keys(name,ks,**kw):
    T=[k[0] for k in ks]; PP=[k[1] for k in ks]
    def fn(u):
        t=u*T[-1]; i=max(0,min(len(T)-2,int(np.searchsorted(T,t,'right'))-1)); f=(t-T[i])/(T[i+1]-T[i]); f=f*f*(3-2*f); return lerp(PP[i],PP[i+1],f)
    clip(name,fn,T[-1],**kw)
def breathe(base,amp=1,dur=2.4):
    def f(u):
        p={k:v.copy() for k,v in base.items()}; a=sin(u*2*pi)*amp; b=sin(u*2*pi+1.2)*amp
        p['hips'][2]+=.010*a; p['cr'][0]+=1.6*b; p['hl']+=V(.004,0,.014)*b; p['hrr']+=V(-.004,0,.014)*a; return p
    return f,dur
S=P_()
stand=P_(hips=(0,-.012,.952),hr=(0,0,0),cr=(2,0,0),he=(0,0,0),hl=(.37,-.20,.98),hrr=(-.37,-.20,.98),pl=(.12,.35,-.9),pr=(-.12,.35,-.9))
f,d=breathe(stand,1,3); 
def idle(u):
    p=f(u); w=sin(u*2*pi); p['hips'][0]+=.018*w; p['he'][2]+=14*sin(u*2*pi+.6); p['cr'][2]+=3*w; return p
clip('idle',idle,3)
f,d=breathe(S,1.7,1.2); clip('ride',f,d)
sw=P_(hips=(0,.02,.83),hr=(16,0,10),cr=(26,0,38),he=(2,0,96),hl=(.40,.12,1.0),hrr=(-.28,-.46,1.04),fr=(-.17,-.07,0),pl=(.3,.7,-.5),pr=(-.1,.8,-.5)); f,d=breathe(sw,1.5,1.2); clip('switch',f,d)
def carve(k): # k=+1 left
    a=dict(hips=(.15*k,.06,.70),hr=(20,16*k,4*k),cr=(40,-4*k,-9*k),he=(6,-6*k,16*k),sl=(0,27*k,0),sr=(0,27*k,0),
      hl=(.42+.06*k,-.40,.94-.10*k),hrr=(-.42+.06*k,-.40,.94+.10*k),pl=(.25,.8,-.4),pr=(-.25,.8,-.4))
    a['fl']=(.175+.01*k,-.07 if k>0 else .04,.0); a['fr']=(-.175+.01*k,.04 if k>0 else -.07,.0)
    inner='fl' if k>0 else 'fr'; v=list(a[inner]); v[2]=.05; a[inner]=tuple(v); return P_(**a)
f,d=breathe(carve(1),1,1.2); clip('carveL',f,d); f,d=breathe(carve(-1),1,1.2); clip('carveR',f,d)
tk=P_(hips=(0,.15,.60),hr=(37,0,0),cr=(72,0,0),he=(14,0,0),hl=(.12,-.62,.82),hrr=(-.12,-.62,.82),el=(.6,.2,-.6),er=(-.6,.2,-.6),pl=(.12,.97,.12),pr=(-.12,.97,.12)); f,d=breathe(tk,.8,1.0); clip('tuck',f,d)
bk=P_(hips=(0,.16,.70),hr=(12,0,0),cr=(30,0,0),he=(4,0,0),fl=(.27,.02,.02),fr=(-.27,.02,.02),sl=(0,14,-22),sr=(0,-14,22),kl=(-.05,0),kr=(.05,0),hl=(.48,-.36,.98),hrr=(-.48,-.36,.98)); f,d=breathe(bk,1,1); clip('brake',f,d)
pw=P_(hips=(0,.27,.66),hr=(-4,0,0),cr=(16,0,0),he=(-2,0,0),fl=(.13,-.02,.03),fr=(-.13,-.02,.03),sl=(-9,0,0),sr=(-9,0,0),hl=(.46,-.30,1.06),hrr=(-.46,-.30,1.06),pl=(.35,.7,-.3),pr=(-.35,.7,-.3)); f,d=breathe(pw,2.4,1.3); clip('powder',f,d)
wh=P_(hips=(0,.36,.84),hr=(-8,0,0),cr=(19,0,0),he=(0,0,0),fl=(.165,.055,.19),fr=(-.165,.055,.19),sl=(-21,0,0),sr=(-21,0,0),hl=(.60,-.28,1.14),hrr=(-.60,-.28,1.14),pl=(.6,.6,-.3),pr=(-.6,.6,-.3))
def wheel(u):
    p={k:v.copy() for k,v in wh.items()}; w=2*pi*u; a=1.8*sin(w); p['sl'][0]+=a;p['sr'][0]+=a;p['hips'][1]+=.02*sin(w+.8);p['cr'][0]+=3*sin(w+1);p['hl'][2]+=.07*sin(w);p['hrr'][2]-=.06*sin(w+.6);p['cr'][1]+=3*sin(w*1); return p
clip('wheelie',wheel,1.2)
cr=P_(hips=(0,.115,.68),hr=(22,0,0),cr=(42,0,0),he=(2,0,0),hl=(.46,-.30,.74),hrr=(-.46,-.30,.74),el=(.25,.7,-.2),er=(-.25,.7,-.2),pl=(.25,.8,-.45),pr=(-.25,.8,-.45)); f,d=breathe(cr,.6,.8); clip('crouch',f,d)
# ---- air: rotation centre about z=.95
airp=dict(hips=(0,.05,.94),hr=(15,0,0),cr=(24,0,0),he=(10,0,0),fl=(.15,.02,.17),fr=(-.15,.02,.17),sl=(-2,0,0),sr=(-2,0,0),hl=(.70,-.16,1.17),hrr=(-.70,-.16,1.17),el=(.1,.7,-.5),er=(-.1,.7,-.5),pl=(.6,.6,-.3),pr=(-.6,.6,-.3))
A_=P_(**airp); pop=P_(hips=(0,-.02,1.0),hr=(2,0,0),cr=(4,0,0),he=(-2,0,0),fl=(.15,0,.06),fr=(-.15,0,.06),sl=(12,0,0),sr=(12,0,0),hl=(.72,-.16,1.14),hrr=(-.72,-.16,1.14),el=(.2,.6,-.6),er=(-.2,.6,-.6))
keys('pop',[(0,cr),(.16,pop),(.45,A_)],step=1)
def aircl(u):
    p={k:v.copy() for k,v in A_.items()}; w=2*pi*u; p['hl']+=V(.03*sin(w),.05*cos(w),.05*sin(w)); p['hrr']+=V(.03*sin(w+1),.05*cos(w+2),.05*sin(w+2)); p['fl'][2]+=.015*sin(w);p['fr'][2]+=.015*sin(w+1.5); return p
clip('air',aircl,1.4)
def X(**k): d=dict(airp); d.update(k); return P_(**d)
def spin(k): # open style: the leading arm reaches round, the other one trails low, legs long and relaxed
    lead=(.66*k,.20,1.22); trail=(-.50*k,-.44,1.02)
    return X(hips=(0,.06,.93),cr=(22,8*k,32*k),hr=(15,3*k,10*k),he=(4,-3*k,66*k),hl=lead if k>0 else trail,hrr=lead if k<0 else trail,el=(.2,.5,-.6),er=(-.2,.5,-.6),
      fl=(.13,.05 if k>0 else -.02,.24),fr=(-.13,-.02 if k>0 else .05,.24),sl=(-5,7*k,3*k),sr=(-5,7*k,3*k),pl=(.6,.5,-.2),pr=(-.6,.5,-.2))
f,d=breathe(spin(1),.6,1); clip('spinL',f,d); f,d=breathe(spin(-1),.6,1); clip('spinR',f,d)
# flips are laid out: straight legs, open chest, arms wide
fl=X(hips=(0,.04,.965),hr=(13,0,0),cr=(24,0,0),he=(24,0,0),fl=(.13,.03,.035),fr=(-.13,.03,.035),sl=(4,0,0),sr=(4,0,0),kl=(.05,0),kr=(-.05,0),hl=(.74,-.10,1.28),hrr=(-.74,-.10,1.28),pl=(.8,.4,.1),pr=(-.8,.4,.1)); f,d=breathe(fl,.6,1); clip('flip',f,d)
fb=X(hips=(0,-.045,.965),hr=(-8,0,0),cr=(-13,0,0),he=(-30,0,0),fl=(.13,.045,.035),fr=(-.13,.045,.035),sl=(13,0,0),sr=(13,0,0),kl=(.05,0),kr=(-.05,0),hl=(.73,.02,1.40),hrr=(-.73,.02,1.40),pl=(.8,.3,.3),pr=(-.8,.3,.3)); f,d=breathe(fb,.6,1); clip('flipB',f,d)
# flip with a twist: skis crossed to an X in front of the boots, one above the other
def crossed(b,z): q={k:v.copy() for k,v in b.items()}; q['fl']=V(.175,.03,.125+z); q['fr']=V(-.175,.03,.045+z); q['sl'][1:]=(0,-37); q['sr'][1:]=(0,37); q['kl']=V(.10,0); q['kr']=V(-.10,0); return q
f,d=breathe(crossed(fl,.03),.6,1); clip('flipX',f,d); f,d=breathe(crossed(fb,.03),.6,1); clip('flipBX',f,d)
rd_=X(hips=(0,.07,.94),hr=(16,0,0),cr=(30,0,0),he=(22,0,0),fl=(.18,.0,.09),fr=(-.18,.0,.09),sl=(4,0,0),sr=(4,0,0),hl=(.68,-.24,1.14),hrr=(-.68,-.24,1.14),pl=(.6,.6,-.3),pr=(-.6,.6,-.3)); f,d=breathe(rd_,1,1); clip('ready',f,d)
def wind(k): return P_(hips=(0,.04,.98),hr=(4,0,-12*k),cr=(8,-5*k,-28*k),he=(-2,0,10*k),fl=(.15,0,.07),fr=(-.15,0,.07),sl=(10,0,0),sr=(10,0,0),hl=(.74,-.06,1.24) if k<0 else (.58,-.34,1.04),hrr=(-.74,-.06,1.24) if k>0 else (-.58,-.34,1.04),el=(.2,.6,-.6),er=(-.2,.6,-.6),pl=(.6,.5,-.3),pr=(-.6,.5,-.3))
for nm,k in (('popL',1),('popR',-1)): keys(nm,[(0,cr),(.14,wind(k)),(.46,spin(k))],step=1)
# grabs: hand target expressed on the ski (along: + = nose). Every grab has a base and a tweaked ("T") version that is eased in while it is held
def onski(base,eu,along,side,h=.035): return tuple(np.array(base,float)+E3(eu)@V(side,-along,h))
def grab(name,**k):
    gs=k.pop('g'); gs=gs if isinstance(gs,list) else [gs]; p=X(**k); hs=[]
    for hand,foot,al,sd in gs: h='hl' if hand=='l' else 'hrr'; hs.append(h); p[h]=np.array(onski(p['f'+foot],p['s'+foot],al,sd))
    q={a:v.copy() for a,v in p.items()}
    def fn(u):
        r={a:v.copy() for a,v in q.items()}; w=sin(2*pi*u); r['cr'][0]+=1.2*w
        for h in ('hl','hrr'):
            if h not in hs: r[h]+=V(.02*w,.05*w,.06*sin(2*pi*u+.8))
        return r
    clip(name,fn,1.2)
FR=dict(hl=(.66,.16,1.42),pl=(.65,.55,.35),el=(.4,.6,-.2)) # free left arm up and back
grab('safety',g=('r','r',.10,-.07),hips=(0,.09,.90),hr=(36,-10,0),cr=(58,-20,-10),he=(20,-4,16),fl=(.10,.04,.48),fr=(-.12,.0,.50),sl=(-6,-8,0),sr=(-6,-8,0),er=(-.7,.5,.1),pr=(-.75,.6,.25),**FR)
grab('safetyT',g=('r','r',.06,-.07),hips=(.02,.09,.92),hr=(34,-18,8),cr=(50,-30,-18),he=(14,-2,34),fl=(.02,-.08,.50),fr=(-.22,-.06,.54),sl=(-14,-24,-16),sr=(-14,-24,-16),er=(-.7,.5,.1),pr=(-.75,.6,.25),hl=(.62,.30,1.56),pl=(.5,.5,.6),el=(.4,.6,-.2))
grab('mute',g=('r','l',.26,.05),hips=(0,.11,.90),hr=(38,6,0),cr=(62,12,26),he=(22,0,-8),fl=(.09,-.04,.50),fr=(-.09,.0,.44),sl=(-12,0,-15),sr=(-8,0,15),kl=(.4,0),kr=(-.4,0),er=(-.6,-.4,.1),pr=(-.4,.2,.85),**FR)
grab('muteT',g=('r','l',.24,.05),hips=(0,.10,.92),hr=(34,10,6),cr=(54,18,38),he=(12,0,-22),fl=(.08,-.14,.56),fr=(-.06,.06,.40),sl=(-24,8,-28),sr=(-2,6,26),kl=(.5,0),kr=(-.5,0),er=(-.6,-.4,.1),hl=(.60,.34,1.54),pl=(.5,.5,.6),el=(.4,.6,-.2),pr=(-.4,.2,.85))
grab('japan',g=('r','l',-.06,.05),hips=(0,.04,.93),hr=(26,-8,0),cr=(50,-30,16),he=(14,-10,8),fl=(.02,.24,.54),fr=(-.15,-.08,.40),sl=(26,-16,0),sr=(-6,0,0),kl=(.5,-.3),er=(-.7,.1,.3),pr=(-.8,.4,.2),**FR)
grab('japanT',g=('r','l',-.10,.05),hips=(0,-.02,.95),hr=(10,-14,0),cr=(26,-36,12),he=(-8,-8,20),fl=(-.02,.34,.60),fr=(-.18,-.12,.34),sl=(40,-24,0),sr=(-4,-6,0),kl=(.5,-.5),er=(-.7,.3,.3),hl=(.62,-.20,1.64),pl=(.4,.4,.8),el=(.5,.4,-.4),pr=(-.8,.4,.2))
grab('tail',g=('r','r',-.60,-.03),hips=(0,-.02,.93),hr=(16,-6,-6),cr=(22,-22,-28),he=(6,-4,22),fl=(.14,-.04,.34),fr=(-.17,.14,.56),sl=(-4,0,0),sr=(48,0,0),er=(-.7,.4,.2),hl=(.64,-.20,1.40),pl=(.6,.5,.3),pr=(-.6,.5,.5))
grab('tailT',g=('r','r',-.62,-.03),hips=(0,-.06,.95),hr=(2,-8,-10),cr=(4,-24,-36),he=(-14,-4,34),fl=(.15,-.16,.34),fr=(-.17,.22,.62),sl=(-18,0,6),sr=(60,0,-4),er=(-.7,.4,.2),hl=(.60,-.34,1.56),pl=(.5,.3,.7),pr=(-.6,.5,.5))
grab('nose',g=('l','l',.70,.02),hips=(0,.19,.93),hr=(42,4,0),cr=(74,10,-10),he=(30,0,0),fl=(.12,.06,.46),fr=(-.14,.16,.36),sl=(-34,0,0),sr=(6,0,0),el=(.6,.2,.2),hrr=(-.66,.20,1.38),pl=(.7,.4,.5),pr=(-.6,.6,.4))
grab('noseT',g=('l','l',.70,.02),hips=(0,.21,.94),hr=(40,6,0),cr=(72,14,-16),he=(20,0,14),fl=(.10,-.02,.52),fr=(-.15,.26,.40),sl=(-44,0,-4),sr=(22,0,4),el=(.6,.2,.2),hrr=(-.62,.36,1.50),pl=(.7,.4,.5),pr=(-.5,.5,.7))
grab('truck',g=[('l','l',.62,.03),('r','r',.62,-.03)],hips=(0,.16,.93),hr=(38,0,0),cr=(66,0,0),he=(14,0,0),fl=(.12,-.06,.50),fr=(-.12,-.06,.50),sl=(-34,0,0),sr=(-34,0,0),el=(.8,.2,.1),er=(-.8,.2,.1),pl=(.8,.2,.5),pr=(-.8,.2,.5))
grab('truckT',g=[('l','l',.62,.03),('r','r',.62,-.03)],hips=(0,.20,.95),hr=(30,0,0),cr=(58,0,0),he=(-2,0,0),fl=(.16,-.20,.56),fr=(-.16,-.20,.56),sl=(-42,0,10),sr=(-42,0,-10),el=(.8,.2,.1),er=(-.8,.2,.1),pl=(.8,.2,.5),pr=(-.8,.2,.5))
def eagle(o,arm): return X(hips=(0,.04,.98),hr=(10,0,0),cr=(12,0,0),he=(-4,0,0),fl=(.20+.26*o,.02,.16+.08*o),fr=(-.20-.26*o,.02,.16+.08*o),sl=(-2,-16*o,10*o),sr=(-2,16*o,-10*o),kl=(.6,0),kr=(-.6,0),hl=(.70,-.06,1.30+.34*arm),hrr=(-.70,-.06,1.30+.34*arm),pl=(.7,.35,.55),pr=(-.7,.35,.55),el=(.3,.6,-.4),er=(-.3,.6,-.4))
f,d=breathe(eagle(.6,.4),.8,1.2); clip('eagle',f,d); f,d=breathe(eagle(1.25,1),.8,1.2); clip('eagleT',f,d)
keys('land',[(0,X(hips=(0,.05,.88),fl=(.17,0,.02),fr=(-.17,0,.02),sl=(0,0,0),sr=(0,0,0),hl=(.68,-.24,1.06),hrr=(-.68,-.24,1.06))),(.17,P_(hips=(0,.165,.47),hr=(34,0,0),cr=(54,0,0),he=(4,0,0),fl=(.18,0,0),fr=(-.18,0,0),hl=(.60,-.40,.62),hrr=(-.60,-.40,.62),el=(.2,.6,-.1),er=(-.2,.6,-.1))),(.32,P_(hips=(0,.160,.50),hr=(32,0,0),cr=(51,0,0),he=(3,0,0),fl=(.18,0,0),fr=(-.18,0,0),hl=(.58,-.38,.66),hrr=(-.58,-.38,.66),el=(.2,.6,-.1),er=(-.2,.6,-.1))),(.85,S)],step=1)
rl=P_(hips=(0,.10,.64),hr=(16,0,0),cr=(26,0,0),he=(6,0,0),fl=(.23,-.02,0),fr=(-.23,-.02,0),kl=(.3,0),kr=(-.3,0),hl=(.66,-.16,1.10),hrr=(-.66,-.16,1.10),pl=(.5,.7,.1),pr=(-.5,.7,.1))
def rail(u):
    p={k:v.copy() for k,v in rl.items()}; w=2*pi*u; p['cr'][1]+=5*sin(w); p['hl'][2]+=.07*sin(w); p['hrr'][2]-=.07*sin(w); p['hips'][0]+=.015*sin(w+1); p['cr'][2]+=55; p['hr'][2]+=18; p['he'][2]+=86
    R=Rz(rd(50)); 
    for h in ('hl','hrr'): p[h]=R@p[h]
    return p
clip('rail',rail,1.1)
keys('push',[(0,P_(hips=(0,.02,.86),cr=(20,0,0),hr=(10,0,0),hl=(.32,-.55,1.22),hrr=(-.32,-.55,1.22),pl=(.1,.1,-1),pr=(-.1,.1,-1))),(.35,P_(hips=(0,.12,.74),cr=(58,0,0),hr=(26,0,0),he=(16,0,0),hl=(.34,.10,.74),hrr=(-.34,.10,.74),pl=(.15,.85,-.5),pr=(-.15,.85,-.5))),(.55,P_(hips=(0,.10,.78),cr=(50,0,0),hl=(.36,.36,.86),hrr=(-.36,.36,.86),pl=(.15,.98,.1),pr=(-.15,.98,.1))),(.9,P_(hips=(0,.02,.86),cr=(20,0,0),hr=(10,0,0),hl=(.32,-.55,1.22),hrr=(-.32,-.55,1.22),pl=(.1,.1,-1),pr=(-.1,.1,-1)))])
def flail(u):
    w=2*pi*u; return X(cr=(8+14*sin(w),12*cos(w),16*sin(w)),hr=(0,8*sin(w),0),he=(-10+10*sin(w+1),0,10*cos(w)),hl=(.48+.12*cos(w),-.1+.38*sin(w),1.45+.34*cos(w)),hrr=(-.48-.12*cos(w+2.2),-.1+.38*sin(w+2.2),1.45+.34*cos(w+2.2)),
      fl=(.22,-.26*sin(w),.30+.10*cos(w)),fr=(-.24,.26*sin(w),.30+.10*sin(w)),sl=(-28*sin(w),12,10),sr=(28*sin(w),-12,-12),pl=(.5,.5*cos(w),.7*sin(w)),pr=(-.5,.5*sin(w),.7*cos(w)))
clip('flail',flail,.8)
shk=lambda a:P_(hips=(0,.0,.93),hr=(3,0,0),cr=(10,0,10*a),he=(16,10*a,38*a),hl=(.42,-.2,.96),hrr=(-.42,-.2,.96),pl=(.12,.35,-.9),pr=(-.12,.35,-.9))
D=dict(pl=(.3,.9,.05),pr=(-.3,.9,.05)); G=dict(el=(.6,.6,.3),er=(-.6,.6,.3))
sq=P_(hips=(0,.14,.36),hr=(30,0,0),cr=(58,0,0),he=(10,0,0),hl=(.34,-.36,.10),hrr=(-.34,-.36,.10),fl=(.19,0,0),fr=(-.19,0,0),sl=(14,0,0),sr=(14,0,0),kl=(.5,0),kr=(-.5,0),**D,**G)
half=P_(hips=(0,.12,.66),hr=(34,0,0),cr=(56,0,0),he=(14,0,0),hl=(.23,-.20,.60),hrr=(-.23,-.20,.60),pl=(.2,.9,-.2),pr=(-.2,.9,-.2))
end=[(0,sq),(.55,half),(1.0,stand),(1.2,shk(1)),(1.38,shk(-1)),(1.56,shk(.7)),(1.9,stand)]
back=P_(hips=(0,.62,.13),hr=(-84,0,0),cr=(-80,0,0),he=(-58,0,0),hl=(.70,.98,.08),hrr=(-.62,1.22,.08),fl=(.24,-.14,.08),fr=(-.22,-.10,.08),sl=(-70,0,18),sr=(-70,0,-22),pl=(.9,.3,0),pr=(-.9,.3,0),el=(.5,0,.2),er=(-.5,0,.2))
sit0=P_(hips=(0,.55,.13),hr=(-50,0,0),cr=(-22,6,0),he=(10,0,0),hl=(.34,.92,.10),hrr=(-.34,.92,.10),fl=(.20,-.05,.03),fr=(-.20,-.03,.03),sl=(-38,0,10),sr=(-38,0,-10),pl=(.8,.5,0),pr=(-.8,.5,0),el=(.3,1,.2),er=(-.3,1,.2))
sit=P_(hips=(0,.44,.14),hr=(-18,0,0),cr=(24,0,0),he=(26,0,0),hl=(.30,.62,.10),hrr=(-.30,.62,.10),fl=(.19,0,0),fr=(-.19,0,0),sl=(-4,0,8),sr=(-4,0,-8),pl=(.7,.6,0),pr=(-.7,.6,0),el=(.3,1,.3),er=(-.3,1,.3),kl=(.3,0),kr=(-.3,0))
def seq(st,t0): return st+[(t0+t,p) for t,p in end]
keys('getupBack',seq([(0,back),(.5,back),(1.0,sit0),(1.45,sit)],2.0))
belly=P_(hips=(0,.42,.13),hr=(88,0,0),cr=(86,0,0),he=(60,0,30),hl=(.46,-.42,.07),hrr=(-.50,-.22,.07),fl=(.20,1.22,.12),fr=(-.24,1.18,.12),sl=(78,0,0),sr=(78,0,0),pl=(.5,-.8,0),pr=(-.7,-.6,0),el=(1,.3,.1),er=(-1,.3,.1),kl=(.3,0),kr=(-.3,0))
pushu=P_(hips=(0,.46,.36),hr=(78,0,0),cr=(62,0,0),he=(30,0,0),hl=(.30,-.06,.08),hrr=(-.30,-.06,.08),fl=(.19,1.02,.13),fr=(-.19,1.02,.13),sl=(80,0,0),sr=(80,0,0),pl=(.8,-.4,0),pr=(-.8,-.4,0),el=(.8,.5,.1),er=(-.8,.5,.1))
kneel=P_(hips=(0,.34,.44),hr=(34,0,0),cr=(52,0,0),he=(22,0,0),hl=(.22,-.22,.42),hrr=(-.30,-.10,.10),fl=(.19,0,0),fr=(-.19,.62,.12),sl=(0,0,0),sr=(70,0,0),pl=(.3,.9,0),pr=(-.8,.4,0),kr=(0,-.3))
keys('getupBelly',seq([(0,belly),(.5,belly),(1.05,pushu),(1.6,kneel)],2.15))
def cheer(u):
    w=2*pi*u; a=.5+.5*sin(w*2); return P_(hips=(0,.02,.86+.04*a),hr=(2,0,0),cr=(-6,0,8*sin(w)),he=(-14,0,0),hl=(.34,-.12,1.86+.09*a),hrr=(-.34,-.12,1.86+.09*a),pl=(.5,.2,.8),pr=(-.5,.2,.8),el=(1,0,0),er=(-1,0,0))
sit=P_(hips=(0,.02,.60),hr=(-6,0,0),cr=(3,0,0),he=(4,0,0),fl=(.15,-.42,.06),fr=(-.15,-.42,.06),sl=(4,0,2),sr=(4,0,-2),kl=(.1,0),kr=(-.1,0),hl=(.20,-.30,.84),hrr=(-.20,-.30,.84),pl=(.1,.25,-.95),pr=(-.1,.25,-.95))
def sitf(u):
    p={k:v.copy() for k,v in sit.items()}; w=2*pi*u; p['he'][2]+=26*sin(w); p['he'][0]+=5*sin(2*w); p['sl'][0]+=5*sin(w*2);p['sr'][0]+=5*sin(w*2+1.3);p['cr'][1]+=2*sin(w); return p
clip('sit',sitf,6)
clip('cheer',cheer,1.6)
def walk(u,carry=0):
    w=2*pi*u; c,s_=cos(w),sin(w); st=.31
    def ft(p): # p=phase: stance moves back, swing lifts forward
        q=(p%1); 
        if q<.55: t=q/.55; return -st+2*st*t,0.,(-9 if t<.15 else 0)+ (20*max(0,(t-.75)/.25))
        t=(q-.55)/.45; return st-2*st*(t*t*(3-2*t)),.15*sin(pi*t),24*(1-t)-14*t
    ly,lz,lp=ft(u); ry,rz,rp=ft(u+.5)
    p=P_(hips=(.018*s_,0,.925+.016*cos(2*w)),hr=(5,2.5*s_,-5*c),cr=(9,-2*s_,7*c),he=(2,0,0),fl=(.135,ly,lz),fr=(-.135,ry,rz),sl=(lp,0,5),sr=(rp,0,-5),hl=(.36,-.10+.20*c,.90+.03*abs(c)),hrr=(-.36,-.10-.20*c,.90+.03*abs(c)),pl=(.10,.70,-.62),pr=(-.10,.70,-.62))
    if carry: p['hrr']=V(-.27,-.27,1.16); p['pr']=V(-.5,.5,-.7); p['cr']=V(5,0,3*c)
    return p
clip('walk',lambda u:walk(u),1.0); clip('carry',lambda u:walk(u,1),1.0)
def run(u,carry=0):
    w=2*pi*u; c,s_=cos(w),sin(w)
    def ft(p):
        q=p%1
        if q<.36: t=q/.36; return -.34+.80*t,0.,(-10+10*min(1,t/.3))+34*max(0,(t-.6)/.4)
        t=(q-.36)/.64; e=t*t*(3-2*t); return .46-.80*e,.04*sin(pi*t)+.34*sin(pi*min(1,t*1.25))**1.5*(1-.35*t),34+34*sin(pi*min(1,t*1.5))-78*e+34*e*e
    ly,lz,lp=ft(u); ry,rz,rp=ft(u+.5); b=cos(2*w-1.1)
    p=P_(hips=(.014*s_,-.02,.900+.032*b),hr=(13,3*s_,-9*c),cr=(20,-3*s_,13*c),he=(2,0,0),fl=(.12,ly,lz),fr=(-.12,ry,rz),sl=(lp,0,3),sr=(rp,0,-3),hl=(.34,-.16+.30*c,1.04-.06*c),hrr=(-.34,-.16-.30*c,1.04+.06*c),pl=(.12,.90,-.35),pr=(-.12,.90,-.35))
    if carry: p['hrr']=V(-.27,-.30,1.14); p['pr']=V(-.5,.5,-.7); p['cr']=V(15,0,5*c)
    return p
clip('run',lambda u:run(u),.8,step=1); clip('runcarry',lambda u:run(u,1),.8,step=1)
hold=P_(**{k:tuple(v) for k,v in stand.items()}); hold['hrr']=V(-.27,-.27,1.16); hold['pr']=V(-.5,.5,-.7); f2,d2=breathe(hold,1,3); clip('hold',f2,d2)
low=P_(hips=(0,.20,.60),hr=(42,0,0),cr=(84,0,0),he=(40,0,0),hl=(.26,-.46,.40),hrr=(-.16,-.58,.12),fl=(.17,-.06,0),fr=(-.17,.12,0),sr=(18,0,0),pl=(.2,.9,-.1),pr=(-.7,.6,.1))
keys('pickup',[(0,stand),(.42,low),(.62,low),(1.1,hold)])
stp=P_(hips=(0,.02,.90),hr=(12,0,0),cr=(34,0,0),he=(46,0,0),fl=(.165,-.03,.16),sl=(16,0,0),hl=(.46,-.26,.92),hrr=(-.46,-.26,.92),pl=(.2,.1,-1),pr=(-.2,.1,-1)); stp2=P_(**{k:tuple(v) for k,v in stp.items()}); stp2['fl']=V(.165,0,0);stp2['sl']=V(0,0,0);stp2['fr']=V(-.165,-.03,.16);stp2['sr']=V(16,0,0)
both=P_(**{k:tuple(v) for k,v in stp2.items()}); both['fr']=V(-.165,0,0);both['sr']=V(0,0,0)
keys('stepin',[(0,both),(.3,stp),(.52,both),(.8,stp2),(1.02,both),(1.4,stand)])

# ------------------------------------------------------------------ snowboard, body frame: left foot = front, nose at +x, toe edge at -y
SBB=dict(bc=(0,0,0),br=(0,0,0),st=(17,-9),yw=(-90,),free=(0,),hips=(-.02,.06,.79),hr=(15,0,14),cr=(27,-3,28),he=(2,0,74),kl=(.45,0),kr=(-.45,0),
 hl=(.60,-.12,.99),hrr=(-.54,-.16,.95),el=(.2,.7,-.5),er=(-.2,.7,-.5),pl=(.6,.5,-.45),pr=(-.6,.5,-.45))
def B_(**k): d=dict(SBB); d.update(k); return P_(**d)
def sb(name,p,a=1,d=1.2): f,t=breathe(p,a,d); clip('sb_'+name,f,t)
Bs=B_()
bi=B_(hips=(0,.02,.885),hr=(4,0,10),cr=(8,0,14),he=(0,0,40),hl=(.42,-.14,.95),hrr=(-.42,-.14,.95),pl=(.2,.35,-.9),pr=(-.2,.35,-.9))
def bidle(u):
    p={k:v.copy() for k,v in bi.items()}; w=2*pi*u; p['hips'][0]+=.02*sin(w); p['he'][2]+=20*sin(w+.6); p['cr'][2]+=4*sin(w); p['hips'][2]+=.006*sin(2*w); return p
clip('sb_idle',bidle,3)
sb('ride',Bs,1.6)
sb('switch',B_(hips=(.02,.06,.79),hr=(15,0,-14),cr=(27,3,-28),he=(2,0,-74),hl=(.54,-.16,.95),hrr=(-.60,-.12,.99)),1.5)
# heel side turn (to the left) and toe side turn (to the right)
sb('carveL',B_(bc=(0,.02,.055),br=(-27,0,0),hips=(-.02,.36,.60),hr=(14,0,14),cr=(38,-2,26),he=(4,0,66),hl=(.64,-.20,.96),hrr=(-.58,-.22,.92)))
sb('carveR',B_(bc=(0,.02,.055),br=(27,0,0),hips=(-.02,-.16,.68),hr=(-6,0,14),cr=(10,0,30),he=(6,0,70),hl=(.66,-.16,.86),hrr=(-.58,.10,1.08)))
sb('tuck',B_(hips=(-.04,.12,.58),hr=(30,0,22),cr=(58,0,40),he=(16,0,72),hl=(.44,-.40,.66),hrr=(-.46,.06,.74)),.8)
# riding crosswise: heel edge with the face downhill, toe edge with the back downhill (looking over the shoulder)
sb('side',B_(bc=(0,.015,.035),br=(-13,0,0),hips=(0,.17,.80),hr=(8,0,0),cr=(14,0,2),he=(4,0,0),hl=(.37,-.10,.90),hrr=(-.37,-.10,.90),pl=(.12,.45,-.85),pr=(-.12,.45,-.85)),1.3,2)
sb('sideT',B_(bc=(0,.015,.035),br=(13,0,0),hips=(0,-.10,.80),hr=(2,0,10),cr=(6,0,30),he=(6,0,84),hl=(.46,-.04,.96),hrr=(-.48,-.10,.96),pl=(.3,.5,-.7),pr=(-.3,.5,-.7)),1.3,2)
sb('brake',B_(yw=(-8,),bc=(0,.02,.06),br=(-27,0,0),hips=(0,.38,.60),hr=(16,0,0),cr=(42,0,0),he=(8,0,0),hl=(.66,-.24,.98),hrr=(-.66,-.24,.98)),1,1)
sb('powder',B_(bc=(0,0,.05),br=(0,-9,0),hips=(-.17,.10,.70),hr=(14,-4,16),cr=(26,-12,30),he=(2,0,72),hl=(.62,-.06,1.12),hrr=(-.64,-.10,.92)),2.2,1.3)
wb=B_(bc=(0,0,.165),br=(0,-19,0),hips=(-.27,.06,.86),hr=(12,-8,14),cr=(20,-14,26),he=(2,4,70),hl=(.54,-.10,1.26),hrr=(-.80,-.12,1.02))
def bwheel(u):
    p={k:v.copy() for k,v in wb.items()}; w=2*pi*u; p['br'][1]+=1.6*sin(w); p['hips'][0]+=.015*sin(w+.8); p['hl'][2]+=.07*sin(w); p['hrr'][2]-=.06*sin(w+.6); return p
clip('sb_wheelie',bwheel,1.2)
bcr=B_(hips=(-.02,.13,.60),hr=(26,0,14),cr=(44,0,26),he=(6,0,72),hl=(.58,-.20,.72),hrr=(-.54,-.22,.70)); sb('crouch',bcr,.6,.8)
kick=lambda x,y,z,q,hx,c:B_(free=(1,),st=(17,0),fr=(x,y,z),sr=(q,0,0),hips=(hx,.03,.80),hr=(14,0,24),cr=(c,0,40),he=(2,0,66),hl=(.60,-.22,1.02),hrr=(-.50,-.26,1.00))
keys('sb_push',[(0,kick(-.16,-.30,.10,4,.06,26)),(.2,kick(-.06,-.30,.02,0,.07,34)),(.55,kick(-.62,-.30,.02,20,.10,30)),(.72,kick(-.60,-.30,.16,30,.10,24)),(.95,kick(-.16,-.30,.10,4,.06,26))])
bair=dict(bc=(0,-.02,.24),hips=(0,.06,.93),hr=(18,0,10),cr=(26,0,20),he=(10,0,62),hl=(.74,-.06,1.18),hrr=(-.72,-.08,1.14),pl=(.8,.4,-.1),pr=(-.8,.4,-.1))
def BX(**k): d=dict(bair); d.update(k); return B_(**d)
BA=BX(); bpop=B_(bc=(0,0,.08),br=(0,-12,0),hips=(-.03,0,1.0),hr=(2,0,10),cr=(6,0,16),he=(0,0,66),hl=(.74,-.08,1.16),hrr=(-.72,-.10,1.10))
keys('sb_pop',[(0,bcr),(.16,bpop),(.45,BA)],step=1)
def bairc(u):
    p={k:v.copy() for k,v in BA.items()}; w=2*pi*u; p['hl']+=V(.02*sin(w),.05*cos(w),.05*sin(w)); p['hrr']+=V(.02*sin(w+1),.05*cos(w+2),.05*sin(w+2)); p['bc'][2]+=.015*sin(w); p['br'][1]+=3*sin(w+1); return p
clip('sb_air',bairc,1.4)
def bspin(k): return BX(bc=(0,-.02,.32),br=(-4,0,5*k),hr=(20,0,10+8*k),cr=(30,4*k,18+34*k),he=(4,0,40+46*k if k>0 else -34),hl=(.62,.14,1.16) if k>0 else (.46,-.50,1.06),hrr=(-.46,-.50,1.04) if k>0 else (-.62,.16,1.18))
sb('spinL',bspin(1),.6,1); sb('spinR',bspin(-1),.6,1)
def bwind(k): return B_(bc=(0,0,.08),br=(0,-8,0),hips=(0,.02,.97),hr=(6,0,10-10*k),cr=(10,0,16-30*k),he=(0,0,60),hl=(.60,-.36,1.06) if k>0 else (.70,.10,1.20),hrr=(-.70,.10,1.18) if k>0 else (-.56,-.36,1.04))
for nm,k in (('popL',1),('popR',-1)): keys('sb_'+nm,[(0,bcr),(.14,bwind(k)),(.46,bspin(k))],step=1)
sb('flip',BX(bc=(0,.0,.045),br=(4,0,0),hips=(0,.03,.925),hr=(12,0,4),cr=(22,0,8),he=(22,0,20),hl=(.76,-.06,1.26),hrr=(-.76,-.06,1.26)),.6,1)
sb('flipB',BX(bc=(0,.03,.045),br=(8,0,0),hips=(0,-.05,.925),hr=(-8,0,4),cr=(-14,0,8),he=(-26,0,16),hl=(.74,.06,1.38),hrr=(-.74,.06,1.38)),.6,1)
sb('ready',BX(bc=(0,-.01,.11),hips=(-.01,.07,.92),hr=(18,0,14),cr=(32,0,24),he=(22,0,62),hl=(.70,-.16,1.10),hrr=(-.68,-.18,1.06)))
def bgrab(name,**k):
    gs=k.pop('g'); p=BX(**k); hs=[]
    for hand,al,sd in gs: h='hl' if hand=='l' else 'hrr'; hs.append(h); p[h]=p['bc']+E3(p['br'])@V(al,-sd,.02)
    def fn(u):
        q={a:v.copy() for a,v in p.items()}; w=sin(2*pi*u); q['cr'][0]+=1.2*w
        for h in ('hl','hrr'):
            if h not in hs: q[h]+=V(.02*w,.05*w,.06*sin(2*pi*u+.8))
        return q
    clip('sb_'+name,fn,1.2)
UL=dict(hl=(.66,.26,1.44),el=(.4,.6,-.2),pl=(.6,.5,.4)); UR=dict(hrr=(-.66,.26,1.42),er=(-.4,.6,-.2),pr=(-.6,.5,.4))
# indy: back hand, toe edge between the feet
bgrab('safety',g=[('r',-.04,.14)],bc=(0,-.04,.50),br=(-10,4,0),hips=(0,.10,.90),hr=(40,0,8),cr=(64,-10,4),he=(24,0,50),er=(-.6,-.1,.3),pr=(-.2,-.2,-.9),**UL)
bgrab('safetyT',g=[('r',-.04,.14)],bc=(-.08,-.10,.52),br=(-18,16,-18),hips=(0,.12,.92),hr=(34,0,14),cr=(58,-14,16),he=(14,0,66),er=(-.6,-.1,.3),pr=(-.2,-.2,-.9),hl=(.64,.36,1.56),el=(.4,.6,-.2),pl=(.5,.4,.7))
# mute: front hand, toe edge
bgrab('mute',g=[('l',.08,.14)],bc=(0,-.04,.50),br=(-10,-4,0),hips=(0,.10,.90),hr=(40,0,-4),cr=(64,10,-12),he=(22,0,48),el=(.6,-.1,.3),pl=(.2,-.2,-.9),**UR)
bgrab('muteT',g=[('l',.08,.14)],bc=(.06,-.08,.52),br=(-18,-18,16),hips=(0,.12,.92),hr=(34,0,-8),cr=(58,16,-24),he=(14,0,40),el=(.6,-.1,.3),pl=(.2,-.2,-.9),hrr=(-.62,.38,1.54),er=(-.4,.6,-.2),pr=(-.5,.4,.7))
# japan: front hand on the toe edge, board pulled up behind the back
bgrab('japan',g=[('l',.16,.14)],bc=(-.02,.16,.46),br=(34,-8,8),hips=(0,.0,.94),hr=(20,0,0),cr=(48,18,-14),he=(6,0,54),el=(.7,.2,.2),pl=(.4,-.2,-.8),kl=(.3,-.4),kr=(-.3,-.4),**UR)
bgrab('japanT',g=[('l',.16,.14)],bc=(-.06,.28,.52),br=(56,-14,16),hips=(0,-.08,.96),hr=(4,0,0),cr=(28,24,-14),he=(-12,0,60),el=(.7,.3,.2),pl=(.4,-.2,-.8),kl=(.2,-.6),kr=(-.2,-.6),hrr=(-.52,.40,1.56),er=(-.4,.6,-.2),pr=(-.4,.4,.8))
bgrab('tail',g=[('r',-.72,.04)],bc=(.12,-.04,.46),br=(-4,24,0),hips=(0,.06,.92),hr=(24,-8,12),cr=(40,-30,24),he=(8,0,62),er=(-.6,.5,.2),pr=(-.7,0,-.6),**UL)
bgrab('tailT',g=[('r',-.72,.04)],bc=(.20,-.10,.48),br=(-8,36,-10),hips=(.02,.05,.94),hr=(16,-12,16),cr=(26,-36,30),he=(-2,0,74),er=(-.6,.5,.2),pr=(-.7,0,-.6),hl=(.66,.20,1.60),el=(.4,.6,-.2),pl=(.5,.3,.8))
bgrab('nose',g=[('l',.72,.04)],bc=(-.12,-.04,.46),br=(-4,-24,0),hips=(0,.06,.92),hr=(24,8,8),cr=(40,30,0),he=(10,0,58),el=(.6,.5,.2),pl=(.7,0,-.6),**UR)
bgrab('noseT',g=[('l',.72,.04)],bc=(-.20,-.10,.48),br=(-8,-36,10),hips=(-.02,.05,.94),hr=(16,12,2),cr=(26,36,-6),he=(0,0,56),el=(.6,.5,.2),pl=(.7,0,-.6),hrr=(-.66,.20,1.60),er=(-.4,.6,-.2),pr=(-.5,.3,.8))
# method: front hand on the heel edge, board swung up behind
bgrab('truck',g=[('l',.12,-.14)],bc=(-.04,.20,.48),br=(40,-4,6),hips=(0,.0,.94),hr=(16,0,6),cr=(28,12,10),he=(0,0,66),el=(.7,.5,.1),pl=(.3,.3,-.9),kl=(.2,-.5),kr=(-.2,-.5),**UR)
bgrab('truckT',g=[('l',.12,-.14)],bc=(-.10,.36,.60),br=(66,-12,18),hips=(0,-.10,.97),hr=(-4,0,6),cr=(4,16,14),he=(-18,0,72),el=(.7,.6,.1),pl=(.3,.3,-.9),kl=(.1,-.8),kr=(-.1,-.8),hrr=(-.58,.10,1.66),er=(-.4,.6,-.2),pr=(-.4,.2,.9))
# stalefish: back hand reaches behind the back knee to the heel edge
bgrab('eagle',g=[('r',-.04,-.14)],bc=(0,-.10,.50),br=(-12,4,0),hips=(0,.10,.90),hr=(34,-6,10),cr=(48,-22,24),he=(12,0,60),er=(-.5,.8,.1),pr=(-.2,.3,-.9),**UL)
bgrab('eagleT',g=[('r',-.04,-.14)],bc=(-.02,-.24,.56),br=(-28,14,-14),hips=(0,.12,.92),hr=(24,-8,16),cr=(34,-28,32),he=(2,0,72),er=(-.5,.8,.1),pr=(-.2,.3,-.9),hl=(.62,.30,1.60),el=(.4,.6,-.2),pl=(.5,.4,.7))
bl=lambda z,c,h:B_(hips=(-.01,.15,z),hr=(32,0,12),cr=(c,0,24),he=(6,0,66),hl=(.66,-.28,h),hrr=(-.62,-.30,h-.03))
keys('sb_land',[(0,BX(bc=(0,0,.02),hips=(0,.06,.86),hl=(.70,-.18,1.04),hrr=(-.68,-.2,1.02))),(.17,bl(.47,54,.64)),(.32,bl(.50,51,.68)),(.85,Bs)],step=1)
# board slide: board across the rail, body faces along it
def brail(u):
    w=2*pi*u; return B_(st=(15,-15),hips=(.015*sin(w+1),.12,.62),hr=(18,0,0),cr=(34,5*sin(w),6*sin(w)),he=(4,0,0),hl=(.72,-.14,1.04+.07*sin(w)),hrr=(-.72,-.14,1.04-.07*sin(w)),pl=(.8,.5,0),pr=(-.8,.5,0))
clip('sb_rail',brail,1.1)
def bfl(u):
    w=2*pi*u; return BX(bc=(.05*sin(w),-.02,.34),br=(16*sin(w),14*cos(w),0),cr=(10+12*sin(w),12*cos(w),14),he=(-8,0,30),hl=(.60,-.1+.34*sin(w),1.40+.32*cos(w)),hrr=(-.60,-.1+.34*sin(w+2.2),1.40+.32*cos(w+2.2)),pl=(.5,.5*cos(w),.7*sin(w)),pr=(-.5,.5*sin(w),.7*cos(w)))
clip('sb_flail',bfl,.8)

# wheelie with a grab: O = both hands on the tips, U = one hand back on the tail
def wgrab(name,p,hs):
    def fn(u):
        q={k:v.copy() for k,v in p.items()}; w=2*pi*u; a=1.3*sin(w); q['sl'][0]+=a;q['sr'][0]+=a;q['hips'][1]+=.015*sin(w+.8);q['cr'][0]+=1.5*sin(w+1)
        for hand,foot,al,sd in hs: q['hl' if hand=='l' else 'hrr']=np.array(onski(q['f'+foot],q['s'+foot],al,sd))
        if len(hs)<2: q['hl']+=V(.02*sin(w),.04*cos(w),.06*sin(w))
        return q
    clip(name,fn,1.2)
wgrab('wheelieO',P_(hips=(0,.40,.63),hr=(26,0,0),cr=(60,0,0),he=(6,0,0),fl=(.15,.055,.315),fr=(-.15,.055,.315),sl=(-37,0,0),sr=(-37,0,0),kl=(.35,0),kr=(-.35,0),el=(.7,.3,-.2),er=(-.7,.3,-.2),pl=(.8,.2,.5),pr=(-.8,.2,.5)),[('l','l',.56,.03),('r','r',.56,-.03)])
wgrab('wheelieU',P_(hips=(0,.40,.45),hr=(8,-4,-12),cr=(18,-30,-40),he=(4,-4,30),fl=(.165,.055,.19),fr=(-.165,.055,.19),sl=(-21,0,0),sr=(-21,0,0),hl=(.60,-.34,1.16),el=(.4,.6,-.3),pl=(.6,.5,.3),er=(-.8,.3,.2),pr=(-.7,.5,-.2)),[('r','r',-.50,-.045)])
def bwgrab(name,p,hand,al,sd):
    def fn(u):
        q={k:v.copy() for k,v in p.items()}; w=2*pi*u; q['br'][1]+=1.3*sin(w); q['hips'][0]+=.012*sin(w+.8); h='hl' if hand=='l' else 'hrr'; o='hrr' if hand=='l' else 'hl'
        q[h]=q['bc']+E3(q['br'])@V(al,-sd,.02); q[o]+=V(.02*sin(w),.04*cos(w),.06*sin(w)); return q
    clip('sb_'+name,fn,1.2)
bwgrab('wheelieO',B_(bc=(0,0,.185),br=(0,-25,0),hips=(-.16,.12,.60),hr=(26,10,10),cr=(46,36,0),he=(8,0,62),el=(.6,.5,.2),pl=(.7,0,-.6),hrr=(-.78,.10,1.16),er=(-.4,.6,-.3),pr=(-.6,.5,.2)),'l',.64,.05)
bwgrab('wheelieU',B_(bc=(0,0,.165),br=(0,-19,0),hips=(-.34,.12,.52),hr=(16,-10,14),cr=(26,-34,28),he=(6,0,66),er=(-.6,.5,.2),pr=(-.7,0,-.6),hl=(.48,-.06,1.22),el=(.4,.6,-.3),pl=(.6,.5,.3)),'r',-.62,.05)
rig.animation_data.action=None
for pb in rig.pose.bones: pb.matrix_basis.identity()
# ---------- mountain bike: grips and pedals belong to the bike, the rider follows. bo = ground point under the cranks
AX=nrm(V(0,.438,.899)); AP=V(0,-.74,.34); BBK=V(0,0,.34)
def rodr(v,ax,a): return v*cos(a)+np.cross(ax,v)*sin(a)+ax*(ax@v)*(1-cos(a))
def K_(bo=(0,0,0),br=(0,0,0),st=0,cr_=0,hips=(0,.17,.955),hr=(30,0,0),cr=(50,0,0),he=(6,0,0),free='',fp=(8,8),rear=0,w=1,**over):
    # rear=1: bike turns about the rear axle, so a manual keeps the back wheel on the ground
    R=E3(br); bo=V(*bo)
    if rear: ax=V(0,.46,.36); bo=bo+ax-R@ax
    d=dict(hips=hips,hr=hr,cr=cr,he=he,bk=(1,0,0),bR=br,bo=tuple(bo),kl=(.38,0),kr=(-.38,0),el=(.9,.35,.25),er=(-.9,.35,.25)); a0=rd(cr_)
    for s,k in (('l',1),('r',-1)):
        g=AP+rodr(V(.375*k,-.415,1.045)-AP,AX,rd(st)); q=bo+R@g; ax=R@rodr(V(k,.14,-.03),AX,rd(st))
        if s not in free.replace('F',''): d['hl' if k>0 else 'hrr']=tuple(q); d['p'+s]=tuple(ax)
        c=BBK+V(.152*k,-.17*cos(a0)*k,-.17*sin(a0)*k+.006); f=c+V(.012*k,.085,-.032); d['f'+s]=tuple(bo+R@f); d['s'+s]=(br[0]+fp[0 if k>0 else 1],br[1],br[2]+7*k)
    d.update(over); return P_(**d)
def bk(n,p,a=1,d=1.2,**kw): f,t=breathe_b(p,a,d); clip('bk_'+n,f,t,**kw)
def breathe_b(base,amp=1,dur=1.2): # only the body moves, hands and feet stay on the bike
    def f(u):
        p={k:v.copy() for k,v in base.items()}; a=sin(u*2*pi)*amp; b=sin(u*2*pi+1.2)*amp; p['hips'][2]+=.010*a; p['hips'][1]+=.006*b; p['cr'][0]+=1.8*b; p['he'][0]-=1.5*b; return p
    return f,dur
KR=K_(); KI=K_(hips=(-.03,-.05,.925),hr=(8,0,0),cr=(24,0,0),he=(4,0,0),br=(0,-5,0),bo=(0,0,0),fr=(-.27,-.06,-.032),sr=(0,0,-14))
def kidle(u):
    f,_=breathe_b(KI,.8,3); p=f(u); p['he'][2]+=16*sin(u*2*pi+.6); p['cr'][2]+=2*sin(u*2*pi); return p
clip('bk_idle',kidle,3); bk('ride',KR,1.4)
def kped(u): # standing sprint, bike rocks under the rider
    w=360*u; s_=sin(2*pi*u); p=K_(cr_=w,br=(0,5*s_,0),hips=(-.018*s_,.06,.985),hr=(26,-3*s_,0),cr=(44,2*s_,0),he=(8,0,0),fp=(8+10*sin(rd(w)),8-10*sin(rd(w)))); return p
clip('bk_push',kped,.8,step=1)
def kcarve(k): return K_(br=(0,24*k,0),st=5*k,bo=(-.0*k,0,0),hips=(.05*k,.22,.92),hr=(28,9*k,4*k),cr=(46,9*k,8*k),he=(4,-12*k,16*k),el=(.95,.2,.5 if k>0 else .1),er=(-.95,.2,.1 if k>0 else .5))
bk('carveL',kcarve(1)); bk('carveR',kcarve(-1))
bk('tuck',K_(hips=(0,.20,.86),hr=(40,0,0),cr=(72,0,0),he=(10,0,0),el=(.55,.5,-.2),er=(-.55,.5,-.2)),.8,1)
bk('brake',K_(hips=(0,.36,.86),hr=(26,0,0),cr=(50,0,0),he=(2,0,0),fp=(-8,-8),br=(2,0,0)),1,1)
bk('powder',K_(hips=(0,.21,.94),hr=(28,0,0),cr=(48,0,0)),3.2,.5)
def kman(a,h): return K_(br=(-a,0,0),rear=1,hips=h,hr=(6,0,0),cr=(26,0,0),he=(2,0,0),fp=(6,6),el=(.5,.6,-.4),er=(-.5,.6,-.4))
def kwh(u): w=2*pi*u; p=kman(25+2.5*sin(w),(0,.56+.012*sin(w+.8),.92)); p['cr'][0]+=3*sin(w+1); p['cr'][1]+=3*sin(w); p['he'][2]+=5*sin(w); return p
clip('bk_wheelie',kwh,1.4)
kcr=K_(hips=(0,.20,.78),hr=(40,0,0),cr=(66,0,0),he=(6,0,0),fp=(4,4)); bk('crouch',kcr,.6,.8)
# air: the bike comes up under the rider
def KX(**k): d=dict(bo=(0,0,.15),br=(-3,0,0),hips=(0,.17,1.00),hr=(30,0,0),cr=(48,0,0),he=(12,0,0),fp=(4,4)); d.update(k); return K_(**d)
KA=KX(); kpop=KX(bo=(0,0,.06),br=(-16,0,0),hips=(0,.26,1.06),hr=(12,0,0),cr=(26,0,0),he=(4,0,0)); keys('bk_pop',[(0,kcr),(.16,kpop),(.45,KA)],step=1)
bk('air',KX(),1.6,1.4); bk('ready',KX(bo=(0,0,.06),br=(6,0,0),hips=(0,.22,1.02),cr=(44,0,0),he=(22,0,0)))
def kspin(k): return KX(br=(-4,16*k,6*k),hips=(.05*k,.16,.99),hr=(30,10*k,10*k),cr=(48,10*k,26*k),he=(10,0,56*k),st=6*k)
bk('spinL',kspin(1),.6,1); bk('spinR',kspin(-1),.6,1)
def kwind(k): return KX(bo=(0,0,.07),br=(-10,-6*k,-8*k),hips=(-.03*k,.20,1.03),hr=(16,0,-10*k),cr=(32,0,-20*k),he=(0,0,20*k))
for nm,k in (('popL',1),('popR',-1)): keys('bk_'+nm,[(0,kcr),(.14,kwind(k)),(.46,kspin(k))],step=1)
bk('flip',KX(bo=(0,.0,.20),br=(4,0,0),hips=(0,.16,.93),hr=(42,0,0),cr=(66,0,0),he=(34,0,0)),.6,1)
bk('flipB',KX(bo=(0,.0,.17),br=(-10,0,0),hips=(0,.20,1.0),hr=(16,0,0),cr=(26,0,0),he=(-34,0,0)),.6,1)
for k,nm in ((1,'flipX'),(-1,'flipBX')): bk(nm,KX(bo=(0,0,.20),br=(4*k,10,0),hips=(.03,.17,.95),hr=(30+8*k,8,8),cr=(46+14*k,8,18),he=(30*k,0,30)),.6,1)
keys('bk_land',[(0,KX(bo=(0,0,.02),br=(0,0,0))),(.17,K_(hips=(0,.30,.66),hr=(40,0,0),cr=(62,0,0),he=(0,0,0),fp=(-6,-6))),(.32,K_(hips=(0,.28,.70),hr=(38,0,0),cr=(60,0,0),he=(2,0,0),fp=(-4,-4))),(.85,KR)],step=1)
def kfl(u):
    w=2*pi*u; return KX(br=(-6,10*sin(w),6*sin(w)),hips=(.03*sin(w),.28,1.04),hr=(8,0,0),cr=(20+8*sin(w),8*sin(w),0),he=(16,0,10*sin(w)),free='l',hl=(.72,-.10,1.50+.16*sin(w)),pl=(.7,.3,.6),fl=(.36,-.10+.10*sin(w),.36),sl=(10,0,20))
clip('bk_flail',kfl,.8)
bk('sit',K_(hips=(0,.10,.86),hr=(14,0,0),cr=(30,0,0)),.6,2)
# tricks: base and tweaked version
def two(n,a,b): bk(n,a,.8); bk(n+'T',b,.8)
def noh(h,bz,o): return KX(bo=(0,-.02,bz),br=(-14,0,0),hips=(0,.12,1.0),hr=(6,0,0),cr=(8-6*o,0,0),he=(0,0,0),free='lr',hl=(.74,.02,1.36+h),hrr=(-.74,.02,1.36+h),pl=(.7,.3,.6),pr=(-.7,.3,.6),el=(.3,.6,-.4),er=(-.3,.6,-.4))
two('nohand',noh(.0,.20,0),noh(.34,.22,1))
two('onefoot',KX(bo=(0,0,.18),br=(-4,4,0),fl=(.52,-.02,.52),sl=(0,-20,30),kl=(.6,0)),KX(bo=(0,0,.18),br=(-6,8,4),fl=(.74,.10,.70),sl=(4,-40,44),kl=(.7,0),cr=(44,-6,-6)))
def sup(f,h): return KX(bo=(0,-.14,.22),br=(-8,0,0),hips=h,hr=(56+f,0,0),cr=(62,0,0),he=(8,0,0),fl=(.14,h[1]+.62,h[2]-.50+f*.011),fr=(-.14,h[1]+.62,h[2]-.50+f*.011),sl=(64,0,0),sr=(64,0,0),el=(.5,.4,-.6),er=(-.5,.4,-.6),kl=(.05,0),kr=(-.05,0))
two('superman',sup(8,(0,.42,1.14)),sup(24,(0,.56,1.24)))
wp=KX(bo=(0,-.06,.16),br=(-10,0,0),hips=(0,.14,1.10),hr=(24,0,0),cr=(50,0,0),he=(26,0,0),fl=(.15,.10,.62),fr=(-.15,.22,.58),sl=(14,0,6),sr=(22,0,-6)); two('whip',wp,wp)
bs=KX(bo=(0,0,.17),br=(-10,0,0),hips=(0,.16,1.0),hr=(16,0,0),cr=(26,0,0),he=(22,0,0),free='lr',hl=(.46,-.30,1.34),hrr=(-.46,-.30,1.34),pl=(.5,.5,.6),pr=(-.5,.5,.6)); two('barspin',bs,bs)
two('xup',KX(bo=(0,0,.17),br=(-8,0,0),st=95,hips=(0,.14,1.0),hr=(28,0,0),cr=(50,0,14),he=(14,0,-6)),KX(bo=(0,0,.19),br=(-10,8,0),st=150,hips=(0,.10,1.02),hr=(30,0,0),cr=(56,0,20),he=(12,0,-8),el=(.7,-.3,.4),er=(-.9,.2,.5)))
two('nacnac',KX(bo=(0,0,.18),br=(-4,-8,10),fr=(.36,.40,.62),sr=(40,0,20),hips=(.06,.16,1.04),cr=(46,0,-8),he=(10,0,-30),kr=(.2,0)),KX(bo=(-.04,0,.18),br=(-4,-18,24),fr=(.58,.46,.80),sr=(40,20,30),hips=(.10,.18,1.06),hr=(30,10,-8),cr=(44,6,-18),he=(6,0,-60),kr=(.3,0)))
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/ski/out/skier.blend')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath='/home/claude/ski/out/skier.glb',export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=False,export_optimize_animation_size=True,export_yup=True,export_apply=False,export_skins=True,export_all_influences=False,export_vertex_color='ACTIVE',export_def_bones=False,export_tangents=False)
