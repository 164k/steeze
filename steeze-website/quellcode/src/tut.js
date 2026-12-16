// Lessons. spot: where the rider starts. k: keys shown. demo: [from, to] seconds in the air for the held keys.
const deg=r=>Math.abs(r)*57.3;
export const LESS=[
 {g:'Fahren',t:'Schuss fahren',d:'Halte Schuss, bis du 40 km/h fährst.',k:['up'],spot:'top',tick:(P)=>P.vel.length()*3.6>40},
 {g:'Fahren',t:'Kurven carven',d:'Fahr eine Kurve nach links und eine nach rechts.',k:['left','right'],spot:'top',v:9,tick:(P,s,dt)=>{if(P.vel.length()>4){if(P.steer>.6)s.l=(s.l||0)+dt;if(P.steer<-.6)s.r=(s.r||0)+dt}return s.l>.35&&s.r>.35}},
 {g:'Fahren',t:'Wheelie',d:'Hol Tempo, dann halte Zurück: Die Skispitzen gehen hoch. Halte es 1,5 Sekunden.',k:['up','down'],spot:'top',v:9,tick:(P,s)=>P.wh>1.5},
 {g:'Fahren',t:'Bremsen',d:'Hol Tempo und brems dann fast bis zum Stillstand.',k:['up','brake'],spot:'top',tick:(P,s)=>{const v=P.vel.length()*3.6;if(v>28)s.f=1;return s.f&&v<6}},
 {g:'Fahren',t:'Tiefschnee',d:'Neben der Piste ist tiefer Pulver. Lehn dich 2 Sekunden zurück, sonst sinkst du ein und stürzt.',k:['down'],spot:'pow',tick:(P,s,dt)=>{if(P.lb)s.p=(s.p||0)+dt;return s.p>2}},
 {g:'Sprünge',t:'Abspringen',d:'Fahr auf den Kicker zu, halte Springen und lass genau an der blauen Kante los.',k:['up','jump'],spot:'L',ok:e=>e.pop&&e.a>.9,no:e=>e.pop?'Zu kurz. Nimm mehr Tempo mit.':'Springen gedrückt halten und an der Kante loslassen.',demo:{}},
 {g:'Spins',t:'180 und Switch landen',d:'Dreh dich eine halbe Drehung und lande rückwärts.',k:['jump','right'],spot:'L',ok:e=>e.s==180,no:e=>e.s>180?'Zu weit gedreht. Lass früher los.':'Tippe die Drehtaste kurz an und lass sie los.',demo:{k:['right'],t:[.1,.47]}},
 {g:'Spins',t:'360',d:'Halte die Drehtaste eine ganze Drehung lang. Vor der Landung loslassen.',k:['jump','right'],spot:'L',ok:e=>e.s>=360&&!e.f,no:e=>'Nur '+e.s+'°. Halte die Drehtaste länger.',demo:{k:['right'],t:[.05,.98]}},
 {g:'Flips',t:'Backflip',d:'Halte Zurück, bis du fast wieder aufrecht bist, dann loslassen.',k:['jump','down'],spot:'L',ok:e=>e.f<=-1,no:()=>'Fast! Direkt nach dem Absprung drücken und länger halten.',demo:{k:['down'],t:[.04,1.12]}},
 {g:'Flips',t:'Frontflip',d:'Das Gleiche nach vorne: Vorwärts-Taste in der Luft halten.',k:['jump','up'],spot:'L',ok:e=>e.f>=1,no:()=>'Direkt nach dem Absprung nach vorne drücken und halten.',demo:{k:['up'],t:[.04,1.12]}},
 ...[['Safety','Rechte Hand greift aussen an den rechten Ski.'],['Mute','Rechte Hand greift vorne an den linken Ski, Ski gekreuzt.'],['Japan','Rechte Hand greift hinter dem Knie an den linken Ski.'],['Tail Grab','Hand ans hintere Ende vom Ski.'],['Nose Grab','Hand an die Skispitze.']].map(([n,x],i)=>({g:'Grabs',t:n,d:x+' In der Luft gedrückt halten.',k:['jump','g'+(i+1)],spot:'L',ok:e=>e.gi==i&&e.gt>.35,no:e=>e.gi<0?'Halte die Grab-Taste in der Luft gedrückt.':'Das war ein anderer Grab. Schau auf die Taste.',demo:{k:['g'+(i+1)],t:[.12,1.15]}})),
 {g:'Profi',t:'360 Mute',d:'Spin und Grab zusammen: beide Tasten gleichzeitig halten.',k:['jump','right','g2'],spot:'XL',ok:e=>e.s>=360&&e.gi>=0,no:e=>e.gi<0?'Der Grab fehlt noch.':'Nur '+e.s+'°. Dreh länger.',demo:{k:['right','g2'],t:[.05,1.1]}},
 {g:'Profi',t:'Cork 360',d:'Zurück und Drehen gleichzeitig halten. So kippst du schräg durch die Luft.',k:['jump','down','right'],spot:'XL',ok:e=>e.f&&e.s>=360,no:e=>!e.f?'Der Flip fehlt. Halte auch Zurück.':'Mehr drehen: beide Tasten länger halten.',demo:{k:['down','right'],t:[.04,1.0]}},
 {g:'Profi',t:'Rail sliden',d:'Fahr gerade über die kleine Rampe auf das Rail. Der Rest geht von allein.',k:['up'],spot:'rail',rail:1,demo:{}},
 {g:'Profi',t:'Raus mit Spin',d:'Halte auf dem Rail die Drehtaste, bis du andersrum stehst. Spring am Ende ab.',k:['right','jump'],spot:'rail',rail:2,ok:e=>e.rail&&e.s>=180,no:()=>'Dreh dich schon auf dem Rail um.',demo:{rk:['right']}},
 ...[['Truck Driver','Beide Hände greifen gleichzeitig vorne an die Ski.',6],['Spread Eagle','Arme und Beine weit auseinander.',7]].map(([n,x,g])=>({g:'Grabs',t:n,d:x+' In der Luft gedrückt halten.',k:['jump','g'+g],spot:'L',ok:e=>e.gi==g-1&&e.gt>.35,no:e=>e.gi<0?'Halte die Taste in der Luft gedrückt.':'Das war ein anderer Trick. Schau auf die Taste.',demo:{k:['g'+g],t:[.15,1.15]}})),
 {g:'Fahren',t:'Wheelie mit Griff',d:'Fahr los und halte O: Die Ski gehen vorne hoch und du hältst sie fest. Mit Zurück und U greifst du hinten ans Ende. Halte es 1,5 Sekunden.',k:['up','g6'],spot:'top',v:9,tick:(P,s)=>(P.wo||0)+(P.wu||0)>1.5}
];
const trick=(i,n,x)=>({g:'Tricks',t:n,d:x+' In der Luft gedrückt halten, vor der Landung loslassen.',k:['jump','g'+(i+1)],spot:'L',ok:e=>e.gi==i&&e.gt>.3,no:e=>e.gi<0?'Halte die Trick-Taste in der Luft gedrückt.':'Das war ein anderer Trick. Schau auf die Taste.',demo:{k:['g'+(i+1)],t:[.12,1.0]}});
export const BIKE=[{...LESS[0],t:'Tempo holen',d:'Halte Vorwärts: Er tritt in die Pedale. Fahr schneller als 40 km/h.'},{...LESS[1],t:'Anlieger fahren',d:'Fahr eine Kurve nach links und eine nach rechts. Die Kurven sind aussen hochgezogen und halten dich.',v:7},{...LESS[2],d:'Hol Tempo, dann halte Zurück: Das Vorderrad geht hoch. Halte es 1,5 Sekunden.'},LESS[3],
 {...LESS[5],d:'Fahr auf den Sprung zu, halte Springen und lass an der Kante los.'},{...LESS[6],t:'180',d:'Dreh dich eine halbe Drehung. Nach der Landung rutscht das Bike von selbst wieder gerade.'},LESS[7],LESS[8],LESS[9],
 ...[['No Hander','Beide Hände weg vom Lenker.'],['One Footer','Ein Fuss weg vom Pedal.'],['Superman','Der Körper streckt sich nach hinten.'],['Tailwhip','Das Bike dreht sich einmal um den Lenker.'],['Barspin','Der Lenker dreht sich ganz herum.'],['X-Up','Lenker weit verdrehen und halten.'],['Nac Nac','Ein Bein nach hinten über das Hinterrad.']].map(([n,x],i)=>trick(i,n,x)),
 {g:'Profi',t:'360 Tailwhip',d:'Drehen und Tailwhip gleichzeitig halten.',k:['jump','right','g4'],spot:'XL',ok:e=>e.s>=360&&e.gi==3,no:e=>e.gi!=3?'Der Tailwhip fehlt noch.':'Nur '+e.s+'°. Dreh länger.',demo:{k:['right','g4'],t:[.05,1.05]}},{...LESS[16],d:'Zurück und Drehen gleichzeitig halten. Du gehst über Kopf und drehst dich dabei.'}];
