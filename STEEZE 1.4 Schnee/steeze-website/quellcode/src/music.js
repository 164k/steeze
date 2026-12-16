// Music for the in-game phone: own beats rendered on the fly plus the player's own files (kept in this browser).
const N=m=>440*Math.pow(2,(m-69)/12);
const BEATS=[
 {n:'Powder Lofi',bpm:78,sw:.16,ch:[[50,57,60,65],[55,59,62,65],[48,55,59,64],[57,60,64,67]],kick:[0,7,10],sn:[4,12],hat:2,key:'ep',bass:[0,0,7,10],lp:1400,crk:1},
 {n:'Kicker Trap',bpm:140,sw:0,half:1,ch:[[45,52,57,60],[41,48,53,57],[48,52,55,60],[43,50,55,59]],kick:[0,6,14],sn:[8],hat:1,key:'bell',bass:[0,0,0,0],sub:1,lp:5200},
 {n:'Gondola House',bpm:124,sw:0,ch:[[57,60,64,67],[53,57,60,64],[55,59,62,67],[52,55,59,62]],kick:[0,4,8,12],sn:[4,12],hat:'off',key:'stab',bass:[0,0,0,0],lp:4200},
 {n:'Après Synth',bpm:104,sw:0,ch:[[52,59,64,67],[48,55,60,64],[55,59,62,67],[50,57,62,66]],kick:[0,8],sn:[4,12],hat:2,key:'arp',bass:[0,0,0,0],lp:3600}];
