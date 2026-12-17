// Ice canyons under the glacier. You fly in over the edge, ride through under the snow, light falls in through
// holes in the roof, and at the end the floor comes back up to the surface.
// The mountain is a height field, so every canyon is a deep cut in it; the snow roof on top is a second layer that
// only exists while you are above it (W.under = 0).
import {THREE,V3,clamp,lerp,ss,hash,vnoise,fx} from './core.js';
// z: start, l: length, off: distance from the piste (0 = the piste itself goes through), w: half width, D: depth, f: frozen falls at these metres
const KAVE={fr_eis:[{z:290,l:270,off:44,w:11.5,D:15,f:[150]},{z:630,l:200,off:-43,w:10.5,D:13,f:[]},{z:975,l:285,off:0,w:15,D:17,f:[],soft:1},{z:1395,l:390,off:46,w:12.5,D:19,f:[135,235]},{z:1490,l:220,off:-44,w:10.5,D:14,f:[110]},{z:1945,l:260,off:-48,w:16.5,D:22,f:[120]},{z:2345,l:270,off:44,w:11.5,D:16,f:[90,165]},{z:2655,l:215,off:-44,w:12,D:15,f:[]}],
 fr_kar:[{z:1215,l:215,off:-46,w:12,D:15,f:[100]}],fr_schlucht:[{z:1640,l:200,off:46,w:11.5,D:14,f:[]}],fr_wald:[{z:2090,l:200,off:-45,w:11.5,D:14,f:[]}]};
export function iceInit(W){const F=W.fr;F.K=(KAVE[W.m.id]||[]).map((k,i)=>{k={...k,i,q:i*2.37+W.m.seed*.17,S:[]};let a=k.soft?74:44;const e=k.l-(k.soft?88:72);while(a<e-14){const b=Math.min(e,a+46+30*hash(i,a|0,9));k.S.push([a,b]);a=b+15+7*hash(i,b|0,8)}return k})}
const kc=(W,k,z)=>W.cx(z)+k.off+(k.off?5.5*vnoise(z*.012,k.q,51):0);
const kw=(k,z,s)=>k.w*(1+.15*vnoise(z*.021,k.q+s*3.1,52)+.05*vnoise(z*.11,k.q+s*5.3,53));
const kD=(k,t)=>k.D*ss(0,k.soft?95:36,t)*(1-ss(k.l-(k.soft?115:100),k.l,t));
const PW=4.6;
// the canyon at this spot, or null. v: metres from the middle, u: 0 middle .. 1 wall
export function kAt(W,x,z,m=0){const L=W.fr.K;for(let i=0;i<L.length;i++){const k=L[i],t=z-k.z;if(t<=0-m||t>=k.l+m)continue;const v=x-kc(W,k,z);if(v<-k.w*1.25-m||v>k.w*1.25+m)continue;const w=kw(k,z,v<0?-1:1);if(Math.abs(v)<w+m)return{k,t,v,w,u:Math.abs(v)/w}}return null}
// how much other things have to stay away (0 free .. 1 canyon)
export function kNear(W,x,z){let b=0;for(const k of W.fr.K){const t=z-k.z;if(t<-60||t>k.l+45)continue;const a=Math.abs(x-kc(W,k,z))-k.w*1.15;if(a<22)b=Math.max(b,ss(22,6,a)*ss(-60,-30,t)*(1-ss(k.l+15,k.l+45,t)))}return b}
export function kCut(W,x,z){const q=kAt(W,x,z,W.kM?Math.min(2.3,.7+.8*W.kM):0);if(!q)return 0;const{k,t}=q,D=kD(k,t);let u=q.u;if(W.kM)u=lerp(u,Math.abs(q.v)/(q.w+Math.min(2.3,.7+.8*W.kM)),ss(.5,.72,u)); // the snow mesh stays behind the ice wall
 let y=-D*(1-Math.pow(u,PW));const f=1-u*u;for(const a of k.f){const s=t-a-2.2*vnoise(x*.16,k.q+a,54);if(s<-46||s>26)continue;const h=3.6*f;y+=s<0?h*Math.pow((s+46)/46,1.6):h*(1-ss(0,1.8,s))*.75+.25*h*(1-ss(0,26,s))}return y}
