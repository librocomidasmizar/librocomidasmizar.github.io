/* Base de datos de mentira, en memoria, para probar la aplicación sin tocar la de verdad.
   Imita lo que importa de Firestore: caché local (fromCache), avisos de metadatos y la hora límite de las reglas. */
const DB = globalThis.__DB = globalThis.__DB || structuredClone(window.__SEED);
const L = new Set(), DEL = {__del:1};
window.__lecturas = {}; window.__escrituras = [];
const cuenta = (p, n) => { window.__lecturas[p] = (window.__lecturas[p]||0)+n; };
const hijos = p => { const o = {}; for (const k in DB) if (k.startsWith(p+"/") && !k.slice(p.length+1).includes("/")) o[k.slice(p.length+1)] = DB[k]; return o; };
const ok = (v,op,x) => op==="==" ? v===x : op===">=" ? v>=x : op==="<=" ? v<=x : op==="<" ? v<x : op===">" ? v>x : false;
export const persistentLocalCache = () => ({}), persistentMultipleTabManager = () => ({}), initializeFirestore = () => ({}), terminate = async()=>{}, clearIndexedDbPersistence = async()=>{};
export const deleteField = () => DEL, arrayUnion = (...a) => ({__au:a});
export const doc = (fs,p) => ({t:"d", path:p, id:p.split("/").pop()});
export const collection = (fs,p) => ({t:"c", path:p, w:[]});
export const where = (f,op,v) => [f,op,v];
export const query = (b,...w) => ({...b, w:[...b.w,...w]});
const red = () => { if (window.__SINRED) throw Object.assign(new Error("client is offline"), {code:"unavailable"}); };
const fotoD = (r, cache) => ({id:r.id, ref:r, exists:()=>DB[r.path]!==undefined, data:()=>DB[r.path]&&structuredClone(DB[r.path]), metadata:{fromCache:!!cache}});
const fotoC = (q, cache, cambios) => { const c = hijos(q.path), ds = Object.keys(c).filter(k=>q.w.every(([f,op,v])=>c[k][f]!==undefined && ok(c[k][f],op,v)));
  return {docs:ds.map(id=>({id, ref:doc(null,q.path+"/"+id), data:()=>structuredClone(c[id]), exists:()=>true})), metadata:{fromCache:!!cache}, docChanges:()=>cambios||[]}; };
export const getDoc = async r => { cuenta(r.path.split("/")[0],1); return fotoD(r, window.__SINRED); };
export const getDocs = async q => { const s = fotoC(q, window.__SINRED); cuenta(q.path, s.docs.length); return s; };
const avisa = () => L.forEach(f=>setTimeout(f,0));
/* Las reglas del servidor que más importan */
const min = h => Number(h.slice(0,2))*60+Number(h.slice(3,5));
function reglas(p, d){
  const [c, id] = p.split("/"), g = DB["config/general"], yo = window.__UID, rol = (DB["usuarios/"+yo]||{}).rol;
  if (c==="pedidos" && rol!=="admin"){ const f = id.slice(0,10), h = (g.excepciones||{})[f] || g.horaMaxSemana;
    const a = new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Madrid",dateStyle:"short",timeStyle:"short"}).format(new Date());
    if (!id.endsWith("_"+yo) || a.slice(0,10)>f || (a.slice(0,10)===f && min(a.slice(11,16))>=min(h))) throw Object.assign(new Error("reglas"), {code:"permission-denied"}); }
  if (c==="plantillas" && id!==yo && !(rol==="admin" && Object.keys(d||{}).every(k=>k==="aus"))) throw Object.assign(new Error("reglas"), {code:"permission-denied"});
}
const pon = (p,d,m) => { const o = m ? structuredClone(DB[p]||{}) : {}; for (const k in d){ const v = d[k], ruta = k.split("."); let x = o; while (ruta.length>1){ const r = ruta.shift(); x = x[r] = x[r]||{}; } const z = ruta[0]; if (v===DEL) delete x[z]; else if (v && v.__au) x[z] = [...(x[z]||[]), ...v.__au]; else if (v!==undefined) x[z] = v; } DB[p] = o; };
const espera = () => new Promise((res, rej) => { if (!window.__SINRED) return setTimeout(res, window.__TARDA||5); const t = setInterval(()=>{ if (!window.__SINRED){ clearInterval(t); res(); } }, 50); });
export const setDoc = async (r,d,o) => { await espera(); reglas(r.path,d); __escrituras.push(r.path); pon(r.path,d,o&&o.merge); avisa(); };
export const updateDoc = async (r,d) => { await espera(); reglas(r.path,d); __escrituras.push(r.path); pon(r.path,d,true); avisa(); };
export const deleteDoc = async r => { await espera(); reglas(r.path); __escrituras.push(r.path); delete DB[r.path]; avisa(); };
export const writeBatch = () => { const l = []; return {set:(r,d,o)=>l.push(()=>setDoc(r,d,o)), update:(r,d)=>l.push(()=>updateDoc(r,d)), delete:r=>l.push(()=>deleteDoc(r)), commit:async()=>{ for (const f of l) await f(); }}; };
export const onSnapshot = (r, a, b, c) => {
  const conMeta = typeof a==="object" && !!a.includeMetadataChanges, n = typeof a==="function" ? a : b; let prev, cachePrev;
  const datos = () => JSON.stringify(r.t==="d" ? (DB[r.path]===undefined ? null : DB[r.path]) : fotoC(r).docs.map(d=>[d.id,d.data()]));
  const lanza = cache => { const j = datos(), igual = j===prev, mismo = cache===cachePrev; if (igual && (mismo || !conMeta)){ cachePrev = cache; return; }
    if (prev===undefined && !cache) cuenta(r.path.split("/")[0], r.t==="d" ? 1 : fotoC(r).docs.length);
    prev = j; cachePrev = cache; n(r.t==="d" ? fotoD(r, cache) : fotoC(r, cache, igual ? [] : [1])); };
  const f = () => lanza(!!window.__SINRED); L.add(f);
  if (window.__CACHE || window.__SINRED){ setTimeout(()=>lanza(true),2); if (!window.__SINRED) setTimeout(()=>{ cuenta(r.path.split("/")[0], r.t==="d" ? 1 : fotoC(r).docs.length); f(); },60); } else setTimeout(f,5);
  return () => L.delete(f);
};
