# Belalp piste network, traced from the public trail map: numbers, lifts, junctions and altitudes; ground relief is approximated.
import numpy as np,json,math,subprocess,cv2
from scipy.interpolate import PchipInterpolator as PI
from scipy.ndimage import gaussian_filter1d as gf,gaussian_filter,distance_transform_edt
PY=[440,470,517,590,700,798,860,900,930,1030,1115,1180,1240,1325,1380];AL=[3190,3118,2885,2680,2490,2300,2200,2130,2058,1890,1745,1619,1490,1322,1240]
fa=PI(PY,AL); X=lambda px:(px-960)*3.2; Z=lambda py:(3118-float(fa(py)))*3.1
P=[ # id, colour, half width, destination, points, start alt, end alt
('10','blau',19,'Bruchegg',[(1338,600),(1362,640),(1330,695),(1235,742),(1150,772),(1080,797),(1032,820),(1062,846),(1102,878),(1070,896)],2680,2132),
('4','rot',18,'Schönbiel',[(1325,598),(1280,632),(1180,680),(1062,712),(1012,722),(940,745),(890,775),(876,792)],2680,2302),
('17','blau',15,'Bruchegg',[(880,799),(940,804),(1000,806),(1036,822)],None,None),
('18','rot',15,'Bruchegg',[(884,804),(945,815),(1005,832),(1048,852),(1072,876),(1062,893)],2300,2133),
('19','blau',13,'Sattlen',[(866,806),(828,846),(842,888),(862,908),(845,922)],2300,None),
('E','blau',13,'Chiematte',[(1046,903),(960,914),(890,921),(845,924),(760,932),(690,934),(652,931)],2130,2052),
('21','rot',17,'Chiematte',[(858,802),(775,815),(694,852),(642,902),(640,925)],2300,2050),
('22','rot',14,'Chiematte',[(858,806),(806,836),(742,858),(662,900),(646,925)],None,None),
('20','rot',13,'Chiematte',[(829,850),(826,876),(764,900),(690,915),(652,927)],None,None),
('1','schwarz',12,'Piste 16',[(1048,476),(1012,520),(990,575),(976,620),(948,664),(984,692),(1016,716)],3110,None),
('16','blau',14,'Piste 17',[(1016,718),(1004,760),(1016,792),(1028,812)],None,None),
('15','rot',13,'Piste 17',[(1238,656),(1192,692),(1122,737),(1062,786),(1016,806)],None,None),
('2','schwarz',12,'Hohbiel',[(1106,474),(1150,515),(1240,518),(1292,543),(1326,586)],3118,2684),
('3','schwarz',12,'Hohbiel',[(1100,476),(1106,526),(1150,548),(1240,566),(1296,586),(1322,594)],3118,2682),
('6','rot',13,'Hohbiel',[(1390,520),(1346,544),(1330,588)],2880,2684),
('5','rot',13,'Hohbiel',[(1397,520),(1398,562),(1364,580),(1338,594)],2880,2684),
('7','schwarz',12,'Piste 8',[(1384,520),(1332,530),(1304,556),(1276,580),(1240,608)],2880,None),
('8','schwarz',12,'Piste 4',[(1240,610),(1214,630),(1188,660),(1176,680)],None,None),
('9','schwarz',12,'Piste 12',[(1403,520),(1442,545),(1458,580),(1432,608),(1372,628)],2880,None),
('12','schwarz',12,'Piste 10',[(1372,630),(1358,664),(1328,696)],None,None),
('13','rot',15,'Bruchegg',[(1352,622),(1372,690),(1376,748),(1302,785),(1204,814),(1152,862),(1100,890),(1068,899)],None,2132),
('14','rot',14,'Aletschbord',[(1377,752),(1400,800),(1424,846),(1452,876)],None,2196),
('11','blau',11,'Bruchegg',[(1452,878),(1372,891),(1320,888),(1232,878),(1152,888),(1078,900)],2196,2134),
('25','blau',8,'Tätschen',[(648,933),(656,960),(704,985),(850,1004),(1030,1022),(900,1040),(784,1060),(926,1076),(930,1092)],2048,None),
('24','blau',8,'Blatten',[(930,1093),(1074,1101),(1000,1124),(836,1148),(836,1165),(884,1177),(724,1200),(712,1226),(900,1234),(1096,1242),(1138,1274),(1100,1310),(1030,1332),(984,1334)],None,1324),
('50','gelb',10,'Piste 16',[(1006,538),(1024,640),(1004,700)],None,None),
('51','gelb',10,'Piste 52',[(1212,628),(1100,662),(1004,698)],None,None),
('52','gelb',10,'Weisse Meile',[(1002,700),(862,756),(752,800),(672,862),(630,922),(642,931)],None,None),
('54','gelb',9,'Piste 13',[(1404,612),(1424,690),(1384,756)],None,None),
]
L=[ # name, type, bottom px, top px, altitudes, exit piste
('Blatten–Belalp','sessel',(962,1338),(890,914),1322,2094),('Blatten–Chiematte','sessel',(944,1336),(652,920),1322,2050),
('Kelchbach','sessel',(632,938),(864,792),2047,2302),('Bruchegg','sessel',(1040,908),(874,789),2130,2303),('Sparrhorn','sessel',(1056,910),(1342,594),2130,2683),
('Sparrhorngrat','schlepp',(1318,604),(1394,517),2680,2881),('Hohstock','schlepp',(1308,600),(1111,469),2680,3119),('Färrichlift','schlepp',(1322,892),(1300,862),2150,2192)]
PTS=[];ID={}
def near(x,z,r=62):
    b=None
    for q in PTS:
        d=np.hypot(q['p'][:,0]-x,q['p'][:,1]-z);i=int(d.argmin())
        if d[i]<r and (b is None or d[i]<b[0]): b=(d[i],q['p'][i])
    return None if b is None else b[1]