const surf=(W,x,z)=>{W.noK=1;const y=W.H(x,z);W.noK=0;return y};
const covered=(k,t,v)=>{for(const[a,b]of k.S){const n=2.6*vnoise(v*.22,k.q+a,55);if(t>a+n&&t<b+n*.8)return 1}return 0};
// snow roof as ground, 0 where there is none
export function kRoof(W,x,z){const q=kAt(W,x,z);return q&&covered(q.k,q.t,q.v)?Math.max(0,surf(W,x,z)-W.H(x,z)):0}
const ceilD=(k,u,v,t)=>1.3+1.9*u*u+.55*vnoise(v*.3,t*.22,k.q*7+1)+.25*vnoise(v*.9,t*.8,k.q*7+2);
// keeps W.under up to date, p = feet of the rider
export function kUnder(W,p){const q=kAt(W,p.x,p.z);if(!q){W.under=0;return null}const s=surf(W,p.x,p.z);if(p.y<s-1.3)W.under=1;else if(p.y>s-.4)W.under=0;q.s=s;q.roof=covered(q.k,q.t,q.v);q.c=q.roof?s-ceilD(q.k,q.u,q.v,q.t):1e9;return q}
// in the air: ceiling and walls. returns how hard the wall was hit
export function kAir(W,c,v){const q=kAt(W,c.x,c.z,1.5);if(!q||!W.under)return 0;const s=surf(W,c.x,c.z);if(covered(q.k,q.t,q.v)){const y=s-ceilD(q.k,q.u,q.v,q.t)-1;if(c.y>y){c.y=y;if(v.y>0)v.y*=-.15}}
 const D=kD(q.k,q.t);if(D<4)return 0;const h=clamp((c.y-(s-D))/D,0,1),lim=q.w*Math.max(.62,Math.pow(h,1/PW))-.75,o=Math.abs(q.v)-lim;if(o<=0||c.y>s)return 0;const z=c.z,yw=Math.atan2(kc(W,q.k,z+4)-kc(W,q.k,z-4),8),g=Math.sign(q.v),nx=Math.cos(yw)*g,nz=-Math.sin(yw)*g,d=v.x*nx+v.z*nz;c.x-=g*o;if(d>0){v.x-=nx*d*1.3;v.z-=nz*d*1.3;return d}return 0}
