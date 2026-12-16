import * as THREE from 'three';
export {THREE};
export const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x, lerp=(a,b,t)=>a+(b-a)*t, ss=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)}, damp=(a,b,k,dt)=>lerp(a,b,1-Math.exp(-k*dt));
export const V3=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
export function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
export const hash=(x,y,s=0)=>{let n=Math.imul(x|0,374761393)+Math.imul(y|0,668265263)+Math.imul(s|0,1274126177)|0;n=Math.imul(n^n>>>13,1274126177);return((n^n>>>16)>>>0)/4294967296};
export const vnoise=(x,y,s=0)=>{const i=Math.floor(x),j=Math.floor(y);x-=i;y-=j;x=x*x*(3-2*x);y=y*y*(3-2*y);const a=hash(i,j,s),b=hash(i+1,j,s),c=hash(i,j+1,s),d=hash(i+1,j+1,s);return(a+(b-a)*x+(c-a)*y+(a-b-c+d)*x*y)*2-1};
// season: 0 winter (ski, snowboard), 1 summer (mountain bike)
export const SE={v:0};
// shared uniforms
export const U={uN:{value:null},uSun:{value:V3(0,1,0)},uSunC:{value:new THREE.Color()},uT:{value:0},uMapN:{value:null},uTree:{value:0},uNight:{value:0},uGl:{value:null},uLa:{value:0},uSe:{value:0},uG1:{value:new THREE.Color()},uG2:{value:new THREE.Color()},uD1:{value:new THREE.Color()},uMg:{value:V3(-5120,-3000,10240)}};
export function noiseTex(){const n=256,d=new Uint8Array(n*n*4),g=(sd,per,x,y)=>{const i=Math.floor(x),j=Math.floor(y);let u=x-i,v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);const h=(a,b)=>hash((a%per+per)%per,(b%per+per)%per,sd);return lerp(lerp(h(i,j),h(i+1,j),u),lerp(h(i,j+1),h(i+1,j+1),u),v)};
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){for(let c=0;c<3;c++){let s=0,a=.5,p=c==2?32:8;for(let o=0;o<(c==2?3:5);o++){s+=a*g(c*9+o,p,x/n*p,y/n*p);a*=.5;p*=2}d[(y*n+x)*4+c]=255*s}d[(y*n+x)*4+3]=255*hash(x,y,77)}
 const t=new THREE.DataTexture(d,n,n);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.anisotropy=8;t.needsUpdate=true;return t}
// aerial perspective in the fog chunk
THREE.ShaderChunk.fog_pars_vertex=`#ifdef USE_FOG
varying vec3 vFogP;
#endif`;
THREE.ShaderChunk.fog_vertex=`#ifdef USE_FOG
vFogP=mvPosition.xyz;
#endif`;
THREE.ShaderChunk.fog_pars_fragment=`#ifdef USE_FOG
uniform vec3 fogColor;varying vec3 vFogP;uniform float fogDensity;uniform vec3 uSun;uniform vec3 uSunC;
#endif`;
THREE.ShaderChunk.fog_fragment=`#ifdef USE_FOG
{float fd=length(vFogP);vec3 dv=(vec4(vFogP,0.)*viewMatrix).xyz;vec3 dn=dv/max(fd,1e-3);float hk=.0011;float a=dv.y*hk;float ig=abs(a)<1e-3?1.:(1.-exp(-a))/a;
float f=1.-exp(-fd*fogDensity*clamp(ig,.15,3.));vec3 fc=fogColor+uSunC*.16*pow(max(dot(dn,uSun),0.),6.);gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,f*.94);}
#endif`;
export function fx(mat,{vs='',vm='',bn='',bv='',fs='',col='',nor='',emi='',rough='',key='',uni={},local=false}={}){
 mat.onBeforeCompile=s=>{Object.assign(s.uniforms,U,uni);
  const dec='uniform sampler2D uN;uniform float uT;';
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;varying vec3 vR;\n'+vs).replace('#include <fog_vertex>','#include <fog_vertex>\nvec4 wpx=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nwpx=instanceMatrix*wpx;\n#endif\nvW=(modelMatrix*wpx).xyz;vR=position;\n'+vm);
  if(bn)s.vertexShader=s.vertexShader.replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\n'+bn).replace('#include <begin_vertex>','#include <begin_vertex>\n'+bv);
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW;varying vec3 vR;\n'+dec+fs).replace('#include <map_fragment>','#include <map_fragment>\n'+col).replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\n'+nor).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n'+emi).replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n'+rough)};
 mat.customProgramCacheKey=()=>key+vs+vm+bn+bv+fs+col+nor+emi+rough;return mat}
export async function loadBytes(u,on){const r=await fetch(u);if(!r.ok)throw Error(u);if(!r.body)return r.arrayBuffer();const rd=r.body.getReader(),c=[];let n=0;for(;;){const{done,value}=await rd.read();if(done)break;c.push(value);n+=value.length;on&&on(value.length)}return new Blob(c).arrayBuffer()}
export async function img(u,on){const b=await createImageBitmap(new Blob([await loadBytes(u,on)]),{colorSpaceConversion:'none',premultiplyAlpha:'none'});return b}
