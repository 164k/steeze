// Free Ride: wide open mountain faces with one groomed piste winding down. Around it powder, rock bands to jump,
// gorges with bridges, snowed-in houses to ride over, pillow fields, wind lips, giant logs, barns and rock arches.
import {THREE,V3,clamp,lerp,ss,hash,vnoise,fx} from './core.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
// one letter per 150 m or so. c C cliffs, w wind lip, g G gorge, r R houses, p pillows, l log, s spines only
const LAY={fr_kar:'wcCwlCcgwCrcCpwCc',fr_schlucht:'wgcrgClGwpgcrGcgw',fr_huetten:'wrcrRpgrlRcrRwcrR',fr_wald:'pclpwcplCrpgplcpw'};
const ON={fr_kar:[[4.5,'A']],fr_schlucht:[[2.5,'A'],[8.5,'B'],[11.5,'A']],fr_huetten:[[1.5,'B'],[5.5,'B'],[10.5,'B']],fr_wald:[[3.5,'B'],[9.5,'A']]};
const FACE=210;
export function frInit(W){const m=W.m,L=m.L,F=W.fr={T:new Map(),C:[],G:[],Z:[],H:[],N:[],pads:[],guards:[],free:[],on:[]},sd=m.seed;
 W.BT=W.CT.slice();const n=W.CT.length,z1=W.vz-150;
 for(let i=0;i<n;i++){const z=i-300;W.CT[i]+=(62*Math.sin(z/640*6.2832+sd)+17*Math.sin(z/270*6.2832+sd*2))*ss(70,330,z)*(1-ss(z1-210,z1,z))}
 const lay=LAY[m.id],zs=170,ze=W.vz-230,st=(ze-zs)/(lay.length-1);F.st=st;
 [...lay].forEach((c,i)=>{const z=zs+i*st,q=i*1.73+sd*.31,h=hash(i,sd,5);
  if(c=='c')F.C.push({z,h:4+2.6*h,q,sl:(hash(i,sd,6)-.5)*.3,b:.10});
  else if(c=='C')F.C.push({z,h:8.5+5*h,q,sl:(hash(i,sd,6)-.5)*.3,b:.02});
  else if(c=='w')F.C.push({z,h:2.4+1.1*h,q,sl:(hash(i,sd,6)-.5)*.5,b:.22,soft:1});
  else if(c=='g'||c=='G')F.G.push({z,w:c=='G'?17:12.5+2.5*h,d:c=='G'?3.6:2.8,dp:c=='G'?24:17,q,i});
  else if(c=='p')F.Z.push({z:z-58,e:z+62,q});
  else if(c=='l')F.N.push({z,q});
  else F.H.push({z,n:c=='R'?4:2,q,i})});
 for(const g of F.G){let z=g.z;for(let k=0;k<6;k++)z=zG(W,g,W.cx(z));g.pz=z}
 for(const[a,t]of ON[m.id]){let z=zs+a*st;for(const g of F.G)if(Math.abs(g.pz-z)<55)z=g.pz+(z>g.pz?60:-55);F.on.push({z,t})}
}
// where a cliff or a gorge starts at this x
const zC=(W,c,x,b)=>c.z+c.sl*(x-b)+18*vnoise(x*.011,c.q,11)+4*vnoise(x*.047,c.q,12)+(c.soft?0:1.5*vnoise(x*.30,c.q,13)+.55*vnoise(x*1.05,c.q,14));
const zG=(W,g,x)=>g.z+8*vnoise(x*.012,g.q,21);
const gw=(g,x)=>g.w*(1+.22*vnoise(x*.021,g.q,22));
const hC=(W,c,x,o,a)=>c.h*ss(-.22,.10,vnoise(x*.0135,c.q*3.7,15)+c.b)*ss(5,26,o)*(1-ss(180,235,a))*(.86+.34*vnoise(x*.055,c.q,16));
export function frHw(W,z){const F=W.fr;let w=12+2*Math.sin(z*.013+W.m.seed)+12*ss(60,-10,z)+24*ss(W.end-80,W.end+40,z);for(const g of F.G){const t=z-g.pz,d=t<0?-t:Math.max(0,t-g.w);if(d<64)w=Math.min(w,lerp(4.2,w,ss(10,62,d)))}for(const o of F.on){const d=Math.abs(z-o.z);if(d<60)w=Math.min(w,lerp(o.t=='B'?4.7:8,w,ss(12,58,d)))}return w}
// rock towers that stick out of the snow, with couloirs between them
const TC=74;
function tower(W,x,z,o,a){const m=W.m,F=W.fr,sd=m.seed,i=Math.floor(x/TC),j=Math.floor(z/TC);let b=0;for(let u=-1;u<2;u++)for(let v=-1;v<2;v++){const t=F.T.get((i+u)*4096+j+v)??mkT(W,i+u,j+v);if(!t)continue;const dx=(x-t.x)/t.R,dz=(z-t.z)/(t.R*1.35);let r=Math.sqrt(dx*dx+dz*dz);if(r>1.5)continue;r+=.26*vnoise(x*.13,z*.13,sd+9)+.13*vnoise(x*.36,z*.36,sd+10)+.05*vnoise(x*1.1,z*1.1,sd+12);if(r>=1)continue;const q=1-r;b=Math.max(b,t.h*(.62*ss(0,.34,q)+.38*Math.pow(q,1.1)*(1+.5*vnoise(x*.2,z*.2,sd+11))))}return b*ss(14,22,o)*(1-ss(205,250,a))}
function mkT(W,i,j){const F=W.fr,m=W.m,sd=m.seed,k=i*4096+j;let t=null;if(hash(i,j,sd+50)<m.fr.tw){const x=(i+.2+.6*hash(i,j,sd+51))*TC,z=(j+.2+.6*hash(i,j,sd+52))*TC,R=7+9*hash(i,j,sd+53),o=Math.abs(x-W.cx(z))-W.hw(z);if(o>R+16&&z>190&&z<W.vz-230&&!F.G.some(g=>{const q=z-zG(W,g,x);return q>-62-R&&q<g.w+70+R})&&!F.C.some(c=>{const q=z-c.z;return q>0&&q<55&&!c.soft})&&!F.H.some(h=>z>h.z-45&&z<h.z+95)&&!F.Z.some(q=>z>q.z-10&&z<q.e+20&&hash(i,j,3)<.6))t={x,z,R,h:(7+13*hash(i,j,sd+54))*(R/11)}}F.T.set(k,t);return t}
export function HF(W,x,z,M){const F=W.fr,m=W.m,b=W.tab(W.BT,z),d=x-b,a=Math.abs(d),dp=Math.abs(x-W.cx(z)),w=W.hw(z),e=ss(w-1.5,w+3.5,dp),o=Math.max(0,dp-w),sd=m.seed;let y=W.P(z),k=ss(FACE,315,a);
 if(z<-60)k=Math.max(k,ss(-90,-230,z));const env=ss(50,170,z)*(1-ss(W.vz-190,W.vz-90,z)),f=1-k;
 if(dp>w-1.5){const r=ss(2,34,o)*env*f,n1=vnoise(x*.0135+z*.0015,z*.0031,sd),n2=vnoise(x*.031,z*.0085,sd+1);
  y+=e*.45+r*m.fr.sp*(.75-1.9*Math.abs(n1)+.42*(.4-Math.abs(n2)*1.6))+ss(1,26,o)*f*(2.2*vnoise(x*.030,z*.027,5)+.85*vnoise(x*.085,z*.072,7))+ss(0,10,o)*(.26*vnoise(x*.23,z*.19,3)+.09*vnoise(x*.62,z*.55,4))}
 else y+=.09*vnoise(x*.05,z*.05,9);
 for(const c of F.C){const t0=z-c.z;if(t0<-135||t0>112)continue;const t=z-zC(W,c,x,b);if(t<-76||t>34)continue;const h=hC(W,c,x,o,a);if(h<.05)continue;y+=t<0?h*Math.pow((t+76)/76,1.6):c.soft?h*(1-ss(0,3.4+h,t))*.8+.2*h*(1-ss(0,30,t)):h*(1-ss(0,.9+.15*h,t))*.74+.26*h*(1-ss(0,32,t))}
 for(const q of F.Z){if(z<q.z||z>q.e||o<3)continue;const pm=ss(q.z,q.z+22,z)*(1-ss(q.e-22,q.e,z))*ss(-.30,.05,vnoise(x*.015,q.q,31)+.12)*ss(3,17,o)*f;if(pm<.02)continue;let D=0;const gx=x/6-.5,gz=z/6.6-.5,i=Math.floor(gx),j=Math.floor(gz);for(let u=0;u<2;u++)for(let v=0;v<2;v++){const I=i+u,J=j+v,cx=(I+.28+.44*hash(I,J,sd))*6,cz=(J+.28+.44*hash(I,J,sd+1))*6.6,R=2.7+1.0*hash(I,J,sd+2),dx=(x-cx)/R,dz=(z-cz)/R,r2=dx*dx+dz*dz;if(r2<1)D=Math.max(D,(1+1.15*hash(I,J,sd+3))*Math.pow(1-r2*r2,.62))}y+=pm*D}
 if(o>14&&env>.1)y+=tower(W,x,z,o,a)*env;
 if(!W.noG)for(const g of F.G){const t0=z-g.z;if(t0<-62||t0>g.w+26)continue;const rg=ss(7,24,o),z0=zG(W,g,x)+rg*(1.1*vnoise(x*.21,g.q,23)+.5*vnoise(x*.8,g.q,24)),wd=gw(g,x)+rg*(1.0*vnoise(x*.19,g.q,25)+.4*vnoise(x*.9,g.q,26)),t=z-z0,q=1-ss(205,262,a);if(q<=0||t<-48||t>wd+.01)continue;const gd=g.d*ss(1,22,o)*(g.rx==null?1:.0+ss(4,15,Math.abs(x-g.rx)));y+=t<0?gd*q*Math.pow((t+48)/48,1.6):gd*q*(1-ss(0,2.4,t))-g.dp*q*(.86+.2*vnoise(x*.03,z*.05,27))*ss(0,3,t)*(1-ss(wd-3,wd,t))}
 if(k>0)y=lerp(y,W.macro(x,z)+.6*vnoise(x*.1,z*.1,3),k);if(M){M[0]=1-e;M[1]=k}return y}
