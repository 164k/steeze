import json,subprocess,numpy as np,cv2,os,math,sys
from concurrent.futures import ThreadPoolExecutor
M=json.load(open('gen/maps.json')); only=sys.argv[1:]
def ss(a,b,x): x=min(max((x-a)/(b-a),0),1); return x*x*(3-2*x)
def grade(m,z):
    if m.get('long'):
        u=z%1250; s=min(1,1-ss(560,670,u)+ss(1140,1250,u)); return m['gs']*(.15+.15*s)*(1+.10*math.sin(z*.0068+m['seed']))
    n=max(1,round(m['L']/450)); return m['dr']*(1+m.get('gv',.34)*math.cos(2*math.pi*n*z/m['L']))
def go(m):
    N=2048 if m['cell']==40 else 1024; L=m['L']; P=[0.]
    for k in range(L): P.append(P[-1]-grade(m,k+.5))
    def p(z): return (0 if z>-160 else (z+160)*.22) if z<0 else P[int(z)] if z<L else P[L]-(z-L)*.03
    def cx(z): t=min(max(z,0),L); return sum(a*(math.sin(t/w*6.2832+q)-math.sin(q)) for a,w,q in m['curve'])*ss(0,260,t)
    zs=[-3000+j*10 for j in range(N)]; np.concatenate([np.array([p(z) for z in zs],np.float32),np.array([cx(z) for z in zs],np.float32)]).tofile('/tmp/%s.pf'%m['id'])
    a=[L,-P[L],m['left'],m['right'],m['valley'],m['seed'],m['glacier'],'/tmp/%s.pf'%m['id'],len(m['peaks'])]+sum(m['peaks'],[])+['/tmp/%s.f32'%m['id']]
    subprocess.run(['gen/gen%d'%N]+[str(x) for x in a],check=True)
    d=np.fromfile('/tmp/%s.f32'%m['id'],np.float32).reshape(2,N,N); h=cv2.GaussianBlur(d[0],(0,0),1.25)
    h2=cv2.resize(cv2.GaussianBlur(h,(0,0),.8*N/1024),(512,512),interpolation=cv2.INTER_AREA)
    q=np.clip((h2+3600)*10,0,65535).astype(np.uint16); g=cv2.resize(d[1],(512,512),interpolation=cv2.INTER_AREA)
    cv2.imwrite('pub/maps/%s_h.png'%m['id'],np.dstack([(g*255).astype(np.uint8),(q&255).astype(np.uint8),(q>>8).astype(np.uint8)]))
    gy,gx=np.gradient(h,10.); n=1/np.sqrt(1+gx*gx+gy*gy); ao=np.clip(.5+(h-cv2.GaussianBlur(h,(0,0),7))/90,0,1)*.6+.4*np.clip(.5+(h-cv2.GaussianBlur(h,(0,0),28))/260,0,1)
    im=np.dstack([ao*255,(-gy*n*.5+.5)*255,(-gx*n*.5+.5)*255]).clip(0,255).astype(np.uint8)
    cv2.imwrite('pub/maps/%s_n.jpg'%m['id'],im,[cv2.IMWRITE_JPEG_QUALITY,90 if N==1024 else 84]); print(m['id'],round(float(h.min())),round(float(h.max())),flush=True)
for m in M:
    if m.get('net'): continue
    if not only or m['id'] in only: go(m)
