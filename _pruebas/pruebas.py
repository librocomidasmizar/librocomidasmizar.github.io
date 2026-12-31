"""Pruebas del Libro de comidas. Se pasan SIEMPRE antes de publicar:  python3 _pruebas/pruebas.py
Usan una base de datos de mentira con personas inventadas: no tocan la de verdad."""
import copy, json, os, re, sys, datetime as D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from navegador import *
from playwright.sync_api import sync_playwright
ANTES, DESPUES = "2026-12-29T09:05:00+01:00", "2026-12-29T10:05:00+01:00"   # el parte del 29 se cierra a las 9:30
mal = []
def vale(que, ok, ver=""):
    print(("  bien  " if ok else "  MAL   ")+que+(f"  [{ver}]" if ver!="" and not ok else "")); (ok or mal.append(que))
def parte(p, db, hora=DESPUES, dias=0, uid="coc"):
    b, g = abrir(p, uid, hora, db=db)
    if uid!="coc": toca(g, a="tab", v="parte")
    if dias: toca(g, a="parteday", v=str(dias)); g.wait_for_timeout(300)
    r = g.evaluate("[document.querySelector('.est').innerText, ...[...document.querySelectorAll('.pt-g .pt-n')].map(x=>Number(x.innerText)), [...document.querySelectorAll('.pt-ll .pt-n')].reduce((a,x)=>a+Number(x.innerText),0)]"); b.close(); return r
def esperado(db, f):
    """El recuento hecho aparte, a mano, para compararlo con el de la aplicación."""
    wd = D.date.fromisoformat(f).weekday(); com = cen = des = lle = 0; sig = (D.date.fromisoformat(f)+D.timedelta(1)).isoformat()
    for k, u in db.items():
        if not k.startswith("usuarios/") or not u["comensal"] or not u["activo"]: continue
        i = k[9:]; t = db.get("plantillas/"+i, {}); s = dict(db.get(f"pedidos/{f}_{i}") or t.get(f"d{wd}") or {})
        for a in t.get("aus", []):
            d = lambda x, m: (a["ini"],a["iniM"]) <= (x,m) < (a["vue"],a["vueM"])
            if d(f,1): s["comida"] = "no"
            if d(f,2): s["cena"] = False; s["llevar"] = "nada"
            if d(sig,0): s["desayuno"] = False
        com += s.get("comida","no")!="no"; cen += bool(s.get("cena")); des += bool(s.get("desayuno")); lle += s.get("llevar","nada")!="nada"
    e = db.get("extras/"+f, {}); return [com+e.get("normal",0), cen+e.get("cena",0), des+db.get("extras/"+sig,{}).get("desayuno",0), lle]
html = open(RAIZ+"index.html", encoding="utf8").read()