// things on the mountain ------------------------------------------------------------------------------------------
const near=(L,x,z)=>L.some(q=>x>q.x-q.a&&x<q.x+q.a&&z>q.z-q.b&&z<q.z+q.c);
export function frFree(W,x,z){const F=W.fr,b=W.tab(W.BT,z),a=Math.abs(x-b),o=Math.max(0,Math.abs(x-W.cx(z))-W.hw(z));for(const g of F.G){const t=z-zG(W,g,x);if(t>-20&&t<g.w+26)return true}for(const c of F.C){if(Math.abs(z-c.z)>80)continue;const t=z-zC(W,c,x,b);if(t>-16&&t<34&&hC(W,c,x,o,a)>1.4)return true}const i=Math.floor(x/TC),j=Math.floor(z/TC);for(let u=-1;u<2;u++)for(let v=-1;v<2;v++){const t=F.T.get((i+u)*4096+j+v)??mkT(W,i+u,j+v);if(t&&Math.hypot(x-t.x,z-t.z)<t.R*1.6)return true}return near(F.free,x,z)}
const J=(W,x,z,yaw,h,R,w,fl,aim)=>{const f={x,z,yaw,s:Math.sin(yaw),c:Math.cos(yaw),h,R,w,gap:0,ld:0,len:R,kind:'k',fl,aim,r2:(R+8)**2};f.prof=u=>u<0||u>R?0:h*(u/R)**2;W.features.push(f);return f};
export function frFeatures(W){const m=W.m,F=W.fr,sd=m.seed;F.ropes=[];F.br=[];F.houses=[];F.logs=[];
 const pad=(p)=>{const f={x:p.x,z:p.z,yaw:p.yaw,s:Math.sin(p.yaw),c:Math.cos(p.yaw),h:0,R:0,w:p.w*2,gap:0,ld:0,len:p.l,kind:'pad',prof:()=>0,r2:(p.l+p.r+12)**2};f.hit=(u,v)=>{const y=p.top(u,v);if(y==null)return 0;const x=f.x+u*f.s+v*f.c,z=f.z+u*f.c-v*f.s;return Math.max(0,y-W.H(x,z))};Object.assign(p,{s:f.s,c:f.c});W.features.push(f);F.pads.push(p);return p};
 const bridge=(g,x0,yaw0,hw,kind)=>{let z=zG(W,g,x0);const s=Math.sin(yaw0),c=Math.cos(yaw0);for(let i=0;i<5;i++)z=zG(W,g,x0);const wd=gw(g,x0)+1.5,a=5,len=wd/c+a*2,X=x0-s*a,Z=z-c*a,y0=W.H(X,Z)+.10,y1=W.H(X+s*len,Z+c*len)+.10,s0=(W.H(X+s*.8,Z+c*.8)-W.H(X-s*1.2,Z-c*1.2))/2,cq=(y1-y0-s0*len)/(len*len);
  const dk=u=>y0+s0*u+cq*u*u;const p=pad({x:X,z:Z,yaw:yaw0,w:hw,l:len,r:hw,k:kind,dk,g,top:(u,v)=>u<0||u>len||Math.abs(v)>hw?null:dk(u)});if(kind=='bridge')F.guards.push({...p,w:hw-.15});F.free.push({x:X+s*len/2,z:Z+c*len/2,a:hw+6+Math.abs(s)*len/2,b:len/2+28,c:len/2+48});(kind=='bridge'?F.br:F.ropes).push(p);return p};
 for(const g of F.G){const z=g.pz,x=W.cx(z+g.w/2),yaw=Math.atan2(W.cx(z+g.w+4)-W.cx(z-4),g.w+8);
  // the bridge sits on the piste
  let xb=x,zz=z;for(let k=0;k<5;k++){zz=zG(W,g,xb);xb=W.cx(zz)}bridge(g,xb,yaw,4.1,'bridge');
  const bx=W.tab(W.BT,z),sides=[-1,1];
  for(const s of sides){const off=34+12*hash(g.i,s,sd),xk=x+s*off;if(Math.abs(xk-bx)<185){const zk=zG(W,g,xk)-1.4,R=11,wd=gw(g,xk);J(W,xk,zk-R,0,1.7,R,7.5,14.5,wd+9);F.free.push({x:xk,z:zk,a:11,b:70,c:80})}
   const xl=x+s*(off+32);if(s==(g.i%2?1:-1)){if(Math.abs(xl-bx)<185){g.rx=xl;bridge(g,xl,0,1.5,'rope')}}else if(Math.abs(xl-bx)<185&&m.fr.lg){log(W,xl,zG(W,g,xl)-5,gw(g,xl)+11,0,'Abgrund');}}}
 // giant fallen logs
 for(const l of F.N)for(let i=0;i<3;i++){const z=l.z+i*17-20,s=i%2?1:-1,x=W.cx(z)+s*(W.hw(z)+14+26*hash(i,l.z|0,sd));if(Math.abs(x-W.tab(W.BT,z))<190)log(W,x,z,15+8*hash(i,l.z|0,sd+1),(hash(i,l.z|0,sd+2)-.5)*.3)}
 // houses: back of the roof sticks in the slope, so you can ride up and jump off the front
 for(const q of F.H)for(let i=0;i<q.n;i++){const s=i%2?1:-1,w=9.5+2.5*hash(i,q.i,sd),dd=11.5+4*hash(i,q.i,sd+1),two=q.n>2&&i==1||hash(i,q.i,sd+2)<.22,z=q.z+(i>>1)*34-12+14*hash(i,q.i,sd+3),x=W.cx(z)+s*(W.hw(z)+15+(i>>1)*27+9*hash(i,q.i,sd+4));if(Math.abs(x-W.tab(W.BT,z))>182)continue;mk(x,z,(hash(i,q.i,sd+5)-.5)*.22,w,dd,two)}
 function mk(x,z,yaw,w,dd,two){
  const h=two?5.5:2.8,S=Math.sin(yaw),C=Math.cos(yaw),D=dd/2+1.5,gh=w*.21;let y=1e9;for(const v of[-w/2,0,w/2])y=Math.min(y,W.H(x+S*(dd/2)+C*v,z+C*(dd/2)-S*v));y-=.25;
  const rt=v=>y+.35+h+gh+.66-.42*Math.max(0,Math.abs(v)-.5)+.0,ew=w/2+1.12;
  // l: 0 at the back edge of the roof
  const X=x-S*D,Z=z-C*D,rl=two?22:13,gb=v=>W.H(X+C*v,Z-S*v),B=[];for(let v=-12;v<=12;v++)B.push(Math.max(0,rt(v)-gb(v)));const bk=v=>{v=clamp(v+12,0,23.99);const i=v|0;return lerp(B[i],B[i+1],v-i)};
  const p=pad({x:X,z:Z,yaw,w:ew,l:D*2,r:rl,k:'roof',rl,top:(u,v)=>{const a=Math.abs(v);if(u>=0)return u<=D*2&&a<=ew?rt(v):null;if(u<-rl||a>ew+4)return null;const k=1+u/rl,e=1-ss(ew-.6,ew+4,a);return W.H(X+u*S+v*C,Z+u*C-v*S)+bk(clamp(v,-ew,ew))*k*k*(1.0)*e}});
  p.rt=rt;F.houses.push({x,z,yaw,w,d:dd,h,y,p});F.free.push({x,z,a:w/2+6,b:D+rl+9,c:D+44})}
 // in the village: roofs in the middle of the street, a barn, little bridges over the frozen streams
 {const v=W.vz,ya=z=>Math.atan2(W.cx(z+8)-W.cx(z-8),16);if(m.id=='fr_huetten'){for(const[t,o,w,d]of[[100,-6.6,9.2,12],[196,6.8,9.4,13]])mk(W.cx(v+t)+o,v+t,ya(v+t),w,d,0);F.on.push({z:v+322,t:'B',v:1})}
  if(W.vc.st)for(const t of W.vc.st){const z=v+t-6.5,yaw=ya(v+t),s=Math.sin(yaw),c=Math.cos(yaw),x=W.cx(v+t)-s*6.5,l=13,y0=W.H(x,z)+.06,y1=W.H(x+s*l,z+c*l)+.06,dk=u=>lerp(y0,y1,u/l)+.55*Math.sin(u/l*Math.PI),p=pad({x,z,yaw,w:2.3,l,r:3,k:'bridge',dk,top:(u,q)=>u<0||u>l||Math.abs(q)>2.3?null:dk(u)});F.br.push(p)}}
 // smaller wooden kickers in the open powder
 for(const o of F.on){if(o.t=='B'){const l=17,yaw=Math.atan2(W.cx(o.z+l)-W.cx(o.z),l),s=Math.sin(yaw),c=Math.cos(yaw);o.x=W.cx(o.z);o.yaw=yaw;o.l=l;F.guards.push({x:o.x,z:o.z,s,c,l,w:4.5});F.free.push({x:W.cx(o.z+l/2),z:o.z+l/2,a:14,b:22,c:22})}else{o.x=W.cx(o.z);o.yaw=Math.atan2(W.cx(o.z+8)-W.cx(o.z-8),16);F.free.push({x:o.x,z:o.z,a:24,b:14,c:14})}}}