export class Tut{
 constructor(a){this.a=a;this.on=false}
 start(i){this.on=true;this.go(i)}
 stop(){this.on=false;this.demo=0}
 go(i){this.i=i;this.L=LESS[i];this.done=0;this.s={};this.demo=0;this.msg='';this.spawn();this.a.ui()}
 spawn(){const{P,W,place}=this.a,s=this.L.spot;this.wait=0;this.r=null;let f=null;const K=W().features.filter(f=>f.kind=='k');const su=W().m.su;if(s=='L')f=su?K.find(f=>f.gap>12&&f.h>2):K.find(f=>f.h==2.7);else if(s=='XL')f=su?K.find(f=>f.h>2.9):K.find(f=>f.h==3.7);this.f=f;
  if(f){const b=su?30:74,v=su?f.fl*.92:9;place(f.z-b*f.c,f.x-b*f.s);if(su)P.yaw=f.yaw;P.vel.set(f.s*v,-2,f.c*v)}else if(s=='rail'){const r=W().rails[1],p=r.pts[0];this.rl=r;place(p.z-46*Math.cos(r.yaw),p.x-46*Math.sin(r.yaw));P.yaw=r.yaw;P.vel.set(Math.sin(r.yaw)*7,-2,Math.cos(r.yaw)*7)}
  else if(s=='pow'){place(60);P.pos.x+=W().hw(60)+9;P.pos.y=W().G(P.pos.x,P.pos.z);P.vel.set(0,-2,9)}else{place(10);if(this.L.v)P.vel.set(0,-2,this.L.v)}W().flush(P.pos);this.s=s=='top'||s=='pow'?{}:this.s}
 show(){if(!this.L.demo)return;this.demo=1;this.msg='Schau zu …';this.done=0;this.spawn();this.a.ui()}
 // scripted rider
 drive(I){const{P}=this.a,L=this.L,f=this.f;for(const k in I)I[k]=0;I.x=I.y=0;const X={left:1,right:-1},ap=ks=>{for(const k of ks||[]){if(X[k])I.x=X[k];else if(k=='up')I.y=1;else if(k=='down')I.y=-1;else if(k[0]=='g')I.grab=+k[1];I[k]=1}};
  if(P.st=='ride'&&!P.dl){let x,z,y;if(f){x=f.x;z=f.z+f.R;y=f.yaw}else{x=this.rl.pts[0].x;z=this.rl.pts[0].z;y=this.rl.yaw}const s=Math.sin(y),c=Math.cos(y),u=(P.pos.x-x)*s+(P.pos.z-z)*c,l=(P.pos.x-x)*c-(P.pos.z-z)*s;if(u<3){let t=y-l*.10-P.yaw;I.x=Math.max(-1,Math.min(1,t*5));I.y=f?1:0;I.up=f?1:0;if(f&&u>-7&&u<-.9)I.jump=1}}
  else if(P.st=='rail'){if(L.demo.rk&&P.ry>-2.6)ap(L.demo.rk);const e=this.rl.len-P.rs;if(L.demo.rk&&e<5&&e>.9)I.jump=1}else if(P.st=='air'&&!P.dr){const t=L.demo.t;if(t&&P.air>=t[0]&&P.air<=t[1])ap(L.demo.k)}}
 win(){if(this.demo){this.msg='So geht das. Jetzt du!';this.wait=1.7;this.a.ui();return}this.done=1;this.wait=2.1;this.msg='';this.a.mark(this.i);this.a.yes();this.a.ui()}
 event(e){if(!this.on||this.done||this.wait)return;const L=this.L;if(L.rail==1){if(e.rail&&!e.trick)this.win();return}if(!L.ok||!e.trick)return;if(L.rail==2&&!e.rail)return;if(L.ok(e)||this.demo)this.win();else{this.msg=L.no(e);this.wait=1.5;this.a.ui()}}
 tick(dt){if(!this.on)return;const{P}=this.a,L=this.L;if(this.wait>0){this.wait-=dt;if(this.wait<=0){this.wait=0;if(this.done){if(this.i+1<LESS.length)this.go(this.i+1);else this.a.end()}else{this.demo=0;this.spawn();this.a.ui()}}return}
  if(P.st=='crash'||P.st=='getup'){this.cr=1;return}if(this.cr){this.cr=0;this.msg='Nochmal! Vor der Landung alle Tasten loslassen.';this.demo=0;this.spawn();this.a.ui();return}
  if(L.tick&&L.tick(P,this.s,dt))return this.win();
  const f=this.f,r=this.rl;if(f&&P.st=='ride'&&P.pos.z>f.z+f.len+12||L.spot=='rail'&&P.st=='ride'&&P.pos.z>r.pts[0].z+r.len+16||!f&&L.spot!='rail'&&P.pos.z>240){if(!this.demo)this.msg=f?'Vorbei! Fahr gerade auf den Kicker zu.':L.spot=='rail'?'Vorbei! Ziel genau auf die kleine Rampe.':this.msg;this.demo=0;this.spawn();this.a.ui()}}
}
