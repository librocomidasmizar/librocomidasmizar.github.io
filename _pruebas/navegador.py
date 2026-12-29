"""Abre la aplicación en un navegador de verdad con la base de datos de mentira (personas inventadas)."""
import json, os
from datos import seed
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI) + "/"
WEB = "https://librocomidasmizar.github.io/"
AUTH = '''let cb; const A={currentUser:null}; export const getAuth=()=>A; export const initializeAuth=()=>({}); export const inMemoryPersistence={};
export const onAuthStateChanged=(a,f)=>{cb=f; const u=window.__UID?{uid:"auth_"+window.__UID}:null; A.currentUser=u; setTimeout(()=>f(u),10);};
export const signInWithEmailAndPassword=async()=>{}, signOut=async()=>{ window.__SALIO=(window.__SALIO||0)+1; A.currentUser=null; cb(null); }, createUserWithEmailAndPassword=async()=>({user:{uid:"x"+Date.now()}}), updatePassword=async()=>{}, reauthenticateWithCredential=async()=>{}; export const EmailAuthProvider={};'''
TIPO = {"html":"text/html; charset=utf-8","js":"text/javascript; charset=utf-8","json":"application/json","png":"image/png"}
def atender(route):
    u = route.request.url.split("?")[0]
    if u.startswith(WEB):
        p = u[len(WEB):] or "index.html"
        if os.path.exists(RAIZ+p): return route.fulfill(body=open(RAIZ+p,"rb").read(), content_type=TIPO[p.split(".")[-1]])
        return route.fulfill(status=404, body="")
    js = lambda b: route.fulfill(body=b, content_type="text/javascript", headers={"access-control-allow-origin":"*"})
    if u.endswith("firebase-app.js"): return js("export const initializeApp=()=>({});")
    if u.endswith("firebase-auth.js"): return js(AUTH)
    if u.endswith("firebase-firestore.js"): return js(open(AQUI+"/firebase-falso.js", encoding="utf8").read())
    return route.abort()
FALLOS = []
def abrir(p, uid, hora="2026-12-29T09:05:00+01:00", ancho=390, alto=844, oscuro=False, db=None, antes="", novedades=False, zona="Europe/Madrid"):
    b = p.chromium.launch()
    c = b.new_context(viewport={"width":ancho,"height":alto}, device_scale_factor=2, timezone_id=zona, locale="es-ES", color_scheme="dark" if oscuro else "light", service_workers="block", is_mobile=ancho<700, has_touch=ancho<700)
    g = c.new_page()
    g.on("pageerror", lambda e: FALLOS.append(f"{uid}: {e}"))
    g.on("console", lambda m: FALLOS.append(f"{uid} consola: {m.text}") if m.type=="error" and "ERR_FAILED" not in m.text and "Failed to load resource" not in m.text else None)
    g.clock.set_fixed_time(hora); g.route("**/*", atender)
    ls = {"mizar.efCard": "0"}  # como quien la había quitado antes del 29 dic
    if not novedades: ls["mizar.novedades"] = "9999"
    g.add_init_script("window.__SEED=%s;window.__UID=%s;try{%s}catch(e){}%s" % (json.dumps(db or seed()), json.dumps(uid), "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k,v in ls.items()), antes))
    g.goto(WEB); g.wait_for_timeout(700)
    return b, g
def toca(g, **datos):
    g.evaluate("o=>{const b=document.createElement('button');Object.assign(b.dataset,o);document.body.appendChild(b);b.click();b.remove()}", datos); g.wait_for_timeout(250)
