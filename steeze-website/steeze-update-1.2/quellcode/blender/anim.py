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
 hl=(.37,-.36,1.04),hrr=(-.37,-.36,1.04),el=(.5,.5,-.5),er=(-.5,.5,-.5),pl=(.10,.80,-.50),pr=(-.10,.80,-.50))
def P_(**k): d={a:np.array(b,float) for a,b in DEF.items()}; d.update({a:np.array(b,float) for a,b in k.items()}); return d
def ik(root,target,l1,l2,hint):
    d=target-root; L=np.linalg.norm(d); Lm=(l1+l2)*.997; 
    if L>Lm: d=d*Lm/L; L=Lm
    L=max(L,abs(l1-l2)+.02); u=nrm(d); a=(l1*l1-l2*l2+L*L)/(2*L); h=math.sqrt(max(1e-8,l1*l1-a*a)); n=nrm(hint-u*(hint@u)); return root+u*a+n*h, root+u*L, n
LT=np.linalg.norm(J['kn']-J['hip']);LS=np.linalg.norm(J['an']-J['kn']);LA=np.linalg.norm(J['el']-J['sh']);LF=np.linalg.norm(J['wr']-J['el'])
def solve(p):
    Q={};X={}; H=E3(p['hr']);C=E3(p['cr']);HE=E3(p['he'])
    Q['hips']=H;X['hips']=p['hips']+0.
    Q['spine']=slerp(H,C,.5);X['spine']=X['hips']+H@(J['spine']-J['hips'])
    Q['chest']=C;X['chest']=X['spine']+Q['spine']@(J['chest']-J['spine'])
    Q['neck']=slerp(C,HE,.5);X['neck']=X['chest']+C@(J['neck']-J['chest'])
    Q['head']=HE;X['head']=X['neck']+Q['neck']@(J['head']-J['neck'])
    for s,k in (('L',1),('R',-1)):
        m=V(k,1,1); l=s.lower(); F=E3(p['s'+l]); base=p['f'+l]
        an=base+F@(J['an']*m-V(.165*k,0,0)); hip=X['hips']+H@(J['hip']*m-J['hips'])
        ho=F@V(0,-1,0)+H@V(0,-.6,0)+V(p['k'+l][0],p['k'+l][1],0)
        kn,an2,n=ik(hip,an,LT,LS,ho); off=an2-an
        t0=(J['kn']-J['hip'])*m;s0=(J['an']-J['kn'])*m; f0=V(0,-1,0)
        Q['thigh_'+s]=frame(kn-hip,n)@frame(t0,f0).T; X['thigh_'+s]=hip
        Q['shin_'+s]=frame(an2-kn,n)@frame(s0,f0).T; X['shin_'+s]=kn
        Q['foot_'+s]=F; X['foot_'+s]=an2; Q['ski_'+s]=F; X['ski_'+s]=base+off
        sh=X['chest']+C@(J['sh']*m-J['chest']); tgt=p['hl' if s=='L' else 'hrr']; e=p['e'+l]
        # tgt is the grip, wrist sits a hand length before it
        w=tgt-nrm(tgt-sh)*.07; el,wr,n=ik(sh,w,LA,LF,e); a0=(J['el']-J['sh'])*m; b0=V(0,1,0)
        Q['arm_'+s]=frame(el-sh,n)@frame(a0,b0).T; X['arm_'+s]=sh
        Q['fore_'+s]=frame(wr-el,n)@frame(a0,b0).T; X['fore_'+s]=el
        pd=nrm(p['p'+l]); fa=nrm(wr-el); d=fa-pd*(fa@pd); 
        Q['hand_'+s]=slerp(Q['fore_'+s],frame(pd,d+1e-4)@frame(V(0,1,0),a0).T,.85); X['hand_'+s]=wr
        Q['pole_'+s]=Q['hand_'+s]; X['pole_'+s]=wr+Q['hand_'+s]@((J['hd']-J['wr'])*m)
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
wh=P_(hips=(0,.34,.98),hr=(-8,0,0),cr=(17,0,0),he=(0,0,0),fl=(.165,.055,.31),fr=(-.165,.055,.31),sl=(-20,0,0),sr=(-20,0,0),hl=(.58,-.28,1.30),hrr=(-.58,-.28,1.30),pl=(.6,.6,-.3),pr=(-.6,.6,-.3))
def wheel(u):
    p={k:v.copy() for k,v in wh.items()}; w=2*pi*u; a=1.8*sin(w); p['sl'][0]+=a;p['sr'][0]+=a;p['hips'][1]+=.02*sin(w+.8);p['cr'][0]+=3*sin(w+1);p['hl'][2]+=.07*sin(w);p['hrr'][2]-=.06*sin(w+.6);p['cr'][1]+=3*sin(w*1); return p
clip('wheelie',wheel,1.2)
cr=P_(hips=(0,.13,.56),hr=(27,0,0),cr=(58,0,0),he=(8,0,0),hl=(.40,.02,.72),hrr=(-.40,.02,.72),pl=(.2,.9,.1),pr=(-.2,.9,.1)); f,d=breathe(cr,.6,.8); clip('crouch',f,d)
# ---- air: rotation centre about z=.95
airp=dict(hips=(0,.06,.92),hr=(20,0,0),cr=(30,0,0),he=(12,0,0),fl=(.15,.02,.24),fr=(-.15,.02,.24),sl=(-3,0,0),sr=(-3,0,0),hl=(.50,-.28,1.12),hrr=(-.50,-.28,1.12),pl=(.4,.75,-.2),pr=(-.4,.75,-.2))
A_=P_(**airp); pop=P_(hips=(0,-.02,1.0),hr=(2,0,0),cr=(4,0,0),he=(-2,0,0),fl=(.15,0,.07),fr=(-.15,0,.07),sl=(12,0,0),sr=(12,0,0),hl=(.42,-.40,1.45),hrr=(-.42,-.40,1.45))
keys('pop',[(0,cr),(.16,pop),(.45,A_)],step=1)
def aircl(u):
    p={k:v.copy() for k,v in A_.items()}; w=2*pi*u; p['hl']+=V(.03*sin(w),.05*cos(w),.05*sin(w)); p['hrr']+=V(.03*sin(w+1),.05*cos(w+2),.05*sin(w+2)); p['fl'][2]+=.015*sin(w);p['fr'][2]+=.015*sin(w+1.5); return p
