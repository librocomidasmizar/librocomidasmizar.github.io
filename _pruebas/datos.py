import random, datetime as D, json
random.seed(7)
N=["Álvaro Montes","Andrés Quiroga","Bruno Salvatierra","Carlos Arribas","Daniel Ferrer","Diego Lafuente","Enrique Solís","Fernando Vidal","Gabriel Roca","Guillermo Prat","Hugo Alarcón","Ignacio Bermejo","Jaime Carrasco","Javier Orduña","Jorge Mansilla","Luis Echevarría","Manuel Tejada","Marcos Villalba","Miguel Ureña","Pablo Ledesma","Pedro Santángelo","Rafael Navas","Santiago Olmedo","Tomás Berruezo"]
hoy=D.date(2026,12,29)
iso=lambda d:d.isoformat()
def seed():
    db={}
    db["config/general"]={"horaCierre":"09:30","horaCierreFinde":"10:30","principal":"u0","horaMaxSemana":"10:30","vapid":"x","excepciones":{"2026-12-31":"10:00"}}
    ini=lambda n:"".join(x[0] for x in n.split())
    us={}
    for i,n in enumerate(N):
        us[f"u{i}"]=(n,"admin" if i<2 else "residente")
    us["coc"]=("Administración Casa","cocina")
    us["ads"]=("Jefe Adscritos","adscritos")
    for k,(n,r) in us.items():
        db["usuarios/"+k]={"rol":r,"comensal":r in("admin","residente"),"iniciales":ini(n),"activo":True}
        db["nombres/"+k]={"nombre":n,"usuario":n.split()[0].lower(),"cumple":f"{random.randint(1,12):02d}-{random.randint(1,28):02d}"}
        db["privados/"+k]={"regimen":"","anioNac":random.randint(1970,2004),"gustos":"Tarta de queso.","cumple":db["nombres/"+k]["cumple"]}
        db["cuentas/auth_"+k]={"perfil":k}
    db["privados/u4"].update(regimen="Sin gluten"); db["privados/u11"].update(regimen="Bajo en sal"); db["nombres/u9"]["cumple"]=db["privados/u9"]["cumple"]="12-30"
    com=["normal"]*6+["primer"]*2+["segundo"]*2+["no"]
    for k,(n,r) in us.items():
        if r not in("admin","residente"): continue
        t={}
        for w in range(7):
            c=random.choice(com); 
            t[f"d{w}"]={"comida":c,"horaBolsa":"","cena":random.random()<.85,"desayuno":random.random()<.8,"llevar":"nada" if c!="no" else random.choice(["nada","tupper"])}
        db["plantillas/"+k]=t
        for o in range(-28,6):
            if random.random()<.45:
                f=hoy+D.timedelta(o); c=random.choice(com+["bolsa","no"])
                db[f"pedidos/{iso(f)}_{k}"]={"fecha":iso(f),"residente":k,"comida":c,"horaBolsa":"13:30" if c=="bolsa" else "","cena":random.random()<.8,"desayuno":random.random()<.75,"llevar":"nada","ts":1}
        for o in range(-62,0):
            if random.random()<.55:
                f=hoy+D.timedelta(o); db[f"wordle/{iso(f)}_{k}"]={"fecha":iso(f),"uid":k,"intentos":["arena","canto"],"estado":"ganado","juego":"palabra"}
    db["plantillas/u6"]["aus"]=[{"id":"a1","sal":"2026-12-27","salM":2,"ini":"2026-12-27","iniM":2,"vue":"2027-01-03","vueM":2,"motivo":"Viaje familiar","ts":1}]
    db["plantillas/u13"]["aus"]=[{"id":"a2","sal":"2026-12-29","salM":0,"ini":"2026-12-29","iniM":0,"vue":"2026-12-31","vueM":1,"motivo":"","ts":1}]
    for o in range(-40,0):
        f=hoy+D.timedelta(o); we=f.weekday()>=5
        b=.75 if we else 1
        db["partes/"+iso(f)]={"fecha":iso(f),"c1":int(3*b),"cn":int(random.randint(10,14)*b),"c2":int(random.randint(2,5)*b),"cb":random.randint(0,2),"ce":int(random.randint(16,21)*b),"dm":int(random.randint(15,20)*b),"tm":random.randint(0,2),"bm":0,"ex":random.randint(0,2),"exd":0,"ad":6 if f.weekday()==1 else 0,"ts":1}
        db["partesDet/"+iso(f)]={"fecha":iso(f),"p":{k:{"c":"normal","ce":1,"d":1} for k in us if random.random()<.8 and us[k][1] in("admin","residente")}}
    db["extras/2026-12-29"]={"fecha":"2026-12-29","normal":2,"cena":1}
    ms=1798531200000
    db["mensajes/m1"]={"de":"cocina","para":"admin","texto":"Buenos días. Para Nochevieja, ¿cuántos invitados habrá en la cena?","ts":ms-86400000,"leido":True}
    db["mensajes/m2"]={"de":"admin","para":"cocina","texto":"Buenos días. Serán cuatro invitados. ¡Gracias!","ts":ms-80000000,"leido":True}
    db["mensajes/m3"]={"de":"admin","para":"cocina","fecha":"2026-12-29","texto":"Hoy comemos a las 14:15.","ts":ms-7000000,"leido":False}
    db["avisos/a1"]={"texto":"El jueves, cena de Nochevieja a las 21:30.","ts":ms-9000000,"hasta":"2026-12-31","autor":"u0"}
    db["eventos/e1"]={"titulo":"Cena de Nochevieja","fecha":"2026-12-31","tipo":"evento","estado":"aprobado","autor":"u0","ts":1}
    db["consultas/c1"]={"autor":"u5","ts":ms-3000000,"ultimoTs":ms-3000000,"asunto":"Cena","mensajes":[{"de":"residente","quien":"u5","texto":"¿Puedo traer un invitado a cenar mañana?","ts":ms-3000000}],"leidoResidente":True,"leidoPor":{}}
    db["efemerides/_indice"]={"n":{"12-29":2},"total":2}
    db["efemerides/12-29"]={"items":[{"a":1966,"t":"Efeméride de ejemplo con un título bastante largo para ver cómo parte","x":"Primer párrafo del texto de ejemplo. "+"Relleno para que sea largo. "*20+"\nSegundo párrafo, con el FINAL del texto."},{"a":1980,"t":"Otra de ejemplo","x":"Texto."}]}
    return db
if __name__=="__main__": print(json.dumps(seed(),ensure_ascii=False)[:300])