order=['10','4','18','19','E','21','1','16','17','2','3','6','5','9','12','13','14','11','25','24','7','8','15','22','20','51','52','50','54']
D={p[0]:p for p in P}
for k in order:
    i,col,hw,to,pp,a0,a1=D[k]; q=np.array([[X(a),Z(b)] for a,b in pp]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    n=max(8,int(s[-1]/8)); t=np.linspace(0,s[-1],n); x=PI(s,q[:,0])(t);z=PI(s,q[:,1])(t); e0=near(x[0],z[0]);e1=near(x[-1],z[-1])
    sx=gf(x,4,mode='nearest');sz=gf(z,4,mode='nearest'); f=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/8.); x=x*(1-f)+sx*f;z=z*(1-f)+sz*f
    def pin(x,e,j):
        w=np.clip(1-np.abs(np.arange(n)-j)/14.,0,1); w=w*w*(3-2*w); return x+(e-x[j])*w
    if e0 is not None and a0 is None: x=pin(x,e0[0],0);z=pin(z,e0[1],0);a0=e0[2]
    if e1 is not None and a1 is None: x=pin(x,e1[0],n-1);z=pin(z,e1[1],n-1);a1=e1[2]
    raw=3118-z/3.1; a0=raw[0] if a0 is None else a0; a1=raw[-1] if a1 is None else a1
    t=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))]; u=t/t[-1]; m=np.minimum.accumulate(raw); m=a0+(m-m[0])*(a1-a0)/(m[-1]-m[0]-1e-6) if abs(m[-1]-m[0])>5 else a0+(a1-a0)*u
    a=.55*m+.45*(a0+(a1-a0)*u); a=a0+(gf(a,9,mode='nearest')-gf(a,9,mode='nearest')[0]); a=a+(a1-a[-1])*u; a=np.minimum.accumulate(a)
    PTS.append(dict(id=i,c=col,w=hw,to=to,p=np.stack([x,z,a],1),len=t[-1])); print(i,round(t[-1]),'m',round(a[0]),'->',round(a[-1]),'grade %.2f max %.2f'%((a[0]-a[-1])/t[-1],np.max(-np.diff(a)/np.maximum(np.diff(t),1))))