async function render(b){const sr=32000,st=60/b.bpm/4,bars=16,len=bars*16*st,c=new OfflineAudioContext(2,Math.ceil(len*sr),sr),out=c.createDynamicsCompressor(),mg=c.createGain();mg.gain.value=.62;out.connect(mg).connect(c.destination);const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=b.lp;lp.connect(out);
 const nb=c.createBuffer(1,sr,sr),nd=nb.getChannelData(0);let s=7;for(let i=0;i<sr;i++){s=(s*16807)%2147483647;nd[i]=s/1073741823.5-1}
 const env=(g,t,a,v,d)=>{g.gain.setValueAtTime(.0001,t);g.gain.linearRampToValueAtTime(v,t+a);g.gain.exponentialRampToValueAtTime(.0001,t+a+d)};
 const osc=(ty,f,t,v,a,d,to=lp,det=0)=>{if(t+.02>=len)return null;const o=c.createOscillator(),g=c.createGain();o.type=ty;o.frequency.value=f;o.detune.value=det;env(g,t,a,v,d);o.connect(g).connect(to);o.start(t);o.stop(Math.min(len,t+a+d+.03));return o};
 const noise=(t,v,d,f,ty='highpass')=>{if(t+.01>=len)return;const n=c.createBufferSource(),F=c.createBiquadFilter(),g=c.createGain();n.buffer=nb;F.type=ty;F.frequency.value=f;env(g,t,.001,v,d);n.connect(F).connect(g).connect(out);n.start(t,(t*7.3)%.5);n.stop(Math.min(len,t+d+.02))};
 for(let B=0;B<bars;B++){const T=B*16*st,ch=b.ch[(b.half?B>>1:B)%4],quiet=B<2,fill=B%8==7,brk=B>=8&&B<10;
  for(let i=0;i<16;i++){const t=T+i*st+(i%2?b.sw*st:0),h=((B*16+i)*2654435761>>>0)/4294967296;
   if(b.kick.includes(i)&&!brk){const o=osc('sine',150,t,.95,.002,b.sub?.2:.26,out);o&&o.frequency.exponentialRampToValueAtTime(44,t+.09)}
   if(b.sn.includes(i)&&!quiet){noise(t,.42,.16,1500,'bandpass');osc('triangle',190,t,.28,.001,.1,out)}
   const hat=b.hat=='off'?i%4==2:b.hat==1?true:i%2==0;if(hat&&!quiet)noise(t,(b.hat==1?.07:.11)*(i%4==0?1.3:1)*(.7+.5*h),b.hat=='off'?.07:.03,7500);if(b.hat==1&&!quiet&&(i==11||fill&&i>11))for(let k=1;k<3;k++)noise(t+k*st/3,.06,.02,8000)}
  const r=ch[0]-(ch[0]>50?24:12);if(b.sub){if(!brk)for(const i of[0,6,14])osc('sine',N(r),T+i*st,.6,.004,i==14?.2:st*5,out)}else if(b.key=='stab'||b.key=='arp'){if(!quiet)for(let i=0;i<16;i+=2)if(b.key=='arp'||i%4==2)osc(b.key=='arp'?'sawtooth':'square',N(r+(i==14?12:0)),T+i*st,.17,.004,st*1.6)}else for(const i of[0,6,10])osc('triangle',N(r+(i==10?7:0)),T+i*st,.42,.008,st*3.6);
  if(b.key=='ep')for(const q of[0,10])ch.forEach((m,k)=>{osc('sine',N(m+12),T+q*st+k*.012,.13,.01,q?1:1.9);osc('triangle',N(m),T+q*st+k*.012,.09,.01,q?.8:1.6,lp,4)});
  if(b.key=='bell')for(const[i,k]of[[0,2],[3,3],[6,1],[8,2],[11,3],[13,1]])if(!(B%4==3&&i>8)){const f=N(ch[k]+12);osc('sine',f,T+i*st,.13,.003,.7);osc('sine',f*2.76,T+i*st,.035,.002,.3)}
  if(b.key=='stab')for(const i of[0,3,6,10,13])if(!quiet||i==0)ch.forEach(m=>{osc('sawtooth',N(m),T+i*st,.055,.004,.2,lp,7);osc('sawtooth',N(m),T+i*st,.055,.004,.2,lp,-7)});
  if(b.key=='arp'){for(let i=0;i<16;i++)osc('square',N(ch[[0,1,2,3,2,1,3,2][i%8]]+12),T+i*st,.055,.003,.18);ch.forEach(m=>{osc('sawtooth',N(m),T,.028,.3,16*st*.8,lp,9);osc('sawtooth',N(m),T,.028,.3,16*st*.8,lp,-9)})}
 }
 if(b.crk)for(let i=0;i<len*7;i++){const t=len*((i*2654435761>>>0)/4294967296);noise(t,.02+.03*((i*7)%5)/5,.004,3000)}
 const a=await c.startRendering(),L=a.getChannelData(0),R=a.getChannelData(1),n=L.length,v=new DataView(new ArrayBuffer(44+n*4)),w=(o,x)=>{for(let i=0;i<x.length;i++)v.setUint8(o+i,x.charCodeAt(i))};let pk=.01;for(let i=0;i<n;i++)pk=Math.max(pk,Math.abs(L[i]),Math.abs(R[i]));const k=.89/pk;
 w(0,'RIFF');v.setUint32(4,36+n*4,true);w(8,'WAVEfmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,2,true);v.setUint32(24,sr,true);v.setUint32(28,sr*4,true);v.setUint16(32,4,true);v.setUint16(34,16,true);w(36,'data');v.setUint32(40,n*4,true);for(let i=0;i<n;i++){v.setInt16(44+i*4,L[i]*k*32767,true);v.setInt16(46+i*4,R[i]*k*32767,true)}return new Blob([v.buffer],{type:'audio/wav'})}
const idb=(m,f)=>new Promise((res,rej)=>{const o=indexedDB.open('steeze-musik',1);o.onupgradeneeded=()=>o.result.createObjectStore('f',{autoIncrement:true});o.onerror=()=>rej(o.error);o.onsuccess=()=>{const t=o.result.transaction('f',m),r=f(t.objectStore('f'));t.oncomplete=()=>{res(r&&r.result);o.result.close()};t.onerror=t.onabort=()=>{rej(t.error);o.result.close()}}});
export class Music{
 constructor(on,vol){this.on=on;this.L=BEATS.map(b=>({n:b.n,a:'STEEZE Beats',b}));this.i=0;this.el=new Audio();this.vol=vol;this.el.volume=vol;this.el.addEventListener('ended',()=>this.go(1));for(const e of['play','pause','timeupdate','loadedmetadata'])this.el.addEventListener(e,()=>this.on(e));this.load()}
 get playing(){return!this.el.paused&&!!this.el.src}
 get cur(){return this.L[this.i]}
 async load(){try{const r=await idb('readonly',s=>s.getAll()),k=await idb('readonly',s=>s.getAllKeys());r.forEach((f,i)=>this.L.push({n:f.n,a:'Deine Musik',f:f.f,k:k[i]}));this.on('list')}catch(e){}}
 async add(fs){let n=0;for(const f of fs){if(!/^audio\//.test(f.type)&&!/\.(mp3|m4a|aac|ogg|opus|wav|flac)$/i.test(f.name))continue;const t={n:f.name.replace(/\.[^.]+$/,'').slice(0,80),a:'Deine Musik',f};this.L.push(t);n++;idb('readwrite',s=>s.add({n:t.n,f})).then(k=>t.k=k).catch(()=>{})}this.on('list');return n}
 del(i){const t=this.L[i];if(!t||!t.f)return;if(i==this.i){this.el.pause();this.el.removeAttribute('src');this.sel=null;this.i=0}else if(i<this.i)this.i--;this.L.splice(i,1);if(t.u)URL.revokeObjectURL(t.u);if(t.k!=null)idb('readwrite',s=>{s.delete(t.k)}).catch(()=>{});this.on('list')}
 async play(i=this.i){const t=this.L[i];if(!t)return;this.i=i;const id=this.q=(this.q||0)+1;if(this.sel!==t){if(!t.u){this.busy=1;this.on('list');try{t.u=URL.createObjectURL(t.f||await render(t.b))}catch(e){this.busy=0;this.err='Das Lied konnte nicht geladen werden.';return this.on('list')}this.busy=0;if(id!=this.q)return}this.el.src=t.u;this.sel=t}this.err='';try{await this.el.play()}catch(e){if(e.name!='AbortError')this.err=e.name=='NotAllowedError'?'Tippe nochmal auf Start.':'Dieses Format kann dein Browser nicht abspielen.'}this.on('list')}
 toggle(){this.playing?this.el.pause():this.play()}
 go(d){this.play((this.i+d+this.L.length)%this.L.length)}
 volume(v){this.vol=v;this.el.volume=v}
}
export{render,BEATS};