function log(W,x,z,len,yaw,nm){const s=Math.sin(yaw),c=Math.cos(yaw),R=7.5,h=1.15,f={x:x-s*R,z:z-c*R,yaw,s,c,h,R,w:3.4,gap:0,ld:0,len:R,kind:'p',r2:200};f.prof=u=>u<0||u>R?0:h*(u/R)**2;W.features.push(f);const pts=[],A=W.H(x,z),B=W.H(x+s*len,z+c*len);for(let i=0;i<=8;i++){const t=i/8;pts.push(V3(x+s*len*t,lerp(A,B,t)+1.16,z+c*len*t))}if(!nm){let up=0;for(const q of pts)up=Math.max(up,W.H(q.x,q.z)+.9-q.y);for(const q of pts)q.y+=up}W.rails.push({pts,len,type:3,yaw,w:.18,nm});W.fr.free.push({x:x+s*len/2,z:z+c*len/2,a:6,b:len/2+28,c:len/2+32})}
// natural little kickers all over the face
export function frBumps(W,put){const m=W.m,F=W.fr;let i=0;for(let z=130;z<W.vz-210;z+=21){for(let k=0;k<2;k++){i++;const x=W.tab(W.BT,z)+(hash(i,3,m.seed)-.5)*340,zz=z+18*hash(i,6,m.seed),o=Math.abs(x-W.cx(zz))-Math.max(W.hw(zz),W.hw(zz+14));if(o<5||frFree(W,x,zz)||frFree(W,x,zz+16)||F.Z.some(q=>zz>q.z-20&&zz<q.e+10)||W.features.some(f=>f.kind=='p'&&Math.hypot(f.x-x,f.z-zz)<24))continue;put(x,zz,(hash(i,8,m.seed)-.5)*.5,i)}}}
// queries for the game -------------------------------------------------------------------------------------------
export const padAt=(W,x,z,y)=>{for(const p of W.fr.pads){const dx=x-p.x,dz=z-p.z;if(dx*dx+dz*dz>(p.l+2)**2)continue;const u=dx*p.s+dz*p.c,v=dx*p.c-dz*p.s;if(u>=-.2&&u<=p.l+.2&&Math.abs(v)<=p.w&&(y==null||Math.abs((p.dk?p.dk(u):p.rt(v))-y)<1.1))return p}return null};
export const pitAt=(W,x,z,y)=>{for(const g of W.fr.G){const t0=z-g.z;if(t0<-20||t0>g.w+20)continue;const z0=zG(W,g,x),w=gw(g,x);if(z>z0+.6&&z<z0+w-.2){W.noG=1;const r=W.H(x,z);W.noG=0;if(y<r-5)return{z:z0+w+7}}}return null};
export function crossed(W,a,b){const x=(a.x+b.x)/2,F=W.fr,o={};for(const g of F.G){const w=gw(g,x);if(a.z<zG(W,g,a.x)+2&&b.z>zG(W,g,b.x)+w-1.5&&Math.abs(x-W.cx(g.pz+g.w/2))>6){W.noG=0;o.gorge=Math.round(w+4)}}let h=0;for(const c of F.C){const bb=W.tab(W.BT,c.z);if(a.z<zC(W,c,a.x,bb)+3&&b.z>zC(W,c,b.x,bb)-.5){const q=hC(W,c,a.x,Math.max(0,Math.abs(a.x-W.cx(a.z))-W.hw(a.z)),Math.abs(a.x-bb));if(q>h&&!c.soft)h=q}}if(h>2.6)o.cliff=h;return o}
// meshes ---------------------------------------------------------------------------------------------------------
function Kit(){const pos=[],col=[],nor=[],idx=[],quad=(a,b,c,d,k)=>{const n=V3().crossVectors(b.clone().sub(a),d.clone().sub(a)).normalize(),i=pos.length/3;for(const p of[a,b,c,d]){pos.push(p.x,p.y,p.z);nor.push(n.x,n.y,n.z);col.push(k,k*.97,k*.92)}idx.push(i,i+1,i+2,i,i+2,i+3)},beam=(a,b,r,k=.6,r2=r)=>{const d=b.clone().sub(a).normalize(),u=Math.abs(d.y)>.9?V3(1,0,0):V3(0,1,0),s=V3().crossVectors(d,u).normalize().multiplyScalar(r),t=V3().crossVectors(s,d).normalize().multiplyScalar(r2),P=q=>[[1,1],[1,-1],[-1,-1],[-1,1]].map(([x,y])=>q.clone().addScaledVector(s,x).addScaledVector(t,y)),A=P(a),B=P(b);for(let i=0;i<4;i++){const j=(i+1)%4;quad(A[i],B[i],B[j],A[j],k)}quad(B[0],B[3],B[2],B[1],k);quad(A[0],A[1],A[2],A[3],k)};
 const geo=()=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));g.setIndex(idx);return g};return{quad,beam,geo,pos}}