clip('air',aircl,1.4)
def X(**k): d=dict(airp); d.update(k); return P_(**d)
def spin(k): return X(cr=(26,6*k,34*k),hr=(16,0,10*k),he=(8,0,62*k),hl=(.22 if k<0 else .30,-.36 if k<0 else .16,1.14),hrr=(-.22 if k>0 else -.30,-.36 if k>0 else .16,1.14),fl=(.13,.03,.30),fr=(-.13,.03,.30),pl=(.2,.8,-.2),pr=(-.2,.8,-.2))
f,d=breathe(spin(1),.5,1); clip('spinL',f,d); f,d=breathe(spin(-1),.5,1); clip('spinR',f,d)
fl=X(hips=(0,.16,.88),hr=(38,0,0),cr=(62,0,0),he=(44,0,0),fl=(.14,-.02,.40),fr=(-.14,-.02,.40),hl=(.31,-.22,.86),hrr=(-.31,-.22,.86),pl=(.15,.9,.2),pr=(-.15,.9,.2)); f,d=breathe(fl,.5,1); clip('flip',f,d)
# grabs: hand target expressed on the ski (along: + = nose)
def onski(base,eu,along,side,h=.035): return tuple(np.array(base,float)+E3(eu)@V(side,-along,h))
def grab(name,**k):
    hand,foot,al,sd=k.pop('g'); p=X(**k); b=p['f'+foot];e=p['s'+foot]; g=np.array(onski(b,e,al,sd)); p['hl' if hand=='l' else 'hrr']=g
    q={a:v.copy() for a,v in p.items()}
    def fn(u):
        r={a:v.copy() for a,v in q.items()}; w=sin(2*pi*u); r['cr'][0]+=1.2*w; h='hrr' if hand=='l' else 'hl'; r[h]+=V(0,.03*w,.05*w); return r
    clip(name,fn,1.2)
grab('safety',g=('r','r',.16,-.06),hips=(0,.10,.92),hr=(34,-10,0),cr=(60,-22,-8),he=(26,-6,14),fl=(.10,.06,.40),fr=(-.17,-.02,.46),sl=(-6,0,0),sr=(-6,0,0),er=(-.6,.3,.3),hl=(.66,.10,1.36),pl=(.6,.6,.2),pr=(-.75,.6,.25))
grab('mute',g=('r','l',.30,.04),hips=(0,.12,.92),hr=(34,6,0),cr=(60,12,30),he=(28,0,0),fl=(.12,-.04,.48),fr=(-.12,.02,.42),sl=(-12,0,16),sr=(-8,0,-16),kl=(.4,0),kr=(-.4,0),er=(-.6,-.3,.2),hl=(.66,.22,1.34),pl=(.6,.6,.3),pr=(-.4,.2,.85))
grab('japan',g=('r','l',-.06,.05),hips=(0,.04,.94),hr=(26,-8,0),cr=(52,-30,16),he=(18,-12,6),fl=(.02,.22,.52),fr=(-.17,-.10,.34),sl=(26,-16,0),sr=(-6,0,0),kl=(.5,-.3),er=(-.7,.1,.3),hl=(.64,-.16,1.42),pl=(.6,.5,.4),pr=(-.8,.4,.2))
grab('tail',g=('r','r',-.62,-.03),hips=(0,-.04,.94),hr=(14,-6,-6),cr=(22,-22,-30),he=(10,-4,18),fl=(.15,-.04,.26),fr=(-.17,.16,.56),sl=(0,0,0),sr=(52,0,0),er=(-.7,.4,.2),hl=(.60,-.24,1.36),pl=(.6,.5,.2),pr=(-.6,.5,.5))
grab('nose',g=('l','l',.72,.02),hips=(0,.20,.94),hr=(40,4,0),cr=(72,10,-10),he=(36,0,0),fl=(.13,.06,.44),fr=(-.15,.16,.30),sl=(-34,0,0),sr=(6,0,0),el=(.6,.2,.2),hrr=(-.66,.20,1.30),pl=(.7,.4,.5),pr=(-.6,.6,.3))
keys('land',[(0,X(hips=(0,.04,.90),fl=(.17,0,.04),fr=(-.17,0,.04),sl=(0,0,0),sr=(0,0,0))),(.14,P_(hips=(0,.16,.50),hr=(36,0,0),cr=(62,0,0),he=(14,0,0),hl=(.50,-.40,.70),hrr=(-.50,-.40,.70))),(.6,S)],step=1)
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
rig.animation_data.action=None
for pb in rig.pose.bones: pb.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/ski/out/skier.blend')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath='/home/claude/ski/out/skier.glb',export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=False,export_optimize_animation_size=True,export_yup=True,export_apply=False,export_skins=True,export_all_influences=False,export_vertex_color='ACTIVE',export_def_bones=False,export_tangents=False)