// camera stays inside
export function kCam(W,c){if(!W.under)return;const q=kAt(W,c.x,c.z,4);if(!q)return;const s=surf(W,c.x,c.z),D=kD(q.k,q.t);if(D<3)return;const l=q.w*.80;if(Math.abs(q.v)>l)c.x-=Math.sign(q.v)*(Math.abs(q.v)-l);const g=W.H(c.x,c.z)+.5;if(covered(q.k,q.t,q.v))c.y=Math.min(c.y,s-ceilD(q.k,q.u,q.v,q.t)-.8);if(c.y<g)c.y=g}
export const kFree=(W,x,z)=>W.fr.K.some(k=>{const t=z-k.z;return t>-34&&t<k.l+26&&Math.abs(x-kc(W,k,z))<k.w*1.2+4});
export function iceFeatures(W,J){const F=W.fr;for(const k of F.K)if(!k.soft){const z=k.z-7.4,x=kc(W,k,z);J(W,x,z,Math.atan2(kc(W,k,z+12)-x,12),1.15,7,9)}}
const ICE=`float iceH(vec3 p){vec2 q=vec2(p.z*.16+p.x*.05,p.y*.30);return texture2D(uN,q*.55).r*.62+texture2D(uN,q*1.5+.4).g*.31+texture2D(uN,q*4.3).b*.07;}`;
export function iceMesh(W,{std,add,geo}){const F=W.fr;if(!F.K.length)return;const g=W.g,own=x=>(W.disp.push(x),x);
 const mat=own(fx(new THREE.MeshStandardMaterial({roughness:.30,metalness:0,side:THREE.DoubleSide,envMapIntensity:1.15}),{key:'grotte',vs:'attribute vec2 aL;varying vec2 vL;varying vec3 vNw;',vm:'vL=aL;vNw=normal;',fs:'varying vec2 vL;varying vec3 vNw;'+ICE,
  col:`float ih=iceH(vW);float st=texture2D(uN,vec2(vW.z*.018+vW.x*.012,vW.y*.42+ih*.35)).g;float cr=smoothstep(.035,.0,abs(texture2D(uN,vec2(vW.z*.07+vW.x*.03,vW.y*.10)).r-.5));
   vec3 ic=mix(vec3(.035,.20,.36),vec3(.22,.60,.76),smoothstep(.28,.72,ih*.6+st*.5));ic=mix(ic,vec3(.80,.93,.98),smoothstep(.60,.74,st)*.55+cr*.35);ic=mix(ic,vec3(.90,.95,.99),smoothstep(.72,1.,vL.y));diffuseColor.rgb=ic;`,
  nor:`{float e=.14,h0=iceH(vW);vec3 b=vec3(iceH(vW+vec3(e,0.,0.))-h0,iceH(vW+vec3(0.,e,0.))-h0,iceH(vW+vec3(0.,0.,e))-h0)/e;vec3 n=normalize(vNw);b-=n*dot(b,n);n=normalize(n-b*1.5/(1.+length(vW-cameraPosition)*.03));normal=normalize((viewMatrix*vec4(n,0.)).xyz);if(dot(normal,normalize(vViewPosition))<0.)normal=-normal;}`,
  emi:`{float h1=iceH(vW);vec3 V=normalize(cameraPosition-vW);float fr=pow(1.-abs(dot(normalize(vNw),V)),2.5);totalEmissiveRadiance+=mix(vec3(.006,.060,.125),vec3(.07,.36,.50),vL.x)*(.45+1.15*smoothstep(.3,.7,h1))+vec3(.05,.22,.32)*fr*(.35+vL.x);}`}));
 const cones=[],gems=[];
 for(const k of F.K){const P=[],A=[],I=[],st=1.4,n=Math.ceil(k.l/st),US=[.56,.64,.71,.78,.84,.89,.93,.965,.99,1.015,1.06];
  const light=(t)=>{let d=99;const e=[[-9,k.S.length?k.S[0][0]:999],...k.S.slice(1).map((s,i)=>[k.S[i][1],s[0]]),[k.S.length?k.S.at(-1)[1]:0,k.l+9]];for(const[a,b]of e)d=Math.min(d,t<a?a-t:t>b?t-b:0);return Math.exp(-d/17)},push=(x,y,z,l,s)=>{P.push(x,y,z);A.push(l,s);return P.length/3-1};
  for(const s of[-1,1]){let pr=null;for(let j=0;j<=n;j++){const t=Math.min(k.l-.05,Math.max(.05,j*st)),z=k.z+t,c=kc(W,k,z),w=kw(k,z,s),D=kD(k,t),sf=surf(W,c+s*w*1.07,z),lt=light(t),row=[];for(const u of US){const x=c+s*w*u,r=.34*vnoise(z*.45,u*9,k.q+s)+.16*vnoise(z*1.3,u*21,k.q+s),y=u>1?surf(W,x,z)+(u>1.05?-.5:.10):W.H(x,z),q=ss(.60,.80,u)*Math.min(1,D/5);row.push(push(x-s*q*(u>1?.1:.30+r),y+(u<.6?-.16:u>1?0:.10*q)-(D<.8?.35*(1-D/.8):0),z,lt,u>.98?1:ss(.66,.56,u)*.9))}if(pr)for(let i=1;i<row.length;i++){const a=pr[i-1],b=pr[i],d=row[i-1],e=row[i];s>0?I.push(a,d,b,b,d,e):I.push(a,b,d,b,e,d)}pr=row}}
  // roof: ice below, snow above, and the edge in between
  const T=[],TM=[],TI=[],nv=22;for(const[a,b]of k.S){const m=Math.ceil((b-a)/st);let p0=null,p1=null;for(let j=0;j<=m;j++){const lo=[],hi=[];for(let i=0;i<=nv;i++){const e=-1+2*i/nv,z1=k.z+a+(b-a)*j/m,v0=e*k.w,nn=2.6*vnoise(v0*.22,k.q+a,55),z=k.z+lerp(a+nn,b+nn*.8,j/m),t=z-k.z,c=kc(W,k,z),w=kw(k,z,e<0?-1:1),x=c+e*w*1.03,s=surf(W,x,z),cd=ceilD(k,Math.abs(e),e*w,t);lo.push(push(x,s-cd,z,light(t),0));hi.push(T.length/3);T.push(c+e*(w+1.6),surf(W,c+e*(w+1.6),z)+(Math.abs(e)>.97?-.12:.05),z);TM.push(0,0,0);if(Math.abs(e)<.93){const r=hash(i*7+j*131,k.i,a|0);const ed=j==0||j==m;if(r<(ed?.9:.10))for(let q=0;q<(ed?2:1);q++)cones.push([x+(hash(i,j,q+3)-.5)*.9,s-cd+.15,z+(hash(i,j,q+6)-.5)*.6,(ed?.5:.35)+1.9*Math.pow(hash(i,j,q+9),2.2)])}}
    if(p0)for(let i=1;i<=nv;i++){I.push(p0[i-1],p0[i],lo[i-1],p0[i],lo[i],lo[i-1]);TI.push(p1[i-1],hi[i-1],p1[i],p1[i],hi[i-1],hi[i])}
    if(j==0||j==m){let l=null;for(let i=0;i<=nv;i++){const o=lo[i]*3,h=hi[i]*3,ed=[push(P[o],P[o+1],P[o+2],1,0),push((P[o]+T[h])/2,(P[o+1]+T[h+1])/2+.1,P[o+2]+(j?.22:-.22),1,.75),push(T[h],T[h+1],T[h+2],1,1)];if(l)for(let y=1;y<3;y++)I.push(l[y-1],l[y],ed[y-1],l[y],ed[y],ed[y-1]);l=ed}}
    p0=lo;p1=hi}}
  const b=own(new THREE.BufferGeometry());b.setAttribute('position',new THREE.Float32BufferAttribute(P,3));b.setAttribute('aL',new THREE.Float32BufferAttribute(A,2));b.setIndex(I);b.computeVertexNormals();const o=new THREE.Mesh(b,mat);o.castShadow=o.receiveShadow=true;g.add(o);
  // snow along the rim
  for(const s of[-1,1]){let p=-1;for(let j=0;j<=n;j++){const t=Math.min(k.l,j*st),z=k.z+t,c=kc(W,k,z),w=kw(k,z,s),q=T.length/3,f=ss(.3,2,kD(k,t))*.07-.03;[w*1.0-.25,w+1.2,w+2.6,w+4].forEach((a,i)=>{const x=c+s*a;T.push(x,surf(W,x,z)+(i==3?-.12:f+(i?0:.05)),z);TM.push(0,0,0)});if(p>=0)for(let i=0;i<3;i++){const a=p+i,b=q+i;s>0?TI.push(a,b,a+1,a+1,b,b+1):TI.push(a,a+1,b,a+1,b+1,b)}p=q}}
  if(T.length){const r=own(new THREE.BufferGeometry());r.setAttribute('position',new THREE.Float32BufferAttribute(T,3));r.setAttribute('aM',new THREE.Float32BufferAttribute(TM,3));r.setIndex(TI);r.computeVertexNormals();const q=new THREE.Mesh(r,W.mat);q.castShadow=q.receiveShadow=true;g.add(q)}
  // crystals at the foot of the walls
  for(let t=52;t<k.l-84;t+=8.5){const s=hash(t|0,k.i,21)<.5?-1:1;if(hash(t|0,k.i,22)<.25)continue;const z=k.z+t,u=.82+.06*hash(t|0,k.i,23),x=kc(W,k,z)+s*kw(k,z,s)*u,y=W.H(x,z),hue=hash(t|0,k.i,24);for(let i=0;i<5;i++)gems.push([x+(hash(i,t|0,25)-.5)*1.5,y-.25,z+(hash(i,t|0,26)-.5)*1.8,.5+1.5*hash(i,t|0,27),-s*(.25+.5*hash(i,t|0,28)),(hash(i,t|0,29)-.5)*.9,hue])}
  // way in: blue flags on both sides and a board
  if(!k.soft){const z=k.z-9,x=kc(W,k,z),bl=std(0x1d8fe0,.7),po=std(0x20252b,.6);for(const s of[-1,1])for(const a of[0,9,18]){const X=x+s*(7+a*.35),Z=z-a,y=W.H(X,Z);add(geo(new THREE.CylinderGeometry(.03,.04,2.6,6)),po,X,y+1.2,Z);add(geo(new THREE.BoxGeometry(.8,.5,.03)),bl,X+.42,y+2.2,Z)}
   const c=document.createElement('canvas');c.width=512;c.height=128;const q=c.getContext('2d');q.fillStyle='#0d4f86';q.fillRect(0,0,512,128);q.strokeStyle='#bfe8ff';q.lineWidth=8;q.strokeRect(8,8,496,112);q.fillStyle='#fff';q.font='900 62px Rubik,Arial';q.textAlign='center';q.textBaseline='middle';q.fillText('EISSCHLUCHT',256,68,460);const t=own(new THREE.CanvasTexture(c));t.colorSpace=THREE.SRGBColorSpace;const X=x+11.5,Z=z-3,y=W.H(X,Z),e=new THREE.Mesh(own(new THREE.PlaneGeometry(4.4,1.1)),own(new THREE.MeshStandardMaterial({map:t,side:THREE.DoubleSide,roughness:.7})));e.position.set(X,y+2.6,Z);e.rotation.y=Math.PI+.25;g.add(e);for(const s of[-1.8,1.8])add(geo(new THREE.CylinderGeometry(.06,.07,3.4,6)),po,X+s,y+1.5,Z+.06)}}
 const M=new THREE.Matrix4(),Q=new THREE.Quaternion(),E=new THREE.Euler();
 if(cones.length){const q=own(new THREE.ConeGeometry(.11,1,6,1,true).rotateX(Math.PI).translate(0,-.5,0)),o=new THREE.InstancedMesh(q,own(new THREE.MeshStandardMaterial({color:0xbfe9fb,roughness:.08,emissive:0x1c6f96,emissiveIntensity:.55})),cones.length);cones.forEach(([x,y,z,h],i)=>o.setMatrixAt(i,M.makeScale(.7+h*.7,h,.7+h*.7).setPosition(x,y,z)));o.frustumCulled=false;g.add(own(o))}
 if(gems.length){const q=own(new THREE.CylinderGeometry(.02,.16,1,6).translate(0,.5,0)),o=new THREE.InstancedMesh(q,own(new THREE.MeshStandardMaterial({roughness:.12,emissive:0xffffff,emissiveIntensity:1})),gems.length);o.material.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>','totalEmissiveRadiance=vColor*1.25;')};const C=new THREE.Color();gems.forEach(([x,y,z,h,rz,rx,u],i)=>{o.setMatrixAt(i,M.compose(V3(x,y,z),Q.setFromEuler(E.set(rx,0,rz)),V3(1+h*.5,h,1+h*.5)));o.setColorAt(i,C.set(u<.55?'#2bd0ff':u<.82?'#7c6bff':'#36ffc9'))});o.frustumCulled=false;g.add(own(o))}}