export function frMesh(W,{house,std,add,geo}){const F=W.fr,m=W.m,g=W.g,own=x=>(W.disp.push(x),x),K=Kit(),S=Kit();
 const wood=own(fx(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.88,side:THREE.DoubleSide}),{key:'timber',col:'{float a=texture2D(uN,vec2(vW.x*.9+vW.z*.35,vW.z*.9-vW.x*.35+vW.y)).g,b=texture2D(uN,vW.xz*3.1+vW.y).b;diffuseColor.rgb*=mix(vec3(.30,.19,.105),vec3(.60,.43,.26),a*.75+b*.3);}'}));
 const snow=own(new THREE.MeshStandardMaterial({color:0xf0f5fb,roughness:.9,side:THREE.DoubleSide})),at=(p,u,v,y)=>V3(p.x+u*p.s+v*p.c,y,p.z+u*p.c-v*p.s);
 // piste bridges: planks, snow on top, railing with X, beams down to the rock
 for(const p of F.br){const n=Math.round(p.l/.4);for(let i=0;i<n;i++){const u=(i+.5)*p.l/n,y=p.dk(u)-.16,k=.55+.4*hash(i,p.z|0);K.beam(at(p,u,-p.w-.25,y),at(p,u,p.w+.25,y),.17,k,.07)}
  for(const v of[-p.w+.5,-1.4,1.4,p.w-.5]){K.beam(at(p,0,v,p.dk(0)-.42),at(p,p.l,v,p.dk(p.l)-.42),.17,.42,.22)}
  const N=Math.max(4,Math.round(p.l/2.6));for(const s of[-1,1]){const v=s*(p.w+.12);for(let i=0;i<=N;i++){const u=i*p.l/N,y=p.dk(u);K.beam(at(p,u,v,y-.6),at(p,u,v,y+1.25),.09,.5);if(i<N){const w=(i+1)*p.l/N,y2=p.dk(w);K.beam(at(p,u,v,y+1.22),at(p,w,v,y2+1.22),.085,.72);K.beam(at(p,u,v,y+.12),at(p,w,v,y2+1.12),.045,.56);K.beam(at(p,u,v,y+1.12),at(p,w,v,y2+.12),.045,.56);S.beam(at(p,u,v,y+1.36),at(p,w,v,y2+1.36),.10,1,.06)}}
   // struts into the walls
   for(const[u,w]of[[p.l*.36,4.2],[p.l*.64,p.l-4.2]]){const b=at(p,w,v*.8,0);b.y=p.dk(w)-9;K.beam(b,at(p,u,v*.8,p.dk(u)-.6),.2,.45)}}
  const L=Math.round(p.l/1),r=[];for(let i=0;i<=L;i++){const u=i*p.l/L;r.push([-1,-.5,.5,1].map((q,j)=>at(p,u,q*(p.w-.35+.2*vnoise(u*.7,j)),p.dk(u)+(Math.abs(q)<1?.05:-.07))))}for(let i=0;i<L;i++)for(let j=0;j<3;j++)S.quad(r[i][j],r[i+1][j],r[i+1][j+1],r[i][j+1],1)}
 // hanging bridges
 for(const p of F.ropes){const n=Math.round(p.l/.42);for(let i=0;i<n;i++){const u=(i+.5)*p.l/n,y=p.dk(u)-.08,k=.5+.45*hash(i,p.z|0,3);K.beam(at(p,u,-p.w,y),at(p,u,p.w,y),.15,k,.04);if(hash(i,p.z|0,4)<.8)S.beam(at(p,u,-p.w*.8,y+.06),at(p,u,p.w*.8,y+.06),.13,1,.035)}for(const s of[-1,1]){const rp=u=>p.dk(u)+1.05+.5*(2*u/p.l-1)**2,M=18;for(const u of[0,p.l]){K.beam(at(p,u,s*(p.w+.18),p.dk(u)-.8),at(p,u,s*(p.w+.18),p.dk(u)+1.75),.13,.5)}for(let i=0;i<M;i++){const a=i*p.l/M,b=(i+1)*p.l/M;K.beam(at(p,a,s*(p.w+.1),rp(a)),at(p,b,s*(p.w+.1),rp(b)),.035,.95);K.beam(at(p,a,s*(p.w+.05),p.dk(a)-.02),at(p,a,s*(p.w+.1),rp(a)),.018,.9);K.beam(at(p,a,s*p.w,p.dk(a)-.12),at(p,b,s*p.w,p.dk(b)-.12),.04,.8)}}}
 // barns over the piste, you ride straight through
 for(const o of F.on){if(o.t=='B'){const p={x:o.x,z:o.z,s:Math.sin(o.yaw),c:Math.cos(o.yaw)},w=5.2,H=4.6,rg=3.0,l=o.l,yb=u=>{const q=at(p,u,0,0);return W.H(q.x,q.z)},y0=yb(0)+H,y1=yb(l)+H+1.2,ty=u=>lerp(y0,y1,u/l);
   for(const s of[-1,1]){for(let i=0;i<l/.45;i++){const u=i*.45+.2,k=.42+.45*hash(i,s,o.z|0),a=at(p,u,s*w,0),lo=W.H(a.x,a.z)-.8;if(hash(i,s,77)<.04)continue;K.beam(V3(a.x,lo,a.z),V3(a.x,ty(u),a.z),.2,k,.05)}for(let i=0;i<=4;i++){const u=i*l/4,a=at(p,u,s*(w-.2),0);K.beam(V3(a.x,W.H(a.x,a.z)-.5,a.z),V3(a.x,ty(u),a.z),.16,.5);K.beam(at(p,u,s*(w-.2),ty(u)-1.2),at(p,u,s*(w-1.5),ty(u)+.15),.09,.55);K.beam(at(p,u,s*(w+.9),ty(u)-.55),at(p,u,0,ty(u)+rg),.12,.5)}
    K.beam(at(p,-.2,s*(w-.1),ty(0)),at(p,l+.2,s*(w-.1),ty(l)),.16,.5);const a=at(p,-1.3,0,ty(0)+rg+.1),b=at(p,l+1.3,0,ty(l)+rg+.1),c=at(p,l+1.3,s*(w+1.2),ty(l)-.7),d=at(p,-1.3,s*(w+1.2),ty(0)-.7);K.quad(a,b,c,d,.5);const U=V3(0,.55,0),O=[a,b,c,d].map(q=>q.clone().add(U));O[2].add(V3(p.c*s*.15,-.12,-p.s*s*.15));O[3].add(V3(p.c*s*.15,-.12,-p.s*s*.15));S.quad(...O,1);S.quad(O[3],O[2],c,d,1);S.quad(O[0],O[3],d,a,1);S.quad(O[1],O[2],c,b,1)}
   for(const u of[0,l]){K.beam(at(p,u,-w,ty(u)),at(p,u,w,ty(u)),.15,.5);for(let v=-w+.2;v<w;v+=.42){const h=rg*(1-Math.abs(v)/w);if(h>.2)K.beam(at(p,u,v,ty(u)),at(p,u,v,ty(u)+h),.2,.45+.4*hash(v*9,u),.05)}}}
  else arch(W,o,own)}
 {const P=own(new THREE.CylinderGeometry(.022,.03,1.7,6)),Q=own(new THREE.BoxGeometry(.5,.3,.02).translate(.26,.62,0)),L=[];for(const q of F.G){const bx=W.tab(W.BT,q.z);for(let x=bx-190;x<=bx+190;x+=9){const z=zG(W,q,x)-7;if(Math.abs(x-W.cx(z))<W.hw(z)+3||F.free.some(k=>k.b>60&&Math.abs(k.x-x)<6&&Math.abs(k.z-z)<30)||F.ropes.some(k=>Math.abs(k.x-x)<4&&Math.abs(k.z-z)<20))continue;L.push([x,W.H(x,z),z])}}if(L.length){const a=new THREE.InstancedMesh(P,std(0x22262b),L.length),b=new THREE.InstancedMesh(Q,std(0xff6a13),L.length),M=new THREE.Matrix4();L.forEach(([x,y,z],i)=>{M.makeRotationY(hash(i,3)*1.2-.6).setPosition(x,y+.75,z);a.setMatrixAt(i,M);b.setMatrixAt(i,M)});for(const o of[a,b]){o.frustumCulled=false;o.castShadow=true;g.add(o);own(o)}}}
 for(const q of F.houses)house(q.x,q.z,q.yaw,q.w,q.d,q.h,q.y);
 for(const[k,mt]of[[K,wood],[S,snow]])if(k.pos.length){const o=new THREE.Mesh(own(k.geo()),mt);o.castShadow=o.receiveShadow=true;o.frustumCulled=false;g.add(o)}
 // snow drifts behind the roofs
 for(const q of F.houses){const p=q.p,pos=[],am=[],ix=[],nu=Math.round(p.rl/.8),W2=p.w+4.2,nv=26;for(let i=0;i<=nu;i++)for(let j=0;j<=nv;j++){const u=-p.rl+i*(p.rl+.5)/nu,v=-W2+2*W2*j/nv,a=at(p,u,v,0),h=W.H(a.x,a.z),t=u>=0?(Math.abs(v)<p.w-.2?p.rt(v)+.03:null):p.top(u,v);pos.push(a.x,t!=null&&t>h+.015?t+.01:h-.14,a.z);am.push(0,0,0);if(i<nu&&j<nv){const k=i*(nv+1)+j;ix.push(k,k+nv+1,k+1,k+1,k+nv+1,k+nv+2)}}const b=own(new THREE.BufferGeometry());b.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));b.setAttribute('aM',new THREE.Float32BufferAttribute(am,3));b.setIndex(ix);b.computeVertexNormals();const o=new THREE.Mesh(b,W.mat);o.castShadow=o.receiveShadow=true;g.add(o)}
 // frozen river at the bottom of the gorges
 if(F.G.length){const pos=[],ix=[];for(const q of F.G){const b0=pos.length/3,bx=W.tab(W.BT,q.z);let i=0;for(let x=bx-215;x<=bx+215;x+=4,i++){const z=zG(W,q,x),w=gw(q,x),r=(w-7.2)/2,c=z+w/2,h=Math.max(W.H(x,c),W.H(x,c-r*.7),W.H(x,c+r*.7))+.06;pos.push(x,h,c-r-.8,x,h,c+r+.8);if(i){const k=b0+i*2;ix.push(k-2,k-1,k,k,k-1,k+1)}}}const b=own(new THREE.BufferGeometry());b.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));b.setIndex(ix);b.computeVertexNormals();const o=new THREE.Mesh(b,own(fx(new THREE.MeshStandardMaterial({color:0x9ccfe4,roughness:.16,metalness:.05,side:THREE.DoubleSide}),{key:'ice',col:'{float a=texture2D(uN,vW.xz*.06).r,b=texture2D(uN,vW.xz*.35).g;diffuseColor.rgb=mix(vec3(.16,.42,.56),vec3(.80,.92,.97),smoothstep(.35,.68,a*.6+b*.45));}'})));o.receiveShadow=true;g.add(o)}}