with sync_playwright() as p:
    print("Publicación")
    v = re.search(r'const VERSION = "([^"]+)"', html).group(1)
    vale("version.json lleva la misma versión que la página", json.load(open(RAIZ+"version.json"))["v"]==v)
    codigo = html + open(RAIZ+"sw.js", encoding="utf8").read()
    vale("no queda nada que envíe o pida notificaciones", not re.search(r"new Notification|requestPermission|firebase-messaging|getToken|showNotification|pushManager\.subscribe", codigo) and not os.path.exists(RAIZ+".github/workflows/avisos.yml"))

    print("Cierre del parte")
    db = seed(); db.pop("pedidos/2026-12-29_u5", None); db.pop("pedidos/2026-12-22_u5", None); db.pop("pedidos/2026-12-30_u5", None)
    ll = {"comida":"normal","horaBolsa":"","cena":True,"desayuno":True,"llevar":"nada"}
    for i in range(7): db["plantillas/u5"][f"d{i}"] = dict(ll)
    hoy0, sem0 = parte(p, db), parte(p, db, dias=-7)
    vale("el parte de hoy coincide con el recuento hecho aparte", hoy0[1:]==esperado(db,"2026-12-29"), (hoy0, esperado(db,"2026-12-29")))
    vale("y el de hace una semana (se pide al consultarlo)", sem0[1:]==esperado(db,"2026-12-22"), (sem0, esperado(db,"2026-12-22")))
    b, g = abrir(p, "coc", DESPUES, db=db); vale("los turnos suman el total de la comida", g.evaluate("[...document.querySelectorAll('.pt-c-f b')].reduce((a,x)=>a+Number(x.innerText),0)")==hoy0[1]); b.close()
    dr = seed(); ay = "2026-12-29"
    dr["pedidos/"+ay+"_u4"] = {"rid":"u4","fecha":ay,"comida":"segundo","cena":True,"desayuno":False,"llevar":"tupper","horaBolsa":"","ts":1}
    dr["pedidos/"+ay+"_u11"] = {"rid":"u11","fecha":ay,"comida":"bolsa","cena":False,"desayuno":True,"llevar":"bolsa","horaBolsa":"13:30","ts":1}
    for quien in ("coc", "u0"):
        b, g = abrir(p, quien, ANTES, db=dr)
        if quien=="u0": toca(g, a="tab", v="parte")
        m = g.evaluate("""()=>{ const c=[...document.querySelectorAll('.pt-c-f')], de=t=>(c.find(x=>x.innerText.startsWith(t))||{innerText:''}).innerText.replace(/\\s+/g,' '), k=[...document.querySelectorAll('.pt-k')].map(x=>x.innerText), ll=[...document.querySelectorAll('.pt-ll-g > div')].map(x=>x.innerText);
          return {seg:de('2.º'), bol:[...document.querySelectorAll('.pt-c-h')].map(x=>x.innerText).join(' '), cena:k[0], des:k[1], tup:ll[0], bm:ll[1], pie:document.querySelector('.pt-rg').innerText, todo:document.querySelector('#app')?document.querySelector('#app').innerText:document.body.innerText}; }""")
        vale("los regímenes salen junto a cada comida ("+quien+")", "DF" in m["seg"] and "IB" in m["bol"] and "DF" in m["cena"] and "IB" not in m["cena"] and "IB" in m["des"] and "DF" not in m["des"], m)
        vale("tupper y bolsa de comida, por separado ("+quien+")", "Tupper" in m["tup"] and "DF" in m["tup"] and "Bolsa de comida" in m["bm"] and "IB" in m["bm"] and "IB" not in m["tup"], m)
        vale("la Administración no ve nombres ni el régimen" if quien=="coc" else "los administradores ven nombre y régimen", ("Sin gluten" in m["pie"] and "Daniel Ferrer" in m["pie"]) if quien=="u0" else ("gluten" not in m["todo"] and "Daniel" not in m["todo"] and "DF" in m["pie"]), m["pie"])
        b.close()
    dh = {k:v for k,v in seed().items() if not (k.startswith("pedidos/"+ay) and v["comida"]=="bolsa")}
    b, g = abrir(p, "coc", ANTES, db=dh); vale("sin bolsas, el parte dice «En bolsa 0»", re.sub(r"\s+"," ",g.locator(".pt-c-f").last.inner_text())=="En bolsa 0" and g.locator(".pt-c-h").count()==0); b.close()
    for u, h in (("u4","14:00"),("u7","14:00"),("u11","09:45")): dh[f"pedidos/{ay}_{u}"] = {"residente":u,"fecha":ay,"comida":"bolsa","cena":True,"desayuno":True,"llevar":"nada","horaBolsa":h,"ts":1}
    dh["extras/"+ay] = {"fecha":ay,"normal":2,"cena":1,"bolsas":{"14:00":1}}
    for quien in ("coc","u0"):
        b, g = abrir(p, quien, ANTES, db=dh)
        if quien=="u0": toca(g, a="tab", v="parte")
        r = [re.sub(r"\s+"," ",x) for x in g.locator(".pt-c-h").all_inner_texts()]; n = g.evaluate("[...document.querySelectorAll('.pt-c-f b')].reduce((a,x)=>a+Number(x.innerText),0)===Number(document.querySelector('.pt-c .pt-n').innerText)")
        vale("bolsas hora por hora, con régimen ("+quien+")", n and r==(["9:45 h IB 1","14:00 h DF + 1 extra 3"] if quien=="coc" else ["9:45 h IB Ignacio Bermejo 1","14:00 h DF Daniel Ferrer, Fernando Vidal + 1 extra 3"]), r); b.close()
    vale("a las 10:05 sale como cerrado", "definitivo" in hoy0[0], hoy0[0])
    def plantilla(hora, cambios, base=db):
        b, g = abrir(p, "u5", hora, db=base); toca(g, a="tab", v="plantilla")
        for (i,k,val) in cambios: toca(g, a="set", ctx=f"t:{i}", k=k, v=val)
        r = g.evaluate("__DB"); b.close(); return r
    d2 = plantilla(DESPUES, [(i,k,val) for i in (0,1,2) for k,val in (("comida","no"),("cena","false"))])
    vale("cambiar la plantilla tras el cierre NO toca el parte de hoy", parte(p,d2)==hoy0, (hoy0, parte(p,d2)))
    vale("ni el de la semana anterior", parte(p,d2,dias=-7)==sem0)
    m0, m1 = parte(p,db,dias=1), parte(p,d2,dias=1)
    vale("pero sí vale desde el siguiente parte", m1[1]==m0[1]-1 and m1[2]==m0[2]-1, (m0,m1))
    d3 = plantilla(ANTES, [(1,"comida","no")]); h3 = parte(p,d3)
    vale("antes del cierre, la plantilla sí cambia el parte de hoy", h3[1]==hoy0[1]-1, (hoy0,h3))
    vale("y no toca los anteriores", parte(p,d3,dias=-7)==sem0)
    d4 = plantilla(DESPUES, [(1,"cena","false")], d3)
    vale("un segundo cambio, ya cerrado, respeta lo que había al cerrar", parte(p,d4)==h3 and parte(p,d4,dias=-7)==sem0)
    b, g = abrir(p, "u5", DESPUES, db=db); toca(g, a="tab", v="plantilla"); toca(g, a="clearwd", v="1"); d5 = g.evaluate("__DB"); b.close()
    vale("«Vaciar este día» tampoco toca lo cerrado", parte(p,d5)==hoy0 and parte(p,d5,dias=-7)==sem0)
    b, g = abrir(p, "u5", DESPUES, db=db); toca(g, a="set", ctx="d:2026-12-29", k="cena", v="false")
    vale("un día cerrado no se puede cambiar", "cerrado" in g.inner_text("#toast") and not g.evaluate("__escrituras.length")); b.close()
    b, g = abrir(p, "u5", "2026-12-29T09:29:00+01:00", db=db); a = g.inner_text(".hoyc-t"); g.clock.set_fixed_time("2026-12-29T09:31:00+01:00"); g.wait_for_timeout(16000)
    vale("al llegar la hora, la pantalla pasa sola a mañana", "Hoy" in a and "Mañana" in g.inner_text(".hoyc-t"), (a, g.inner_text(".hoyc-t"))); b.close()
    for z, h in (("America/New_York",DESPUES),("Asia/Tokyo",DESPUES)):
        b, g = abrir(p, "u5", h, db=db, zona=z); vale(f"vale la hora de la casa con el móvil en {z}", "miércoles 30" in g.inner_text(".hoyc-t"), g.inner_text(".hoyc-t")); b.close()

    print("Apuntarse")
    b, g = abrir(p, "u5", ANTES, db=db); g.click('.hoyc [data-k="cena"]'); g.wait_for_timeout(400)
    vale("cambiar la cena de hoy con un toque", g.evaluate("__DB['pedidos/2026-12-29_u5'].cena")==False)
    vale("y sale «Guardado»", "Guardado: hoy no cenas" in g.inner_text(".hoyc"), g.inner_text(".hoyc"))
    g.click('.hoyc [data-a="hoy-com"]'); g.click('.hoyc [data-v="segundo"]'); g.wait_for_timeout(300); vale("cambiar el turno de comida", g.evaluate("__DB['pedidos/2026-12-29_u5'].comida")=="segundo")
    vale("la hora no sale si no hay bolsa", g.locator(".hoyc .hora").count()==0); g.click('.hoyc [data-a="hoy-com"]'); g.click('.hoyc [data-v="bolsa"]'); g.wait_for_timeout(300)
    vale("«En bolsa» para hoy: sale la hora debajo, con las 14:00", g.locator(".hoyc .seg + .hora").count()==1 and g.evaluate("(({comida,horaBolsa})=>[comida,horaBolsa])(__DB['pedidos/2026-12-29_u5'])")==["bolsa","14:00"])
    g.fill(".hoyc .hora input", "12:15"); g.locator(".hoyc .hora input").dispatch_event("change"); g.wait_for_timeout(300)
    vale("cambiar la hora de la bolsa", g.evaluate("__DB['pedidos/2026-12-29_u5'].horaBolsa")=="12:15" and "Bolsa 12:15" in g.inner_text(".hoyc"), g.inner_text(".hoyc"))
    g.fill(".hoyc .hora input", ""); g.locator(".hoyc .hora input").dispatch_event("change"); g.wait_for_timeout(300); vale("la bolsa no se queda sin hora", g.evaluate("__DB['pedidos/2026-12-29_u5'].horaBolsa")=="12:15" and g.input_value(".hoyc .hora input")=="12:15")
    g.click('.hoyc [data-v="normal"]'); g.wait_for_timeout(300); vale("y al volver a un turno se quita", g.evaluate("(({comida,horaBolsa})=>[comida,horaBolsa])(__DB['pedidos/2026-12-29_u5'])")==["normal",""] and g.locator(".hoyc .hora").count()==0)
    g.click('.hoyc [data-a="reset"]'); g.wait_for_timeout(300); vale("volver a la plantilla", g.evaluate("__DB['pedidos/2026-12-29_u5']===undefined"))
    toca(g, a="set", ctx="d:2026-12-31", k="llevar", v="tupper"); g.wait_for_timeout(300)
    vale("llevarse tupper quita la comida de ese día", g.evaluate("[__DB['pedidos/2026-12-30_u5'].llevar, __DB['pedidos/2026-12-31_u5'].comida]")==["tupper","no"]); b.close()
    b, g = abrir(p, "u5", ANTES, db=db); g.evaluate("window.__UID='otro'"); g.click('.hoyc [data-k="cena"]'); g.wait_for_timeout(400)
    vale("si el servidor lo rechaza, lo dice", "No se ha guardado" in g.inner_text(".hoyc"), g.inner_text(".hoyc")); b.close()
    b, g = abrir(p, "u5", ANTES, db=db); toca(g, a="au-nueva", id="u5"); toca(g, a="au-guardar"); g.wait_for_timeout(300); x = g.evaluate("__DB['plantillas/u5']"); b.close()
    vale("«Me voy» guarda la ausencia y conserva la plantilla", len(x["aus"])==1 and x["d0"]["comida"]=="normal")
    vale("y descuenta esos días del parte", parte(p, {**db,"plantillas/u5":x}, dias=3)[1:]==esperado({**db,"plantillas/u5":x},"2027-01-01"))

    print("Administradores")
    b, g = abrir(p, "u0", DESPUES, db=db); toca(g, a="tab", v="parte"); toca(g, a="parteday", v="-7"); g.wait_for_timeout(300)
    n = g.evaluate("Number(document.querySelector('.pt-g .pt-n').innerText)"); toca(g, a="ed-abrir", id="u5", f="2026-12-22"); toca(g, a="ed-set", k="comida", v="no"); toca(g, a="ed-guardar"); g.wait_for_timeout(400)
    vale("corregir un parte pasado se ve al momento", g.evaluate("Number(document.querySelector('.pt-g .pt-n').innerText)")==n-1); b.close()
    b, g = abrir(p, "u0", ANTES); toca(g, a="tab", v="usuarios"); g.fill("#us_q", "berm"); g.wait_for_timeout(200); vale("buscar un usuario", g.locator(".us").count()==1 and "Ignacio Bermejo" in g.inner_text(".us"))
    g.click(".us"); g.wait_for_timeout(200); g.fill("#rf_regimen", "Sin sal"); g.click('[data-a="res-save"]'); g.wait_for_timeout(400); vale("editarlo", g.evaluate("__DB['privados/u11'].regimen")=="Sin sal")
    toca(g, a="tab", v="ajustes"); toca(g, a="aj-sec", v="horas"); g.fill("#cf_h1", "10:15"); g.click('[data-a="cfg-save"]'); g.wait_for_timeout(300); vale("cambiar la hora límite", g.evaluate("__DB['config/general'].horasDia[1]")=="10:15"); b.close()
    b, g = abrir(p, "coc", ANTES); t = g.evaluate("document.getElementById('app').innerText"); nombres = [d["nombre"] for k,d in seed().items() if k.startswith("nombres/") and k not in("nombres/coc","nombres/ads")]
    vale("la administración nunca ve nombres", not any(n in t for n in nombres)); b.close()

    print("Tarjetas y desplegables en el móvil")
    d10 = seed(); d10["adscritos/2027-01-05"] = {"fecha":"2027-01-05","normal":0,"segundo":0,"propNormal":5,"propSegundo":2,"estado":"pendiente","autor":"ads","ts":1}
    d10["eventos/e9"] = {"titulo":"Cinefórum","fecha":"2027-01-08","fin":"2027-01-08","hora":"20:30","tipo":"evento","estado":"pendiente","autor":"u8","ts":1}
    b, g = abrir(p, "u0", ANTES, ancho=360, alto=740, db=d10)
    for t, boton in (("extras","ads-ok"),("calendario","ev-ok")):
        toca(g, a="tab", v=t); r = g.evaluate("a=>{const r=document.querySelector(`[data-a=${a}]`).closest('.res'); return r.children[0].getBoundingClientRect().width/r.getBoundingClientRect().width}", boton)
        vale(f"{t}: el texto de la propuesta ocupa el ancho de la tarjeta", r>.8, r)
    for t in ("parte","notas","consultas"):
        toca(g, a="tab", v=t); r = g.evaluate("(()=>{document.querySelectorAll('details').forEach(d=>d.open=true); return [...document.querySelectorAll('details .input')].map(e=>Math.round(e.closest('details').getBoundingClientRect().right-e.getBoundingClientRect().right))})()")
        vale(f"{t}: ningún recuadro se sale de su desplegable", r and min(r)>=0, r)
    b.close()

    print("Resumen mensual")
    db6 = seed(); faltan = ["2026-11-25","2026-12-10","2026-12-28"]
    for f in faltan: db6.pop("partes/"+f)
    b, g = abrir(p, "coc", ANTES, db=db6, antes="window.__CACHE=true"); g.wait_for_timeout(9500); r = g.evaluate("fs=>fs.map(f=>__DB['partes/'+f]||null)", faltan); b.close()
    vale("con datos guardados en el móvil, rellena los días que faltaban", all(r), [bool(x) for x in r])
    vale("con las cifras correctas", all(x and x["c1"]+x["cn"]+x["c2"]+x["cb"]==esperado(db6,f)[0] and x["ce"]==esperado(db6,f)[1] for x,f in zip(r,faltan)))

    print("Eficiencia")
    for u, tope in (("u5",200),("u0",320),("coc",260)):
        b, g = abrir(p, u, ANTES); n = g.evaluate("Object.values(__lecturas).reduce((a,b)=>a+b,0)"); vale(f"abrir como {u} lee pocos registros ({n})", n<=tope); vale("  y no carga el juego", not g.evaluate("__lecturas.wordle||0")); b.close()

    print("Juego")
    b, g = abrir(p, "u5", ANTES); toca(g, a="tab", v="wordle"); g.wait_for_timeout(700); vale("se carga al entrar", g.locator(".rn-g,.wl-board,.cd-board").count()==1)
    toca(g, a="wl-sem", v="-7"); g.wait_for_timeout(500); vale("y el ranking de la semana anterior, al pedirlo", g.locator("#app table tr").count()>5); b.close()

    print("Efeméride al abrir")
    for u, quien in (("u5","residentes"),("u0","administradores"),("coc","la administración")):
        b, g = abrir(p, u, ANTES); y = g.evaluate("(document.querySelector('.ef-dia')||{getBoundingClientRect:()=>({top:9999})}).getBoundingClientRect().top")
        vale(f"la ven {quien} al entrar, sin bajar", y<250, y); vale("  sin × para quitarla ahí", "×" not in g.inner_text(".ef-dia"))
        vale("  un recuadro por cada una, con año y título", g.locator(".ef-dia").count()==2 and "1966" in g.inner_text("#efd-0") and "1980" in g.inner_text("#efd-1"))
        g.click("#efd-0 .ef-dia-h"); g.wait_for_timeout(200); vale("  al tocar uno sale su texto entero, y solo el suyo", "FINAL del texto" in g.inner_text("#efd-0") and "Plegar" not in g.inner_text("#efd-1"))
        g.click("#efd-1 .ef-dia-h"); g.click("#efd-0 .ef-dia-h"); g.wait_for_timeout(200); vale("  y cada uno se pliega por separado", "FINAL del texto" not in g.inner_text("#efd-0") and "Plegar" in g.inner_text("#efd-1"))
        toca(g, a="cuenta"); g.click('[data-a="ef-dia-on"]'); g.wait_for_timeout(200); q = g.locator(".ef-dia").count(); g.click('[data-a="ef-dia-on"]'); g.wait_for_timeout(200)
        vale("  se quita y se pone desde el círculo", q==0 and g.locator(".ef-dia").count()==2); b.close()
    b, g = abrir(p, "u0", ANTES); toca(g, a="tab", v="ajustes"); toca(g, a="aj-sec", v="efem"); g.click('[data-a="ef-dia-on"]'); toca(g, a="tab", v="semana"); vale("también desde Ajustes", g.locator(".ef-dia").count()==0); b.close()

    d9 = seed(); d9["efemerides/12-29"]["items"] = [{"a":1950+i,"t":f"Ejemplo {i}","x":"Texto."} for i in range(7)]
    b, g = abrir(p, "u5", ANTES, db=d9); n0 = g.locator(".ef-dia").count(); g.click('[data-a="ef-todas"]'); g.wait_for_timeout(200); vale("si hay muchas, tres a la vista y el resto con un toque", n0==3 and g.locator(".ef-dia").count()==7, n0); b.close()

    print("Novedades")
    for u, visto, si, no in (("u5","2026.12.29c",["Una bolsa de comida para hoy"],["Mi semana, de un vistazo","hora por hora"]),("u5","2026.11.28",["Una bolsa de comida para hoy","Las efemérides del día","Mi semana, de un vistazo","Plantilla fija"],["Me voy unos días"]),("coc","2026.12.29c",["Las bolsas, hora por hora"],["Una bolsa de comida para hoy"])):
        b, g = abrir(p, u, ANTES, antes=f"if(!window.__nv){{window.__nv=1;localStorage.setItem('mizar.novedades','{visto}')}}"); m = g.inner_text(".modal")
        vale(f"{u}, que venía de {visto}, ve lo que le toca", all(x in m for x in si) and not any(x in m for x in no), m[:300]); b.close()

    print("Sin conexión")
    red = "window.__SINRED=true;Object.defineProperty(navigator,'onLine',{get:()=>!window.__SINRED});localStorage.setItem('mizar.cachePid','u5');localStorage.setItem('mizar.sesion',JSON.stringify({u:'auth_u5',pid:'u5',rol:'residente'}));"
    b, g = abrir(p, "u5", ANTES, db=db, antes=red); vale("abre con lo último guardado y lo avisa", "Sin conexión" in g.inner_text("#app") and g.locator(".hoyc").count()==1, g.inner_text("#app")[:200])
    vale("y no echa a nadie de su sesión", not g.evaluate("window.__SALIO||0"))
    g.click('.hoyc [data-k="cena"]'); g.wait_for_timeout(200); vale("dice que el cambio está pendiente", "se enviará al recuperarla" in g.inner_text(".hoyc"), g.inner_text(".hoyc"))
    g.evaluate("window.__SINRED=false;window.dispatchEvent(new Event('online'))"); g.wait_for_timeout(600); vale("y lo envía al volver la red", g.evaluate("__DB['pedidos/2026-12-29_u5'].cena")==False and "Guardado" in g.inner_text(".hoyc")); b.close()

    print("Todas las pantallas, sin errores")
    TABS = {"u5":["semana","plantilla","quien","calendario","consultas","wordle","efemerides","datos"],"u0":["semana","parte","panel","notas","consultas","extras","usuarios","ajustes","avisos","cumples","calendario","efemerides","wordle"],"coc":["parte","resumen","notas","calendario","cumples","efemerides"],"ads":["adscritos"]}
    for u, ts in TABS.items():
        b, g = abrir(p, u, ANTES, ancho=360, alto=740)
        for t in ts:
            toca(g, a="tab", v=t); g.wait_for_timeout(250)
            if g.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"): vale(f"{u}/{t} cabe a lo ancho", False)
        for s in (["horas","especiales","efem","privacidad","historial","principal"] if u=="u0" else []): toca(g, a="tab", v="ajustes"); toca(g, a="aj-sec", v=s)
        toca(g, a="guia"); toca(g, a="modal-cerrar"); toca(g, a="nov"); toca(g, a="modal-cerrar"); toca(g, a="instalar-ver"); b.close()
    vale("ningún error en la consola", not FALLOS, FALLOS[:4])
print("\nTODO BIEN: se puede publicar." if not mal else f"\nNO PUBLICAR. Fallan {len(mal)}: "+"; ".join(mal)); sys.exit(bool(mal))
