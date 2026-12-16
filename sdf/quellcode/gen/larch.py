import numpy as np,cv2,math
rng=np.random.default_rng(9); S=2; W=512*S
img=np.zeros((W,W,4),np.float32); img[...,:3]=(20,130,165)  # BGR base
def line(a,b,w,c):
    cv2.line(img,tuple(int(v) for v in a),tuple(int(v) for v in b),(*c,255),max(1,int(w)),cv2.LINE_AA)
def needles(a,b,ln,dens,snow):
    a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a);d=(b-a)/L;n=np.array([-d[1],d[0]])
    for t in np.linspace(0,1,int(L/dens)):
        p=a+(b-a)*t
        for s in(1,-1):
            l=ln*(1-.45*t)*rng.uniform(.7,1.1); q=p+(d*.75+n*s*rng.uniform(.5,.95))*l; g=rng.uniform(.6,1.15); line(p,q,S*1.6,(26*g,178*g,214*g))
tw=[]
stem=[(W/2,W*.99),(W/2+rng.uniform(-8,8),W*.03)]
line(stem[0],stem[1],7*S,(38,52,70))
for i in range(26):
    t=i/26; y=W*(.95-.88*t); l=W*(.46*math.sin(math.pi*(.16+.80*(t*.85+.1)))**.8)
    for s in(1,-1):
        e=(W/2+s*l*.92,y-l*rng.uniform(.40,.62)); tw.append(((W/2,y),e)); line((W/2,y),e,3*S,(38,52,66)); needles((W/2,y),e,20*S,2.2*S,0)
needles(stem[0],stem[1],22*S,2.2*S,0)
# snow lumps along twigs
sn=np.zeros((W,W),np.float32)
for a,b in tw+[(stem[0],stem[1])]:
    a=np.array(a);b=np.array(b)
    for t in np.linspace(.12,.96,26):
        if rng.random()<.30: cv2.circle(sn,tuple((a+(b-a)*t+rng.normal(size=2)*4*S).astype(int)),int(rng.uniform(4,10.5)*S*(1-.35*t)),1.,-1,cv2.LINE_AA)
no=cv2.resize(rng.random((90,90)).astype(np.float32),(W,W),interpolation=cv2.INTER_CUBIC); sn=cv2.GaussianBlur(sn,(0,0),2.2*S); sn=np.clip((sn*(.65+.6*no)-.42)*5,0,1)
sh=np.clip(.80+.25*cv2.GaussianBlur(sn,(0,0),3*S)+.1*(no-.5),0,1)[...,None]
sc=np.array([250,243,236],np.float32)*sh; a=np.maximum(img[...,3]/255,sn)
rgb=img[...,:3]*(1-sn[...,None])+sc*sn[...,None]; o=np.dstack([rgb,a*255]); o=cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA)
m=o[...,3:]/255; av=(o[...,:3]*m).sum((0,1))/m.sum(); o[...,:3]=o[...,:3]*np.clip(m*3,0,1)+np.array([40,165,200])*(1-np.clip(m*3,0,1))
cv2.imwrite('pub/larch.png',o.clip(0,255).astype(np.uint8)); cv2.imwrite('out/larch.jpg',(o[...,:3]*m+np.array([200,160,120])*(1-m)).astype(np.uint8))
