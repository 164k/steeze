// Simple German/English filter for names and chat. Catches the usual insults, not everything.
const W=['arschl','fick','fotze','hurens','hure','nutte','schlampe','wichs','missgeburt','spast','mongo','behindert','schwuchtel','kanake','neger','nigg','fagg','fuck','bitch','cunt','whore','slut','retard','hitler','siegheil','vergas','kys','bringdichum','killyourself'];
const fold=t=>t.toLowerCase().replace(/[4@]/g,'a').replace(/[1!|]/g,'i').replace(/3/g,'e').replace(/0/g,'o').replace(/[5$]/g,'s').replace(/ß/g,'ss');
export const bad=t=>{const f=fold(t).replace(/[^a-zäöü]/g,'');return W.some(w=>f.includes(w))};
export const clean=t=>{let o=t.split(/(\s+)/).map(w=>bad(w)?'*'.repeat(Math.min(8,w.length)):w).join('');return bad(o.replace(/\*/g,''))?'***':o};
