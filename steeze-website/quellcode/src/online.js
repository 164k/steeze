// Accounts, friends, chat and shared rides over Firebase. Loaded only when firebase.txt holds a project.
import {initializeApp} from 'firebase/app';
import {getAuth,onAuthStateChanged,createUserWithEmailAndPassword,signInWithEmailAndPassword,signOut,deleteUser,EmailAuthProvider,reauthenticateWithCredential,connectAuthEmulator} from 'firebase/auth';
import {getDatabase,ref,get,set,update,push,onValue,onChildAdded,onChildChanged,onChildRemoved,onDisconnect,remove,query,limitToLast,limitToFirst,orderByChild,serverTimestamp,connectDatabaseEmulator} from 'firebase/database';
const NM=/^[A-Za-z0-9_]{3,14}$/,mail=n=>n.toLowerCase()+'@steeze.invalid';
const ERR={'auth/invalid-credential':'Das Passwort stimmt nicht.','auth/wrong-password':'Das Passwort stimmt nicht.','auth/user-not-found':'Diesen Namen gibt es noch nicht.','auth/email-already-in-use':'Dieser Name ist schon vergeben.','auth/weak-password':'Das Passwort ist zu kurz.','auth/too-many-requests':'Zu viele Versuche. Warte ein paar Minuten.','auth/network-request-failed':'Keine Verbindung zum Internet.','auth/operation-not-allowed':'Im Firebase-Projekt ist „E-Mail/Passwort“ noch nicht eingeschaltet.','auth/configuration-not-found':'Im Firebase-Projekt ist die Anmeldung noch nicht eingeschaltet.','auth/api-key-not-valid.-please-pass-a-valid-api-key.':'Der apiKey in firebase.txt stimmt nicht.'};
export const errText=e=>ERR[e&&e.code]||(/permission/i.test(String(e&&(e.code||e.message)))?'Das ist nicht erlaubt. Sind die Regeln in Firebase eingefügt?':'Das hat nicht geklappt. Versuch es nochmal.');
export class Online{
 constructor(c,on){this.on=on;this.app=initializeApp(c);this.auth=getAuth(this.app);this.db=getDatabase(this.app);if(c.emu){connectAuthEmulator(this.auth,'http://127.0.0.1:9099',{disableWarnings:true});connectDatabaseEmulator(this.db,'127.0.0.1',+c.emu)}
  this.user=null;this.clear();this.peers=new Map();this.con=false;this.ready=new Promise(r=>{let f=1;onAuthStateChanged(this.auth,async u=>{if(!this.busy){if(u)await this.enter(u).catch(()=>this.leaveAll());else this.leaveAll()}if(f){f=0;r()}})})}
 clear(){this.friends=new Map();this.reqs=new Map();this.sent=new Map();this.online=new Map();this.blocks=new Map();this.inbox=new Map();this.duels=new Map();this.ban=null;this.admin=false}
 r(p){return p?ref(this.db,p):ref(this.db)}
 async exists(n){if(!NM.test(n))return false;return(await get(this.r('names/'+n.toLowerCase()))).exists()}
 async profile(u,n){const s=await get(this.r(`users/${u.uid}/n`));if(s.exists())return s.val();if(!n)throw{code:'noprofile'};await update(this.r(''),{[`users/${u.uid}`]:{n,t:serverTimestamp()},[`names/${n.toLowerCase()}`]:u.uid});return n}
 async register(n,pw){this.busy=1;try{const c=await createUserWithEmailAndPassword(this.auth,mail(n),pw);try{this.fresh=1;await this.enter(c.user,n)}catch(e){this.fresh=0;await deleteUser(c.user).catch(()=>{});throw e}}finally{this.busy=0}}
 async login(n,pw){this.busy=1;try{const c=await signInWithEmailAndPassword(this.auth,mail(n),pw);await this.enter(c.user,n)}finally{this.busy=0}}
 async enter(u,n){n=await this.profile(u,n);this.leaveAll(1);this.user={uid:u.uid,n};const me=u.uid,S=this.subs=[];
  S.push(onValue(this.r('.info/connected'),s=>{this.con=s.val()===true;if(this.con){onDisconnect(this.r('online/'+me)).remove();this.status(this.last||{m:'menu',c:''},1);if(this.room){const k=this.room;this.room=null;this.join(k)}}this.on()}));
  for(const[p,k]of[['friends/'+me,'friends'],['requests/'+me,'reqs'],['blocks/'+me,'blocks'],['inbox/'+me,'inbox'],['duels/'+me,'duels'],['online','online']])S.push(onValue(this.r(p),s=>{this[k]=new Map(Object.entries(s.val()||{}));if(k=='online')this.online.delete(me);this.on(k)},()=>{}));S.push(onValue(this.r('bans/'+me),s=>{const b=s.val();if(!!b!=!!this.ban){this.ban=b;this.on('ban')}},()=>{}));this.on('user');get(this.r('adminOk')).then(()=>{if(this.user&&this.user.uid==me){this.admin=true;this.on('admin')}}).catch(()=>{})}
 leaveAll(q){for(const f of this.subs||[])f();this.subs=[];this.unroom();this.unchat&&this.unchat();this.unchat=null;const w=this.user;this.user=null;this.clear();if(w&&!q)this.on('user')}
 async logout(){const me=this.user&&this.user.uid;this.unroom(1);if(me)await remove(this.r('online/'+me)).catch(()=>{});this.leaveAll();await signOut(this.auth)}
 async destroy(pw){const u=this.auth.currentUser,{uid,n}=this.user;await reauthenticateWithCredential(u,EmailAuthProvider.credential(mail(n),pw));const d={['names/'+n.toLowerCase()]:null,['online/'+uid]:null,['blocks/'+uid]:null,['board/'+uid]:null};for(const m of this.maps||[])d[`times/${m}/${uid}`]=null;for(const f of this.friends.keys()){d[`friends/${uid}/${f}`]=null;d[`friends/${f}/${uid}`]=null}for(const f of this.reqs.keys())d[`requests/${uid}/${f}`]=null;for(const f of this.inbox.keys()){d[`inbox/${uid}/${f}`]=null;d[`inbox/${f}/${uid}`]=null;d['chats/'+this.cid(f)]=null}this.unroom(1);await update(this.r(''),d);await remove(this.r('users/'+uid));this.busy=1;try{await deleteUser(u)}finally{this.busy=0}this.leaveAll()}
 status(s,f){if(!this.user)return;const k=s.m+'|'+s.c;if(!f&&k==this.sk)return;this.sk=k;this.last=s;set(this.r('online/'+this.user.uid),{n:this.user.n,m:s.m,c:s.c||'',t:serverTimestamp()}).catch(()=>{})}
 // rides: one small text per rider in rooms/<map>/<code>
 join(k){if(!this.user||k==this.room)return;this.unroom(1);this.room=k;const R=this.r('rooms/'+k),me=this.user.uid,put=s=>{if(s.key==me)return;try{const d=JSON.parse(s.val());if(d&&typeof d=='object'){this.peers.set(s.key,{d,t:performance.now()});this.on('peers')}}catch(e){}};onDisconnect(this.r(`rooms/${k}/${me}`)).remove();this.ur=[onChildAdded(R,put,()=>{}),onChildChanged(R,put,()=>{}),onChildRemoved(R,s=>{this.peers.delete(s.key);this.on('peers')},()=>{})]}
 unroom(rm){for(const f of this.ur||[])f();this.ur=[];this.peers&&this.peers.clear();if(rm&&this.room&&this.user)remove(this.r(`rooms/${this.room}/${this.user.uid}`)).catch(()=>{});this.room=null}
 send(d){if(this.room&&this.user&&this.con)set(this.r(`rooms/${this.room}/${this.user.uid}`),JSON.stringify(d)).catch(()=>{})}
 // duel invitations: one short code per friend
 duel(id,c){const r=this.r(`duels/${id}/${this.user.uid}`);onDisconnect(r).remove().catch(()=>{});set(r,c).catch(()=>{})}
 unduel(id){if(this.user)remove(this.r(`duels/${id}/${this.user.uid}`)).catch(()=>{})}
 noduel(id){this.duels.delete(id);if(this.user)remove(this.r(`duels/${this.user.uid}/${id}`)).catch(()=>{})}
 // admin: the password lives only in the database, the rules count the two tries. Nothing secret is in this file
 async adminLogin(pw){const me=this.user.uid;try{await get(this.r('adminReady'))}catch(e){return'fremd'}const n=Object.keys((await get(this.r('adminTry/'+me))).val()||{}).length;if(n>1)return'zu';await set(this.r(`adminTry/${me}/${n+1}`),pw);try{await get(this.r('adminOk'));this.admin=true;this.on('admin');return'ok'}catch(e){return n?'zu':'falsch'}}
 async doBan(id,n){if(!this.admin||id==this.user.uid)return;const s=this.online.get(id);await set(this.r('bans/'+id),{n,t:serverTimestamp()});const L=[remove(this.r('online/'+id))];if(s&&s.m!='menu')L.push(remove(this.r(`rooms/${s.m}/${s.c||'alle'}/${id}`)));await Promise.all(L.map(p=>p.catch(()=>{})))}
 unban(id){return remove(this.r('bans/'+id))}
 async wipe(id,maps){await remove(this.r('board/'+id)).catch(()=>{});await Promise.all(maps.map(m=>remove(this.r(`times/${m}/${id}`)).catch(()=>{})))}
 async adminData(){const[b,r]=await Promise.all([get(this.r('bans')),get(this.r('reports'))]);return{bans:Object.entries(b.val()||{}),reports:Object.entries(r.val()||{}).sort((a,b)=>b[1].t-a[1].t).slice(0,30)}}
 async nameOf(id){return(await get(this.r(`users/${id}/n`))).val()||'?'}
 noReport(k){return remove(this.r('reports/'+k))}
 // leaderboard
 async mine(maps){this.maps=maps;const id=this.user.uid,b=(await get(this.r('board/'+id))).val()||{},t={};await Promise.all(maps.map(async m=>{const v=(await get(this.r(`times/${m}/${id}/s`))).val();if(v)t[m]=v}));this.tm={...t};this.bk=JSON.stringify([b.pts,b.trick,b.runs]);return{...b,times:t}}
 score(s){const id=this.user.uid,n=this.user.n,d={},k=JSON.stringify([s.pts,s.trick,s.runs]);if(k!=this.bk&&(s.pts||s.runs)){d['board/'+id]={n,pts:s.pts,trick:Math.min(s.trick,30000),tn:s.tn||'',runs:s.runs};this.bk=k}for(const m in s.times)if(!(this.tm||{})[m]||s.times[m]<this.tm[m]){d[`times/${m}/${id}`]={n,s:s.times[m]};(this.tm=this.tm||{})[m]=s.times[m]}if(Object.keys(d).length)update(this.r(''),d).catch(()=>{this.bk='';this.tm={}})}
 async top(k,m){const q=k=='time'?query(this.r('times/'+m),orderByChild('s'),limitToFirst(25)):query(this.r('board'),orderByChild(k),limitToLast(25)),L=[];(await get(q)).forEach(c=>{L.push({id:c.key,...c.val()})});return k=='time'?L:L.reverse().filter(x=>x[k]>0)}
 // friends
 async find(n){const s=await get(this.r('names/'+n.toLowerCase()));if(!s.exists())return null;const id=s.val();return{id,n:(await get(this.r(`users/${id}/n`))).val()}}
 async ask(id){if(this.reqs.has(id))return this.accept(id);await set(this.r(`requests/${id}/${this.user.uid}`),this.user.n);this.sent.set(id,1);this.on('sent')}
 accept(id){const me=this.user.uid;return update(this.r(''),{[`requests/${me}/${id}`]:null,[`friends/${me}/${id}`]:this.reqs.get(id),[`friends/${id}/${me}`]:this.user.n})}
 decline(id){return remove(this.r(`requests/${this.user.uid}/${id}`))}
 unfriend(id){const me=this.user.uid;return update(this.r(''),{[`friends/${me}/${id}`]:null,[`friends/${id}/${me}`]:null})}
 async block(id,n){if(this.friends.has(id))await this.unfriend(id);if(this.reqs.has(id))await this.decline(id);await set(this.r(`blocks/${this.user.uid}/${id}`),n)}
 unblock(id){return remove(this.r(`blocks/${this.user.uid}/${id}`))}
 report(id,x){const me=this.user.uid,k=push(this.r('reports')).key;return update(this.r(''),{['reports/'+k]:{by:me,on:id,x:x.slice(0,900),t:serverTimestamp()},['rate/'+me]:serverTimestamp()})}
 // chat
 cid(o){return[this.user.uid,o].sort().join('_')}
 open(o,cb){this.unchat&&this.unchat();this.unchat=onValue(query(this.r('chats/'+this.cid(o)),limitToLast(50)),s=>{const L=[];s.forEach(c=>{L.push(c.val())});cb(L)},()=>cb([]))}
 // newest line of a chat, for the pop-up
 async lastOf(o){let m=null;(await get(query(this.r('chats/'+this.cid(o)),limitToLast(1)))).forEach(c=>{m=c.val()});return m}
 close(){this.unchat&&this.unchat();this.unchat=null}
 say(o,on,x){const me=this.user.uid,c=this.cid(o),k=push(this.r('chats/'+c)).key,t=serverTimestamp();return update(this.r(''),{[`chats/${c}/${k}`]:{f:me,x,t},['rate/'+me]:t,[`inbox/${o}/${me}`]:{n:this.user.n,t},[`inbox/${me}/${o}`]:{n:on,t}})}
}