function arch(W,o,own){const R=11.5,r0=2.6,n=46,m=14,pos=[],ix=[],s=Math.sin(o.yaw),c=Math.cos(o.yaw),y0=W.H(o.x,o.z);for(let i=0;i<=n;i++){const a=-.32+(Math.PI+.64)*i/n;for(let j=0;j<=m;j++){const b=j/m*6.2832,k=r0*(1+.55*Math.pow(Math.abs(Math.cos(a)),2.5)),nn=1+.34*vnoise(a*3.1+o.z,b%6.2832<3.14?b*1.3:(6.2832-b)*1.3,o.z|0)+.16*vnoise(a*9,Math.sin(b)*3,3),rr=k*nn,q=R+rr*Math.cos(b),v=Math.cos(a)*q,h=Math.sin(a)*q*.92,u=rr*Math.sin(b)*1.5;pos.push(o.x+v*c+u*s,y0+h,o.z-v*s+u*c);if(i<n&&j<m){const t=i*(m+1)+j;ix.push(t,t+m+1,t+1,t+1,t+m+1,t+m+2)}}}const g=own(new THREE.BufferGeometry());g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();
 const mt=own(fx(new THREE.MeshStandardMaterial({roughness:.93,side:THREE.DoubleSide}),{key:'archr',vs:'varying vec3 vNw;',vm:'vNw=normalize(mat3(modelMatrix)*normal);',fs:'varying vec3 vNw;'+ROCK,col:'{vec3 n=normalize(vNw);diffuseColor.rgb=mix(rockC(vW),vec3(.90,.93,.97),smoothstep(.55,.75,n.y+(texture2D(uN,vW.xz*.4).g-.5)*.5));}',nor:'{vec3 n=normalize(vNw);normal=normalize((viewMatrix*vec4(normalize(n+rockN(vW)*(1.-smoothstep(.55,.75,n.y))),0.)).xyz);if(!gl_FrontFacing)normal=normal;}'})),q=new THREE.Mesh(g,mt);q.castShadow=q.receiveShadow=true;W.g.add(q)}