lf=[dict(n=n,t=t,a=[X(b[0]),Z(b[1]),h0],b=[X(c[0]),Z(c[1]),h1]) for n,t,b,c,h0,h1 in L]
json.dump(dict(paths=[dict(id=q['id'],c=q['c'],w=q['w'],to=q['to'],p=[[round(float(v),1) for v in r] for r in q['p']]) for q in PTS],lifts=[dict(n=l['n'],t=l['t'],a=[round(v,1) for v in l['a']],b=[round(v,1) for v in l['b']]) for l in lf]),open('src/belalp.json','w'),ensure_ascii=False,separators=(',',':'))
print('total km',sum(q['len'] for q in PTS)/1000)
# ---- terrain 20.48 km, 10 m cells
N=2048;C=10.;Z0=-8000.;xs=-N*C/2+np.arange(N)*C;zs=Z0+np.arange(N)*C;XX,ZZ=np.meshgrid(xs,zs)
rng=np.random.default_rng(12)
def noise(f,seed):
    r=np.random.default_rng(seed);M=int(N*1.45);n=int(M*C/f)+4;g=r.random((n,n)).astype(np.float32)*2-1;g=cv2.resize(g,None,fx=f/C,fy=f/C,interpolation=cv2.INTER_CUBIC)[:M,:M];A=cv2.getRotationMatrix2D((M/2,M/2),(seed*37)%90,1);A[:,2]-=(M-N)/2;return cv2.warpAffine(g,A,(N,N),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def fbm(f,o,s): return sum(noise(f/2**i,s+i)*.5**(i+1) for i in range(o))
def ridged(f,o,s):
    t=0;p=1.
    for i in range(o): n=(1-np.abs(noise(f/2**i,s+i)))**2;t=t+n*p*.5**(i+1);p=n
    return t
def S(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
zk=[-8000,-2600,-900,-190]+[Z(p) for p in PY[1:]]+[6400,8700,9700,12500]; ak=[2300,2500,2780,3200]+AL[1:]+[1180,690,680,2300]
base=PI(zk,ak)(zs)[:,None]*np.ones((1,N))
warp=220*fbm(1500,4,3)
bb=PI(zk,ak)(np.clip(zs[:,None]+warp*S(200,1800,np.abs(XX-150)-1500+0*XX),-8000,12480))
# east: drop to the Aletsch glacier and the Massa gorge, then up again
gx=3500+260*np.sin(ZZ/1500.); gl=PI([-8000,-3000,0,2600,3800,5200,12500],[3000,2650,2130,1800,1440,1250,680])(zs)[:,None]
e=S(1900,3200,XX); h=bb*(1-e)+np.minimum(bb,gl+np.abs(XX-gx)*.42)*e; up=S(3700,6500,XX); h=h+up*(950+500*fbm(2600,5,9))*S(9200,7000,ZZ)
glm=(1-S(330,430,np.abs(XX-gx)))*(1-S(2500,2900,ZZ))
# west: Kelchbach gully, then Hofathorn side
w=S(-1300,-2600,XX); h=h-w*220*S(1500,3500,ZZ)*S(8000,5500,ZZ)+S(-2700,-5200,XX)*420*S(8800,6000,ZZ)
# rock crest above the ski area
crest=(1-S(0,520,np.abs(ZZ+190+70*np.sin(XX/700.)))); cr=ridged(900,6,21); h=h+crest*(cr-.35)*330
for px,al,zz,r in((1155,3226,-200,330),(1302,3178,-230,330),(1515,3021,60,380),(855,3334,-260,600),(430,3000,200,700),(95,2845,500,800)):
    d=np.hypot(XX-X(px),ZZ-zz)/r; h=np.maximum(h,np.where(d<1.6,al-(al-2500)*np.clip(d,0,2)**.9*(.82+.5*cr)*.62,-1e9))
def peak(x,z,al,r,s,b=2300):
    global h
    rg=ridged(1700,7,s); a=np.arctan2(ZZ-z,XX-x); d=np.hypot(XX-x,ZZ-z)/r*(1+.2*np.cos(a*3+s)+.08*np.cos(a*7+s)); t=np.clip(1-d*.8,0,1); y=b+(al-b)*(t**1.2)*(.82+.3*rg)+190*(rg-.4)*S(0,.5,t); h=np.where(t>0,np.maximum(h,y),h)
peak(2300,-4600,4193,3000,5);peak(700,-3900,3797,2300,6);peak(4700,-7200,4158,2600,7);peak(6700,-7300,4107,2300,8);peak(-3200,-4300,3600,2600,10);peak(-6200,-2600,3750,2900,11)
for x,z,al,r,s in((-6800,11400,3100,3000,31),(-2600,12100,2900,2600,32),(1600,11900,3300,2900,33),(5400,11500,3200,3000,34),(8600,10200,2900,2800,35)): peak(x,z,al,r,s,700)
# piste corridors
def splat(cell,x0,z0,nx,nz,R=64):
    H=np.zeros((nz,nx));W=np.zeros((nz,nx));E=np.full((nz,nx),99.);k=int(R/cell)+1
    for q in PTS:
        for x,z,a in q['p']:
            i=int((x-x0)/cell);j=int((z-z0)/cell);I=np.arange(max(0,i-k),min(nx,i+k+2));J=np.arange(max(0,j-k),min(nz,j+k+2))
            d2=(x0+I*cell-x)[None]**2+((z0+J*cell-z)**2)[:,None];ww=np.clip(1-d2/R**2,0,1)**3/(d2+9);H[J[0]:J[-1]+1,I[0]:I[-1]+1]+=ww*a;W[J[0]:J[-1]+1,I[0]:I[-1]+1]+=ww;e=np.sqrt(d2)-q['w'];E[J[0]:J[-1]+1,I[0]:I[-1]+1]=np.minimum(E[J[0]:J[-1]+1,I[0]:I[-1]+1],e)
    return H/np.maximum(W,1e-9),W>1e-8,E
HY,ok,E=splat(C,xs[0],Z0,N,N,64)
dist=distance_transform_edt(~ok)*C
rel=(ridged(1300,7,41)-.33)*360+fbm(420,5,51)*90; h=h+rel*S(40,1300,dist)*S(9600,8600,ZZ)
# spread piste heights outward so cuts blend softly
idx=distance_transform_edt(~ok,return_distances=False,return_indices=True); HX=gaussian_filter(np.where(ok,HY,0)[idx[0],idx[1]],4); k=S(0,320,dist); h=np.where(ok,HY,HX*(1-k)+h*k); h=gaussian_filter(h,1.0); corr=1-S(60,300,dist)
h=h-3118; np.concatenate([h.astype(np.float32).ravel(),corr.astype(np.float32).ravel()]).tofile('/tmp/be.f32'); subprocess.run(['gen/erode','/tmp/be.f32','/tmp/bo.f32'],check=True); h=np.fromfile('/tmp/bo.f32',np.float32).reshape(N,N)
h=cv2.GaussianBlur(h,(0,0),1.1); h2=cv2.resize(cv2.GaussianBlur(h,(0,0),1.4),(512,512),interpolation=cv2.INTER_AREA); q=np.clip((h2+3600)*10,0,65535).astype(np.uint16);g=cv2.resize(glm.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA)
cv2.imwrite('pub/maps/belalp_h.png',np.dstack([(g*255).astype(np.uint8),(q&255).astype(np.uint8),(q>>8).astype(np.uint8)]))
gy,gx2=np.gradient(h,10.);n=1/np.sqrt(1+gx2*gx2+gy*gy);ao=np.clip(.5+(h-cv2.GaussianBlur(h,(0,0),7))/90,0,1)*.6+.4*np.clip(.5+(h-cv2.GaussianBlur(h,(0,0),28))/260,0,1)
cv2.imwrite('pub/maps/belalp_n.jpg',np.dstack([ao*255,(-gy*n*.5+.5)*255,(-gx2*n*.5+.5)*255]).clip(0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,84])
sh=np.clip((-gx2*-.5+-gy*.6+.65)*n,0,1);im=cv2.cvtColor((sh*255).astype(np.uint8),cv2.COLOR_GRAY2BGR);col=dict(blau=(220,120,0),rot=(40,40,230),schwarz=(0,0,0),gelb=(0,210,250))
for q in PTS: cv2.polylines(im,[np.stack([(q['p'][:,0]-xs[0])/C,(q['p'][:,1]-Z0)/C],1).astype(np.int32)],False,col[q['c']],3,cv2.LINE_AA)
for l in lf: cv2.line(im,(int((l['a'][0]-xs[0])/C),int((l['a'][1]-Z0)/C)),(int((l['b'][0]-xs[0])/C),int((l['b'][1]-Z0)/C)),(0,200,0),2)
c=im[760:1420,820:1260];cv2.imwrite('out/v.jpg',np.hstack([cv2.resize(im,(1000,1000)),cv2.resize(c,(667,1000))]))