// layered mountain rock, used by the cliffs too
export const ROCK=`vec2 rockP(vec3 w){float q=texture2D(uN,w.xz*.021+w.y*.013).g,q2=texture2D(uN,vec2(w.x+w.y*.6,w.z-w.y*.5)*.09).r;return vec2(w.x*.62+w.z*.48+q*9.,w.y+q*11.+q2*3.2+w.x*.18-w.z*.1);}
vec3 rockC(vec3 w){vec2 p=rockP(w);float a=texture2D(uN,p*vec2(.030,.085)).g,b=texture2D(uN,p*vec2(.11,.20)+.3).r,c=texture2D(uN,w.xz*.031+w.y*.02).b,d=texture2D(uN,p*vec2(.55,.8)).g,e=texture2D(uN,p*vec2(.21,.052)+.6).r;
 vec3 k=mix(vec3(.078,.070,.068),vec3(.29,.25,.215),smoothstep(.30,.70,a*.6+b*.45));k=mix(k,vec3(.40,.315,.21),smoothstep(.52,.70,c)*.5);k*=.58+.84*d;k*=1.-.6*smoothstep(.045,.0,abs(b-.47));k*=1.-.5*smoothstep(.04,.0,abs(e-.5));return k;}
vec3 rockN(vec3 w){vec2 p=rockP(w),u=p*vec2(.11,.20)+.3,q=p*vec2(.55,.8);float b=texture2D(uN,u).r,d=texture2D(uN,q).g;vec2 g=vec2(texture2D(uN,u+vec2(.015,0.)).r-b,texture2D(uN,u+vec2(0.,.015)).r-b)*3.4+vec2(texture2D(uN,q+vec2(.02,0.)).g-d,texture2D(uN,q+vec2(0.,.02)).g-d)*1.5;return vec3(-g.x*.8,-g.y,-g.x*.6);}
float rockS(vec3 w){vec2 p=rockP(w);return texture2D(uN,p*vec2(.05,.11)+.1).r*.6+texture2D(uN,p*vec2(.24,.3)).g*.4;}
`;
// wooden side walls of bridges and barns: returns the one you are in and how far out
export const guardAt=(W,x,z)=>{for(const p of W.fr.guards){const dx=x-p.x,dz=z-p.z;if(dx*dx+dz*dz>(p.l+3)**2)continue;const u=dx*p.s+dz*p.c,v=dx*p.c-dz*p.s;if(u>.6&&u<p.l-.6&&Math.abs(v)<p.w+1.2)return{p,v}}return null};
export function frGoals(W){const F=W.fr,n=k=>k.length,L=[['drop','Felsen springen',Math.min(3,n(F.C.filter(c=>!c.soft)))],['roof','Über ein Dach fahren',Math.min(3,n(F.houses))]];if(n(F.G))L.push(['gorge','Über die Schlucht springen',Math.min(2,n(F.G))]);if(n(F.ropes))L.push(['rope','Über eine Hängebrücke',1]);if(n(W.rails.filter(r=>r.type==3)))L.push(['log','Auf einem Baumstamm sliden',1]);L.push(['pow','Meter im Pulver',F.Z.length>3?1200:800]);return L.filter(g=>g[2]>0).map(([k,t,m])=>({k,t,m,n:0}))}
