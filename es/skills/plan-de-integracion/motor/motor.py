"""Motor de Integración: del precio que pagaste al mes en que lo recuperas, en ocho pasos. Lo corren la app, la guía para IA y las pruebas.

  python3 motor.py --ejemplo super --guardar caso.json   super, tequila, software o galletas
  python3 motor.py caso.json                       los ocho pasos, en texto
  python3 motor.py caso.json --revisar             lo que falta y lo que no cuadra
  python3 motor.py caso.json --acomodar nuevo.json otra fecha para cada cambio, sin saturar a nadie ni caer en temporada alta
  python3 motor.py caso.json --si prima=500 llega=80 tarde=6           otra prima, 80% de las sinergias, seis meses tarde
  python3 motor.py caso.json --si fuga=2 sinergias.1.parte=0.5 tasa=0.10   se va el doble; la primera sinergia a la mitad; otra tasa
  python3 motor.py caso.json --html nota.html      la nota de una página para el comité        --en   todo en inglés

Los montos van en millones, después de impuestos y a valor de hoy cuando así se dice. Los meses cuentan desde el cierre: 0 es el primer mes."""
import copy, html, json, math, pathlib, re, sys
try: from ejemplos import EJEMPLOS
except ImportError: EJEMPLOS = {}
N, M, TOPE = 120, 18, 46   # diez años; el calendario enseña 18 meses; jornada máxima en México desde enero de 2027
BASE = dict(impuesto=.30, tasa=.12, regresa=.20, suplente=12, jornada=TOPE)   # jornada: las horas a la semana que no se pueden pasar; en otro país se cambia en el caso
MES = {"es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), "en": "January February March April May June July August September October November December".split()}
fino = lambda x: round(x, 9)   # quita el polvo de las sumas: sin esto, un 324.25 se redondea distinto según la versión de Python
ent = lambda x: int(fino(x) + .5) if x >= 0 else -int(fino(-x) + .5); r1 = lambda x: round(fino(x), 1); num = lambda x, d=0.: d if x in (None, "") else float(x)
def enteros(L, tot):
    """Redondea las partes para que sumen el total ya redondeado"""
    L = [fino(x) for x in L]; B = [math.floor(x) for x in L]; O = sorted(range(len(L)), key=lambda i: B[i] - L[i]); f = tot - sum(B)
    for i in range(abs(f)):
        if L: B[O[i % len(L)]] += 1 if f > 0 else -1
    return B
def mes_cierre(v):
    """El mes del cierre, de 1 a 12, escrito como 2, «2» o «2027-02». Enero si no se ha escrito; None si no se puede leer"""
    m = re.fullmatch(r"\d{4}-(\d{1,2})(?:-\d{1,2})?|(\d{1,2})(?:\.0*)?", str("1" if v in (None, "") else v).strip(), re.A); n = int(m[1] or m[2]) if m else 0; return n if 1 <= n <= 12 else None
def ojo_cierre(c):
    """El aviso si el mes del cierre no se puede leer; vacío si está bien"""
    v = c.get("cierre"); return [] if mes_cierre(v) else [["cierre", f"{v:g}" if isinstance(v, float) else str(v), ""]]
def limpio(c):
    """Llena con ceros lo que no se ha escrito, para que un caso a medias también se pueda ver"""
    c = copy.deepcopy(c); x = {**BASE, **{k: v for k, v in c.items() if v is not None}}
    for k in ("sola", "prima", "venta", "margen", "impuesto", "tasa", "regresa", "suplente", "jornada"): x[k] = num(x.get(k))
    if c.get("precio") not in (None, ""): x["prima"] = num(c["precio"]) - x["sola"]
    x["cierre"] = (mes_cierre(x.get("cierre")) or 1) - 1
    for k in ("nombre", "que", "compra", "busca", "cuida"): x[k] = str(x.get(k) or "")
    x["sinergias"] = [dict(nombre=s.get("nombre") or "", razon=s.get("razon") or "", promete=num(s.get("promete")), parte=num(s.get("parte"), .8), mes=int(num(s.get("mes"))), lleno=max(int(num(s.get("lleno"))), int(num(s.get("mes")))), responsable=s.get("responsable") or "", cambio=s.get("cambio") or "") for s in x.get("sinergias") or []]
    x["costos"] = [dict(nombre=s.get("nombre") or "", cambio=s.get("cambio") or "", monto=num(s.get("monto")), de=int(num(s.get("de"))), a=max(int(num(s.get("a"))), int(num(s.get("de"))) + 1)) for s in x.get("costos") or []]
    x["riesgos"] = [dict(grupo=s.get("grupo") or "", venta=num(s.get("venta")), sin=num(s.get("sin")), con=num(s.get("con")), retiene=s.get("retiene") or "") for s in x.get("riesgos") or []]
    x["areas"] = [dict(nombre=s.get("nombre") or "", dinero=num(s.get("dinero")), decision=s.get("decision") if s.get("decision") in ("ya", "cuidado", "luego", "no") else "luego") for s in x.get("areas") or []]
    x["gente"] = {str(k): num(v) for k, v in (x.get("gente") or {}).items() if str(k)}
    P = []
    for s in x.get("cambios") or []:
        va = int(num(s.get("arranca"))); de = min(int(num(s.get("prepara"), va)), va); pr = s.get("prueba"); fin = max(int(num(s.get("termina"), va)), va)
        P.append(dict(nombre=s.get("nombre") or "", prepara=de, prueba=None if pr in (None, "") else min(max(int(num(pr)), de), va), arranca=va, termina=fin, horas={g: num(h) for g, h in (s.get("horas") or {}).items() if g in x["gente"] and num(h)}, piloto=bool(s.get("piloto")), espera=s.get("espera") or "", no_antes=int(num(s.get("no_antes"))), desde=int(num(s.get("desde"))), fijo=bool(s.get("fijo"))))
    x["cambios"] = P; t = x.get("temporada") or {}; x["temporada"] = dict(de=int(num(t.get("de"))), a=int(num(t.get("a"))), nombre=t["nombre"]) if t.get("nombre") else None
    b = x.get("tablero") or {}; x["tablero"] = dict(momento=b.get("momento") or "", causa=b.get("causa") or "", haz=b.get("haz") or "", indicadores=[dict(nombre=i.get("nombre") or "", tema=i.get("tema") or "", valores=[None if v in (None, "") else num(v) for v in i.get("valores") or []], limite=num(i.get("limite")), sin_limite=i.get("limite") in (None, ""), malo="arriba" if i.get("malo") == "arriba" else "abajo", unidad=i.get("unidad") or "") for i in b.get("indicadores") or []]); x["supuestos"], x["pendientes"] = ([str(s) for s in ([c[k]] if isinstance(c.get(k), str) else c.get(k) or []) if str(s).strip()] for k in ("supuestos", "pendientes")); return x
def ajusta(c, llega=100, tarde=0, prima=None):
    """El mismo caso si llega otra parte de las sinergias, si llegan más tarde o si pagas otra prima"""
    c = copy.deepcopy(c)
    for s in c.get("sinergias") or []: s["parte"] = num(s.get("parte"), .8) * llega / 100; s["mes"] = num(s.get("mes")) + tarde; s["lleno"] = num(s.get("lleno")) + tarde
    if prima is not None: c["prima"] = prima; c.pop("precio", None)
    if llega != 100: c["redondo"] = False
    return c
# ---------- cuentas
def semanas(i):
    """Las lecturas de un indicador, semana por semana. Una semana sin lectura es None: se queda en su lugar, para no tomar como seguidas dos que no lo fueron. fuera: sus dos últimas lecturas son de semanas seguidas y las dos pasan el límite; pocas: falta la lectura de alguna de las dos últimas semanas"""
    V = i["valores"][:]
    while V and V[0] is None: V.pop(0)
    U = V[:]
    while U and U[-1] is None: U.pop()
    mal = lambda v: v is not None and (v > i["limite"] if i["malo"] == "arriba" else v < i["limite"]); return dict(s=V * 2 if len(V) == 1 else V or [0., 0.], sin=not V, pocas=len(V) < 2 or None in V[-2:], fuera=len(U) > 1 and not i["sin_limite"] and mal(U[-1]) and mal(U[-2]))
CASI = .005   # en millones: una diferencia menor ya no se alcanza a escribir y cuenta como empate
def contra(prima, q):
    """La prima, lo que se recupera y lo que falta. Van en millones cerrados, menos cuando falta menos de un millón: ahí llevan sus decimales, para que nunca diga que faltan $0"""
    d = fino(prima - q); f = (lambda v: round(fino(v), 2)) if CASI < d < 1 else ent; return f(prima), f(q), round(f(prima) - f(q), 2) if d > CASI else 0
al_ano = lambda x, s: ent(s["promete"] * s["parte"]) if x.get("redondo") else s["promete"] * s["parte"]   # las cuatro compras de la página van en millones cerrados
rampa = lambda t, a, b: 0 if t < a else 1 if t >= b else (t - a + 1) / (b - a + 1)
def flujo(x, tarde=0):
    """Mes por mes, ya con impuestos y a valor de hoy: cada sinergia, el costo de unir y la venta que se va"""
    q = 1 - x["impuesto"]; v = [(1 + x["tasa"]) ** (-(t + .5) / 12) * q for t in range(N)]
    S = [[al_ano(x, s) / 12 * rampa(t - tarde, s["mes"], s["lleno"]) * v[t] for t in range(N)] for s in x["sinergias"]]
    C = [sum(k["monto"] / (k["a"] - k["de"]) * (k["de"] <= t < k["a"]) for k in x["costos"]) * v[t] for t in range(N)]; p = sum(r["venta"] * r["con"] for r in x["riesgos"]) * x["margen"]
    return S, C, [p / 12 * (t >= 2) * (1 - x["regresa"]) ** (max(0, t - 2) / 12) * v[t] for t in range(N)]
def acum(x, tarde):
    """La prima que falta por recuperar cada seis meses, sin redondear"""
    S, C, F = flujo(x, tarde); s = -x["prima"]; L = [s]
    for t in range(N):
        s += sum(y[t] for y in S) - C[t] - F[t]
        if t % 6 == 5: L.append(s)
    return L
cruza = lambda L: next((i / 2 for i, y in enumerate(L) if y >= -CASI), None)
def plazo(p, junto):
    a = max(0, p["prepara"]); b = max(p["arranca"], p["termina"] + 1 if p["termina"] > p["arranca"] else p["termina"], 1)
    return (p["no_antes"], p["no_antes"] + b - a) if junto else (a, b)
def carga(x, junto):
    """Horas a la semana de cada persona clave, mes por mes. Junto: cada cambio empieza en cuanto se puede y nadie prueba en chico"""
    L = {g: [b] * M for g, b in x["gente"].items()}
    for p in x["cambios"]:
        if junto and p["piloto"]: continue
        a, b = plazo(p, junto)
        for g, h in p["horas"].items():
            for t in range(max(0, a), min(M, b)): L[g][t] += h
    return L
def pico(x, junto):
    if not x["gente"]: return dict(quien="", mes=0, base=0, total=0, partes=[])
    J, L = carga(x, True), carga(x, junto); g = max(J, key=lambda g: max(J[g])); t = max(range(M), key=lambda t: L[g][t]); suyos = [p["nombre"] for p in x["orden"] if g in p["horas"]]; P = []
    for p in x["orden"]:
        if g in p["horas"] and not (junto and p["piloto"]): a, b = plazo(p, junto); P.append(dict(n=p["nombre"], h=round(p["horas"][g]), de=a, a=min(b, M), c=suyos.index(p["nombre"])))
    return dict(quien=g, mes=t, base=ent(x["gente"][g]), total=round(max(L[g])), partes=P)
def calcula(caso, llega=100, tarde=0, prima=None):
    """Los ocho pasos. Es lo que dibujan las gráficas de la página y de la app"""
    x = limpio(ajusta(caso, llega, tarde, prima)); x["orden"] = x["cambios"]; S, C, F = flujo(x); T, cu, fu = [sum(s) for s in S], sum(C), sum(F); an = lambda f: [r1(sum(f(t) for t in range(12 * y, 12 * y + 12))) for y in range(10)]; I = x["sinergias"]
    q = sum(T) - cu - fu; prima_, queda_, debe = contra(x["prima"], q); q = ent(q); cu, fu = ent(cu), ent(fu); T = enteros(T, q + cu + fu)   # se redondea el resultado y las partes se ajustan a él
    cuenta = [ent(s["promete"] * s["parte"]) for s in I]; a0, a1 = acum(x, 0), acum(x, 12); rd = ent if x["venta"] > 300 else r1; con = sum(r["venta"] * r["con"] for r in x["riesgos"]); sin = sum(r["venta"] * r["sin"] for r in x["riesgos"]); Q = [pico(x, j) for j in (True, False)]
    return dict(id=x.get("id") or "tuya", nombre=x["nombre"], que=x["que"], compra=x["compra"], busca=x["busca"], cuida=x["cuida"], sola=ent(x["sola"]), prima=prima_, falta=debe, precio=ent(x["sola"] + x["prima"]), venta=ent(x["venta"]), margen=round(x["margen"] * 100),
        inic=[dict(n=s["nombre"], de=s["razon"], promete=ent(s["promete"]), parte=round(s["parte"] * 100), cuenta=k, mes=s["mes"], lleno=s["lleno"], quien=s["responsable"], vale=t) for s, k, t in zip(I, cuenta, T)], promete=ent(sum(s["promete"] for s in I)), cuentas=ent(sum(al_ano(x, s) for s in I)),
        rampa=[r1(sum(al_ano(x, s) / 12 * rampa(t, s["mes"], s["lleno"]) for s in I for t in range(12 * y, 12 * y + 12))) for y in range(4)],
        sinergia=sum(T), costo=cu, fuga=fu, fuga_sin=r1(fu * sin / con) if con else 0, queda=queda_, costos=[[k["nombre"], ent(k["monto"])] for k in x["costos"]],
        riesgo=[dict(n=r["grupo"], venta=ent(r["venta"]), sin=rd(r["venta"] * r["sin"]), con=rd(r["venta"] * r["con"]), psin=round(r["sin"] * 100), pcon=round(r["con"] * 100), que=r["retiene"]) for r in sorted(x["riesgos"], key=lambda r: -r["venta"] * r["sin"])],
        areas=[dict(n=a["nombre"], d=ent(a["dinero"]), q=a["decision"]) for a in x["areas"]], cierre=x["cierre"], guarda=dict(de=x["temporada"]["de"], a=x["temporada"]["a"], que=x["temporada"]["nombre"]) if x["temporada"] else dict(de=-9, a=-9, que=""),
        proy=[dict(n=p["nombre"], de=p["prepara"], prueba=p["prueba"], va=p["arranca"], fin=p["termina"]) for p in sorted(x["cambios"], key=lambda p: (p["prepara"], p["arranca"]))], gente=list(x["gente"]), carga=[[[round(h) for h in L] for L in carga(x, j).values()] for j in (True, False)], pico=Q,
        tablero=dict(mes=x["tablero"]["momento"], haz=x["tablero"]["haz"], causa=x["tablero"]["causa"], ind=[dict(t=i["tema"], n=i["nombre"], **semanas(i), sin_lim=i["sin_limite"], lim=i["limite"], mal="+" if i["malo"] == "arriba" else "-", u=i["unidad"]) for i in x["tablero"]["indicadores"]]),
        anual=dict(s=enteros(an(lambda t: sum(y[t] for y in S)), sum(T)), c=enteros(an(lambda t: C[t] + F[t]), cu + fu)), acum=a0[:1] + [r1(y) for y in a0[1:]], tarde=a1[:1] + [r1(y) for y in a1[1:]], cruza=None if debe else 10. if cruza(a0) is None else cruza(a0),   # con las cifras completas: si faltan $0.3 millones, no se recupera
        cruza_tarde=cruza(a1))
def margenes(caso, llega=100, tarde=0, prima=None):
    """Cuánto puede fallar antes de que la compra no se pague: parte de las sinergias, meses de atraso y cada sinergia por separado"""
    x = limpio(ajusta(caso, llega, tarde, prima)); S, C, F = flujo(x); s, q = sum(map(sum, S)), sum(C) + sum(F); k = None if s <= 0 else (x["prima"] + q) / s; g = 0
    fin = lambda t: sum(map(sum, flujo(x, t)[0])) - q - x["prima"]
    if fin(0) >= 0:
        while g < 60 and fin(g + 1) >= 0: g += 1
    E = {p["nombre"]: p["espera"] for p in x["cambios"]}
    def espera(a, b, n=9): return bool(a and b) and n > 0 and (E.get(a) == b or espera(E.get(a), b, n - 1))
    I = x["sinergias"]; J = [[j for j, o in enumerate(I) if j == k or espera(o["cambio"], i["cambio"])] for k, i in enumerate(I)]
    return dict(maxima=contra(x["prima"], s - q)[1], minimo=None if k is None else math.ceil(k * 100 - 1e-9), aguanta=g if fin(0) >= 0 else None, sin=[dict(n=i["nombre"], con=[I[j]["nombre"] for j in L if j != k], queda=-f if 0 < f < 1 else ent(r - x["prima"])) for k, (i, L) in enumerate(zip(I, J)) for r in [s - sum(sum(S[j]) for j in L) - q] for f in [contra(x["prima"], r)[2]]])
# ---------- calendario
def choca(p, t): return bool(t) and not p["fijo"] and any(t["de"] <= m <= t["a"] for m in range(p["prueba"] if p["prueba"] is not None else p["arranca"], p["termina"] + 1))
def mueve(x, F):
    """El caso con cada cambio corrido F meses; la sinergia que depende de un cambio se corre con él"""
    y = copy.deepcopy(x); D = {}
    for p, f in zip(y["cambios"], F):
        D[p["nombre"]] = f
        for k in ("prepara", "prueba", "arranca", "termina"): p[k] = None if p[k] is None else p[k] + f
    for s in y["sinergias"]:
        f = D.get(s["cambio"], 0); s["mes"] += f; s["lleno"] += f
    for k in y["costos"]: f = max(-k["de"], D.get(k["cambio"], 0)); k["de"] += f; k["a"] += f
    return y
def nota_de(x):
    """Menos es mejor: esperas rotas, cambios en temporada alta, horas que ni un suplente cubre y, al final, lo que valen las sinergias"""
    V = {p["nombre"]: p for p in x["cambios"]}; mal = sum(max(0, V[p["espera"]]["arranca"] - p["prepara"]) + max(0, V[p["espera"]]["termina"] - p["arranca"]) for p in x["cambios"] if p["espera"] in V) + sum(max(0, max(p["no_antes"], p["desde"]) - p["prepara"]) for p in x["cambios"] if not p["fijo"])
    return (mal, sum(choca(p, x["temporada"]) for p in x["cambios"]), round(sum(max(0, h - x["jornada"] - x["suplente"]) for L in carga(x, False).values() for h in L), 6), -round(sum(map(sum, flujo(x)[0])), 6), sum(p["arranca"] for p in x["cambios"]))
def rapida(x):
    """La misma nota de nota_de(mueve(x, F)), con lo que se repite ya calculado: así veinte cambios se acomodan en segundos"""
    P, T, G = x["cambios"], x["temporada"], x["gente"]; n = len(P); V = {p["nombre"]: i for i, p in enumerate(P)}; E = [V.get(p["espera"]) for p in P]; li = x["jornada"] + x["suplente"]; vale, uno, S = {}, {}, x["sinergias"]; de = [V.get(s["cambio"]) for s in S]
    def suma(k, f):
        if (k, f) not in vale: s = S[k]; vale[k, f] = sum(flujo({**x, "sinergias": [{**s, "mes": s["mes"] + f, "lleno": s["lleno"] + f}], "costos": [], "riesgos": []})[0][0])
        return vale[k, f]
    def cambio(i, f):
        if (i, f) not in uno: p = {**P[i], **{k: None if P[i][k] is None else P[i][k] + f for k in ("prepara", "prueba", "arranca", "termina")}}; a, b = plazo(p, False); uno[i, f] = (p["prepara"], p["arranca"], p["termina"], choca(p, T), 0 if p["fijo"] else max(0, max(p["no_antes"], p["desde"]) - p["prepara"]), range(max(0, a), min(M, b)))
        return uno[i, f]
    def nota(F):
        C = [cambio(i, F[i]) for i in range(n)]; mal = sum(c[4] for c in C); L = {g: [b] * M for g, b in G.items()}
        for c, e, p in zip(C, E, P):
            if e is not None: mal += max(0, C[e][1] - c[0]) + max(0, C[e][2] - c[1])
            for g, h in p["horas"].items():
                l = L[g]
                for t in c[5]: l[t] += h
        return (mal, sum(c[3] for c in C), round(sum(h - li for l in L.values() for h in l if h > li), 6), -round(sum(suma(k, 0 if i is None else F[i]) for k, i in enumerate(de)), 6), sum(c[1] for c in C))
    return nota
def corrige(caso):
    """Ninguna sinergia da dinero antes de que su cambio se pruebe o arranque: la que venga antes se recorre, con todo y su mes completo"""
    x = limpio(caso); n = copy.deepcopy(caso); V = {p["nombre"]: p for p in x["cambios"] if p["nombre"]}; R = []
    for s, y in zip(n.get("sinergias") or [], x["sinergias"]):
        p = V.get(y["cambio"]); a = None if not p else p["prueba"] if p["prueba"] is not None else p["arranca"]
        if p and y["mes"] < a: f = p["arranca"] - y["mes"]; s["mes"], s["lleno"] = y["mes"] + f, y["lleno"] + f; R.append(y["nombre"])
    return n, R
def acomoda(caso):
    """Prueba cada mes de arranque para cada cambio, varias vueltas, y se queda con el mejor calendario. Regresa el caso nuevo y qué se movió"""
    caso, corregidas = corrige(caso); x = limpio(caso); P = x["cambios"]; nota_ = rapida(x); ini = [0 if p["fijo"] or p["prepara"] < 0 else None for p in P]; mejor = None
    for arranque in ("hoy", "pronto", "tarde"):
        F = [0 if i == 0 else 0 if arranque == "hoy" else (max(p["no_antes"], p["desde"]) - p["prepara"] if arranque == "pronto" else M - 1 - p["termina"]) for i, p in zip(ini, P)]; v = nota_(F)
        for _ in range(8):
            antes = v
            for i, p in enumerate(P):
                if ini[i] == 0: continue
                for f in range(-p["prepara"], M - p["termina"]):
                    G = F[:]; G[i] = f; w = nota_(G)
                    if w < v: v, F = w, G
            for i in range(len(P)):       # de dos en dos, para que uno le ceda el lugar al otro
                for j in range(i + 1, len(P)):
                    if ini[i] == 0 or ini[j] == 0: continue
                    for a, b in ((1, -1), (-1, 1), (1, 1), (-1, -1), (2, -2), (-2, 2), (3, 3), (-3, -3)):
                        G = F[:]; G[i] += a; G[j] += b
                        if any(P[k]["prepara"] + G[k] < 0 or P[k]["termina"] + G[k] > M - 1 for k in (i, j)): continue
                        w = nota_(G)
                        if w < v: v, F = w, G
            if v == antes: break
        if mejor is None or v < mejor[0]: mejor = (v, F)
    hoy = nota_de(x); v, F = mejor; sirve = v[:4] < hoy[:4] and (v[:3] < hoy[:3] or hoy[3] - v[3] > .02 * max(x["prima"], 1)); n = copy.deepcopy(caso)
    if not sirve: F = [0] * len(P)
    for p, f in zip(n.get("cambios") or [], F):
        for k in ("prepara", "prueba", "arranca", "termina"):
            if p.get(k) not in (None, ""): p[k] = int(num(p[k])) + f
    D = {p["nombre"]: f for p, f in zip(P, F)}
    for s in n.get("sinergias") or []:
        f = D.get(s.get("cambio") or "", 0); s["mes"] = int(num(s.get("mes"))) + f; s["lleno"] = int(num(s.get("lleno"))) + f
    for k in n.get("costos") or []: f = max(-int(num(k.get("de"))), D.get(k.get("cambio") or "", 0)); k["de"] = int(num(k.get("de"))) + f; k["a"] = int(num(k.get("a"))) + f
    return dict(caso=n, corregidas=corregidas, movidos=[dict(n=p["nombre"], de=p["arranca"], a=p["arranca"] + f) for p, f in zip(P, F) if f], gana=ent(calcula(n)["queda"] - calcula(caso)["queda"]), antes=dict(temporada=hoy[1], horas=hoy[2]), despues=dict(temporada=(v if sirve else hoy)[1], horas=(v if sirve else hoy)[2]))
# ---------- lo que se lee
pesos = lambda v, i="es": ("−" if ent(v) < 0 else "") + "$" + f"{abs(ent(v)):,}"
exacto = lambda v: pesos(v) if isinstance(v, int) else ("−" if v < 0 else "") + "$" + f"{abs(v):,.2f}".rstrip("0").rstrip(".")   # las cuentas entregan enteros, menos cuando lo que falta no llega a un millón
TXT = {   # cada frase con su clave; {prima} es «$600 millones», {prima$} es «$600», [falta|faltan] escoge según la cifra
 "es": {
  "d.vacio": "Captura cuánto vale sola la empresa, la prima que pagaste y al menos una sinergia.",
  "d.si": "Recuperas la prima en {tiempo} y [sobra|sobran] {sobra}.",
  "d.justo": "Recuperas la prima en {tiempo} y no sobra nada.",
  "d.no": "No recuperas la prima: [falta|faltan] {falta}.",
  "d.si_detalle": "La recuperas incluso si solo llega el {minimo}% de las sinergias presupuestadas o si se atrasan {atraso}.",
  "d.justo_detalle": "No hay margen para un mes de atraso y necesitas el {minimo}% de las sinergias presupuestadas para recuperarla.",
  "d.no_detalle_a_tiempo": "Aunque todo llegue a tiempo, en diez años solo recuperas {maxima} de los {prima} de prima.",
  "d.no_detalle": "En diez años solo recuperas {maxima} de los {prima} de prima.",
  "d.t.uno": "un año",
  "d.t.medio": "medio año",
  "d.t.n": "{n} años",
  "d.t.uno_medio": "1 año y medio",
  "d.t.n_medio": "{n} años y medio",
  "d.a.uno": "un mes",
  "d.a.n": "{n} meses",
  "d.a.mas": "más de 60 meses",
  "t.prima.vacio": "Captura la prima que pagaste y las sinergias que la justifican, una por renglón.",
  "t.prima.falta": "Pagaste {falta} arriba del límite: la prima fue de {prima} y solo recuperas {maxima$}.",
  "t.prima.una": "«{sinergia}» aporta {vale} antes de costos, y tu prima máxima de {maxima} cubre la prima de {prima}.",
  "t.prima.varias": "Tu prima máxima de {maxima} cubre la prima de {prima}; la mayor aportación viene de «{sinergia}», pero necesitas combinar varias sinergias.",
  "t.prima.todas": "Tu prima máxima de {maxima} cubre la prima de {prima}, pero necesitas todas las sinergias presupuestadas para lograrlo.",
  "t.fuga.vacio": "Escribe qué clientes y qué personas se pueden ir.",
  "t.fuga.sin_cifra": "Escribe cuánta venta depende de cada grupo y qué parte se puede ir.",
  "t.fuga.grupo": "El grupo con más venta en riesgo es «{grupo}»: {venta} al año.",
  "t.alcance.vacio": "Pon cada área en una de las cuatro zonas.",
  "t.alcance.ya": "Unir ya: {areas}.",
  "t.alcance.cuidado": "Unir con cuidado: {areas}.",
  "t.alcance.no": "No tocar: {areas}.",
  "t.lista_mas": "{n} más",
  "t.sinergias.vacio": "Ponle a cada sinergia una cifra, un responsable y una fecha.",
  "t.sinergias": "De {promete} prometidos al año presupuestas {cuentas}, completos {cuando}.",
  "t.sinergias.en": "en el año {n}",
  "t.sinergias.despues": "después del año 4",
  "t.carga.vacio": "Escribe quién es clave en cada área y sus horas.",
  "t.carga.junto": "Arrancar todo a la vez lleva {a_quien} a {horas} horas a la semana.",
  "t.carga.responsable": "a {area}",
  "t.carga.fundadora": "a la fundadora",
  "t.carga.bien": "Por etapas, ninguna persona clave pasa de {tope} horas a la semana.",
  "t.carga.suplente": "Por etapas, nadie pasa de {tope} horas a la semana con [suplente|suplentes] para {areas}.",
  "t.carga.no": "Aun por etapas, {area} llega a {horas} horas y un suplente no alcanza: mueve otro cambio.",
  "t.calendario.vacio": "Escribe los cambios y el mes en que arranca cada uno.",
  "t.calendario.uno": "«{cambio}» cae en {temporada}: muévelo de fecha.",
  "t.calendario.temporada": "«{temporada}»",
  "t.calendario.temporada_sin_nombre": "temporada alta",
  "t.calendario.varios": "{n} cambios caen en {temporada}: muévelos de fecha.",
  "t.calendario.bien": "El último cambio arranca en {mes}, y ninguno cae en {temporada}.",
  "t.calendario.sin_temporada": "El último cambio arranca en {mes}.",
  "t.calendario.mes": "{mes} del año siguiente",
  "t.tablero.vacio": "Escoge seis indicadores y ponles su límite.",
  "t.tablero.uno": "Frena: «{indicador}» lleva dos semanas seguidas fuera de su límite.",
  "t.tablero.varios": "Frena: {n} indicadores llevan dos semanas seguidas fuera de su límite.",
  "t.tablero.ciego": "No avances todavía: a «{indicador}» le falta su dato o su límite.",
  "t.tablero.ciegos": "No avances todavía: a {n} indicadores les falta su dato o su límite.",
  "t.tablero.lectura": "No avances todavía: a «{indicador}» le falta la lectura de alguna de sus dos últimas semanas.",
  "t.tablero.lecturas": "No avances todavía: a {n} indicadores les falta la lectura de alguna de sus dos últimas semanas.",
  "t.tablero.seis": "No avances todavía: llevas {n} de los seis indicadores.",
  "t.tablero.avanza": "Avanza: ningún indicador lleva dos semanas seguidas fuera de su límite.",
  "t.recuperacion.vacio": "Captura la prima y las sinergias para ver en cuántos años la recuperas.",
  "t.recuperacion.si": "Recuperas la prima en {tiempo}. Si las sinergias llegan un año tarde, en {tiempo2}.",
  "t.recuperacion.si_no": "Recuperas la prima en {tiempo}. Si las sinergias llegan un año tarde, ni en diez.",
  "t.recuperacion.no_a_tiempo": "En diez años te [falta|faltan] {falta} de la prima, aunque todo llegue a tiempo.",
  "t.recuperacion.no": "En diez años te [falta|faltan] {falta} de la prima.",
  "a.falta.sola": "Cuánto vale la empresa sola, sin unirla a la tuya.",
  "a.falta.prima": "La prima que pagaste.",
  "a.falta.sinergias": "Al menos una sinergia que justifique la prima.",
  "a.falta.costos": "El costo de integrar: sistemas, liquidaciones y mudanzas.",
  "a.falta.margen": "El margen variable por cada $100 de venta que se va.",
  "a.falta.riesgos": "Qué clientes y qué personas se pueden ir.",
  "a.falta.retiene": "Qué retiene a «{grupo}».",
  "a.falta.responsable": "El responsable de «{sinergia}».",
  "a.falta.gente": "Quién es la persona clave de cada área y cuántas horas trabaja hoy.",
  "a.falta.temporada": "Los meses de temporada alta.",
  "a.falta.indicadores": "Completar los seis indicadores del tablero (llevas {n}).",
  "a.falta.lectura": "Cuánto marca hoy «{indicador}».",
  "a.falta.dos_semanas": "La lectura de «{indicador}» en cada una de las dos últimas semanas.",
  "a.falta.limite": "El límite de «{indicador}».",
  "a.ojo.dos_veces": "Los grupos suman {suma} de venta y la empresa vende {venta$}: alguien está contado dos veces.",
  "a.ojo.peor_con_plan": "En «{grupo}» se va más venta con tu plan que sin él.",
  "a.ojo.areas": "Las áreas en «Unir ya» y «Unir con cuidado» suman {suma}, pero las sinergias prometidas suman {promete}.",
  "a.ojo.no_tocar_vale": "«{area}» da {dinero} y decidiste no tocarla: confirma que vale más como está.",
  "a.ojo.parte_alta": "Presupuestas {parte}% de «{sinergia}»: confirma si tienes base para contar con casi todo.",
  "a.ojo.antes_de_tiempo": "La sinergia «{sinergia}» empieza antes de que arranque el cambio «{cambio}».",
  "a.ojo.horas": "{area} llega a {horas} horas en el mes {mes}: ni con un suplente baja a {tope}.",
  "a.ojo.temporada": "«{cambio}» arranca o se prueba en {temporada}.",
  "a.ojo.espera_arranque": "«{cambio}» arranca antes de que termine «{espera}».",
  "a.ojo.espera_prepara": "«{cambio}» empieza a prepararse antes de que arranque «{espera}».",
  "a.ojo.prima": "La prima rebasa en {falta} tu prima máxima.",
  "n.titulo_vacio": "Plan de integración",
  "n.montos": "Montos en millones de {moneda}.",
  "n.controles": "Con {llega}% de las sinergias y {tarde} [mes|meses] de atraso.",
  "n.controles.sinergias": "Con {llega}% de las sinergias.",
  "n.controles.atraso": "Con {tarde} [mes|meses] de atraso.",
  "n.prima.t": "Prima",
  "n.prima.pago": "Pagaste {precio} por una empresa que sola vale {sola$}.",
  "n.prima.base": "Se cuentan diez años de utilidad, después de {impuesto}% de impuestos y a {de_hoy} de hoy con una tasa de {tasa}% al año.",
  "n.prima.tabla": "Sinergia | Prometido al año | Presupuestado | Vale hoy | Responsable | Empieza",
  "n.prima.renglones": "Costo de integrar | Utilidad perdida | Prima máxima",
  "n.falta": "Falta",
  "n.fuga.t": "Quién se puede ir",
  "n.fuga.tabla": "Grupo | Venta en riesgo al año | Se va al año (con plan) | Para retener",
  "n.alcance.t": "Qué se une y qué no",
  "n.alcance.tabla": "Unir ya | Unir con cuidado | Para después | No tocar",
  "n.calendario.t": "Calendario",
  "n.calendario.tabla": "Cambio | Se prepara | Se prueba | Arranca",
  "n.calendario.antes": "antes del cierre",
  "n.tablero.t": "Cuándo frenar",
  "n.tablero.tabla": "Indicador | Hoy | Límite",
  "n.tablero.max": "máx",
  "n.tablero.min": "mín",
  "n.supuestos.t": "Supuestos del plan",
  "n.pendientes.t": "Lo que hay que pedir",
  "n.avisos.t": "Falta / No cuadra",
  "k.cuadra": "Todo cuadra.",
  "k.corregida": "«{sinergia}» daba dinero antes de que arrancara su cambio; ahora empieza con él.",
  "k.gana": "Con eso ganas {gana}.",
  "k.ya_bien": "El calendario ya está bien.",
  "k.sin": "Si una sinergia no llega, después de cubrir la prima queda:",
  "k.con_ella": "con ella, {sinergias}",
  "k.leimos": "Leímos {cifra} como {lugar}.",
  "k.miles": "Leímos {cifra} con punto decimal. Si son miles, escribe {lugar}.",
  "k.no_lee": "No pudimos leer «{cifra}» en «{lugar}». Escribe un solo número, sin sumas ni letras.",
  "k.existe": "Ya existe {archivo} y no se sobrescribe. Indica otro nombre.",
  "k.cierre": "No pudimos leer el mes del cierre «{cifra}». Escríbelo del 1 al 12, o con año: 2027-02.",
  "k.comas": "Las comas de las cifras se confunden con las que separan las columnas. Guarda el archivo en Excel o separa las columnas con punto y coma.",},
 "en": {
  "d.vacio": "Enter the company’s stand-alone value, the premium you paid, and at least one synergy.",
  "d.si": "You recover the premium in {tiempo}, with {sobra} to spare.",
  "d.justo": "You recover the premium in {tiempo}, with nothing to spare.",
  "d.no": "You don’t recover the premium: {falta} short.",
  "d.si_detalle": "You recover it even if only {minimo}% of budgeted synergies materialize or if they slip by {atraso}.",
  "d.justo_detalle": "There is no cushion for a one-month delay, and you need {minimo}% of budgeted synergies to recover the premium.",
  "d.no_detalle_a_tiempo": "Even on schedule, over ten years you recover only {maxima} of the {prima} premium.",
  "d.no_detalle": "Over ten years you recover only {maxima} of the {prima} premium.",
  "d.t.uno": "one year",
  "d.t.medio": "six months",
  "d.t.n": "{n} years",
  "d.t.uno_medio": "1.5 years",
  "d.t.n_medio": "{n}.5 years",
  "d.a.uno": "one month",
  "d.a.n": "{n} months",
  "d.a.mas": "over 60 months",
  "t.prima.vacio": "Enter the premium you paid and the synergies that justify it, one per line.",
  "t.prima.falta": "You overpaid by {falta}: the deal carried a {prima} premium when you can only recover {maxima}.",
  "t.prima.una": "“{sinergia}” adds {vale} before costs, and your {maxima} maximum premium covers the {prima} premium.",
  "t.prima.varias": "Your {maxima} maximum premium covers the {prima} premium; “{sinergia}” leads the way, though you need several synergies to get there.",
  "t.prima.todas": "Your {maxima} maximum premium covers the {prima} premium, though you need every budgeted synergy to get there.",
  "t.fuga.vacio": "List the customers and people who could leave.",
  "t.fuga.sin_cifra": "Enter the sales that depend on each group and the share at risk.",
  "t.fuga.grupo": "The group with the most sales at risk is “{grupo}”: {venta} a year.",
  "t.alcance.vacio": "Place each area in one of the four zones.",
  "t.alcance.ya": "Combine now: {areas}.",
  "t.alcance.cuidado": "Combine with care: {areas}.",
  "t.alcance.no": "Leave alone: {areas}.",
  "t.lista_mas": "{n} more",
  "t.sinergias.vacio": "Give each synergy a figure, a lead, and a start date.",
  "t.sinergias": "Out of {promete} promised a year, you budget {cuentas}, reached in full {cuando}.",
  "t.sinergias.en": "in year {n}",
  "t.sinergias.despues": "after year 4",
  "t.carga.vacio": "List each area’s key person and their hours.",
  "t.carga.junto": "Doing everything at once puts {a_quien} at {horas} hours a week.",
  "t.carga.responsable": "{area}",
  "t.carga.fundadora": "the founder",
  "t.carga.bien": "In stages, no key person goes over {tope} hours a week.",
  "t.carga.suplente": "In stages, nobody goes over {tope} hours a week with [a backup|backups] for {areas}.",
  "t.carga.no": "Even in stages, {area} hits {horas} hours and a backup is not enough: push back another change.",
  "t.calendario.vacio": "List the changes and the month each one starts.",
  "t.calendario.uno": "“{cambio}” falls during {temporada}: move it.",
  "t.calendario.temporada": "{temporada}",
  "t.calendario.temporada_sin_nombre": "peak season",
  "t.calendario.varios": "{n} changes fall during {temporada}: move them.",
  "t.calendario.bien": "The last change starts in {mes}, and none falls during {temporada}.",
  "t.calendario.sin_temporada": "The last change starts in {mes}.",
  "t.calendario.mes": "{mes} of the following year",
  "t.tablero.vacio": "Choose six indicators and set a limit for each.",
  "t.tablero.uno": "Pause: “{indicador}” has breached its limit two weeks in a row.",
  "t.tablero.varios": "Pause: {n} indicators have breached their limits two weeks in a row.",
  "t.tablero.ciego": "Hold on: “{indicador}” is missing its reading or its limit.",
  "t.tablero.ciegos": "Hold on: {n} indicators are missing their reading or their limit.",
  "t.tablero.lectura": "Hold on: “{indicador}” is missing a reading for at least one of the last two weeks.",
  "t.tablero.lecturas": "Hold on: {n} indicators are missing a reading for at least one of the last two weeks.",
  "t.tablero.seis": "Hold on: you have {n} of the six indicators.",
  "t.tablero.avanza": "Go ahead: no indicator has breached its limit two weeks in a row.",
  "t.recuperacion.vacio": "Enter the premium and your synergies to see how many years it takes to recover it.",
  "t.recuperacion.si": "You recover the premium in {tiempo}. If synergies slip by a year, payback stretches to {tiempo2}.",
  "t.recuperacion.si_no": "You recover the premium in {tiempo}. If synergies slip by a year, you don’t recover it within ten.",
  "t.recuperacion.no_a_tiempo": "After ten years you are still {falta} short of the premium, even on schedule.",
  "t.recuperacion.no": "After ten years you are still {falta} short of the premium.",
  "a.falta.sola": "What the company is worth on its own, without combining it with yours.",
  "a.falta.prima": "The premium you paid.",
  "a.falta.sinergias": "At least one synergy that justifies the premium.",
  "a.falta.costos": "Integration cost: systems, severance, and moves.",
  "a.falta.margen": "The variable margin per $100 of lost sales.",
  "a.falta.riesgos": "Which customers and people could leave.",
  "a.falta.retiene": "What keeps “{grupo}.”",
  "a.falta.responsable": "The lead for “{sinergia}.”",
  "a.falta.gente": "The key person in each area and the hours they work today.",
  "a.falta.temporada": "The peak-season months.",
  "a.falta.indicadores": "The full set of six dashboard indicators (you have {n}).",
  "a.falta.lectura": "What “{indicador}” reads today.",
  "a.falta.dos_semanas": "A reading of “{indicador}” for each of the last two weeks.",
  "a.falta.limite": "The limit for “{indicador}.”",
  "a.ojo.dos_veces": "The groups add up to {suma} in sales and the company sells {venta}: someone is counted twice.",
  "a.ojo.peor_con_plan": "Lost sales for “{grupo}” are higher with your plan than without it.",
  "a.ojo.areas": "The areas in “Combine now” and “Combine with care” total {suma}, while promised synergies total {promete}.",
  "a.ojo.no_tocar_vale": "“{area}” is worth {dinero} and you chose to leave it alone: confirm it is worth more as it is.",
  "a.ojo.parte_alta": "You budgeted {parte}% of “{sinergia}”: confirm you have solid backing to count on nearly full capture.",
  "a.ojo.antes_de_tiempo": "The synergy “{sinergia}” starts generating value before the change “{cambio}” launches.",
  "a.ojo.horas": "{area} hits {horas} hours in month {mes}: even a backup does not bring it down to {tope}.",
  "a.ojo.temporada": "“{cambio}” starts or is tested during {temporada}.",
  "a.ojo.espera_arranque": "“{cambio}” starts before “{espera}” is finished.",
  "a.ojo.espera_prepara": "“{cambio}” starts preparing before “{espera}” starts.",
  "a.ojo.prima": "The premium exceeds your maximum premium by {falta}.",
  "n.titulo_vacio": "Integration plan",
  "n.montos": "Amounts in millions of {moneda}.",
  "n.controles": "With {llega}% of budgeted synergies and a {tarde}-month delay.",
  "n.controles.sinergias": "With {llega}% of budgeted synergies.",
  "n.controles.atraso": "With a {tarde}-month delay.",
  "n.prima.t": "Premium",
  "n.prima.pago": "You paid {precio} for a company worth {sola} on its own.",
  "n.prima.base": "Figures count ten years of profit, after {impuesto}% taxes and in today’s {de_hoy} at {tasa}% a year.",
  "n.prima.tabla": "Synergy | Promised per year | Budgeted | Worth today | Lead | Starts",
  "n.prima.renglones": "Integration cost | Lost profit | Maximum premium",
  "n.falta": "Missing",
  "n.fuga.t": "Who could leave",
  "n.fuga.tabla": "Group | Annual sales at risk | Lost per year (with plan) | Retention plan",
  "n.alcance.t": "What to combine and what not to",
  "n.alcance.tabla": "Combine now | Combine with care | Save for later | Leave alone",
  "n.calendario.t": "Calendar",
  "n.calendario.tabla": "Change | Prepare | Test | Start",
  "n.calendario.antes": "before closing",
  "n.tablero.t": "When to pause",
  "n.tablero.tabla": "Indicator | Today | Limit",
  "n.tablero.max": "max",
  "n.tablero.min": "min",
  "n.supuestos.t": "Plan assumptions",
  "n.pendientes.t": "What to request",
  "n.avisos.t": "Missing / Does not add up",
  "k.cuadra": "Everything adds up.",
  "k.corregida": "“{sinergia}” was scheduled to pay off before its change launched; it now starts with it.",
  "k.gana": "That adds {gana}.",
  "k.ya_bien": "The calendar is already right.",
  "k.sin": "If one synergy falls through, net value after the premium is:",
  "k.con_ella": "and with it, {sinergias}",
  "k.leimos": "We read {cifra} as {lugar}.",
  "k.miles": "We read {cifra} with a decimal point. If you meant thousands, write {lugar}.",
  "k.no_lee": "We couldn’t read “{cifra}” in “{lugar}”. Enter a single number, with no formulas or letters.",
  "k.existe": "{archivo} already exists and will not be overwritten. Choose another name.",
  "k.cierre": "We couldn’t read the closing month “{cifra}”. Enter 1 to 12, or include the year: 2027-02.",
  "k.comas": "The commas in your figures get mixed up with the ones that separate columns. Save the file in Excel, or separate the columns with semicolons.",},}
def uno(v): return "$" + (f"{v:.1f}".removesuffix(".0") if v < 100 else f"{ent(v):,}")
def monto(t, i): return t + (" million" if i == "en" else " millón" if t == "$1" else " millones")
def dice(clave, i, **v):
    """La frase de esa clave con sus datos. {prima} es «$600 millones»; {prima$}, «$600»; [falta|faltan] escoge según n, la cifra que va junto"""
    def pon(m):
        x = v[m[1]]; return str(x) if isinstance(x, str) and not x.startswith("$") or m[1] in SUELTOS else (x if isinstance(x, str) else pesos(x)) if m[2] else monto(x if isinstance(x, str) else pesos(x), i)
    return re.sub(r"\{(\w+)(\$?)\}", pon, re.sub(r"\[([^|\]]*)\|([^\]]*)\]", lambda m: m[1 if fino(v.get("n", 2)) == 1 else 2], TXT[i][clave]))
SUELTOS = set("moneda de_hoy tope n k tiempo tiempo2 atraso minimo horas mes parte llega tarde impuesto tasa sinergia sinergias grupo area areas a_quien cambio espera temporada indicador cuando cifra lugar archivo".split())   # lo que no es dinero
def lista(L, i, n=3):
    L = [y for y in L if y]; y = " y " if i == "es" else " and "
    if len(L) > n: L = L[:n - 1] + [dice("t.lista_mas", i, n=len(L) - n + 1)]
    return "" if not L else L[0] if len(L) == 1 else ", ".join(L[:-1]) + ("," if i == "en" and len(L) > 2 else "") + y + L[-1]
def anos(v, i): return dice("d.t." + ("medio" if v == .5 else "uno" if v == 1 else "uno_medio" if v == 1.5 else "n" if v == int(v) else "n_medio"), i, n=int(v))
def frases(caso, idioma="es", llega=100, tarde=0, prima=None, corto=True):
    """Lo que se concluye en cada paso. Va como título de la gráfica y en la nota"""
    e = calcula(caso, llega, tarde, prima); x = limpio(ajusta(caso, llega, tarde, prima)); i = idioma; es = i == "es"; R = {}; t = lambda q, **v: dice("t." + q, i, **v)
    I = sorted(e["inic"], key=lambda s: -s["vale"]); falta = e["falta"]
    if not I or e["prima"] <= 0: R["prima"] = t("prima.vacio")
    elif falta > 0: R["prima"] = t("prima.falta", falta=exacto(falta), prima=exacto(e["prima"]), maxima=exacto(max(0, e["queda"])))
    else:
        s = k = 0
        for y in I:
            s += y["vale"]; k += 1
            if s >= e["prima"]: break
        R["prima"] = t("prima.una" if k == 1 else "prima.todas" if k == len(I) else "prima.varias", sinergia=I[0]["n"], vale=I[0]["vale"], prima=e["prima"], maxima=e["queda"], k=({2: "dos", 3: "tres", 4: "cuatro"} if es else {2: "two", 3: "three", 4: "four"}).get(k, str(k)))
    r = e["riesgo"][:1]; R["fuga"] = t("fuga.grupo", grupo=r[0]["n"], venta=uno(r[0]["sin"])) if r and r[0]["sin"] else t("fuga.sin_cifra" if r else "fuga.vacio")
    de = lambda q: lista([a["n"] for a in e["areas"] if a["q"] == q], i, 2 if corto else 99); R["alcance"] = " ".join(t("alcance." + q, areas=de(q)) for q in ("ya", "cuidado", "no") if de(q)) or t("alcance.vacio")
    n = next((k + 1 for k, v in enumerate(e["rampa"]) if v >= e["cuentas"] * .97), None); R["sinergias"] = t("sinergias", promete=e["promete"], cuentas=e["cuentas"], cuando=t("sinergias.en", n=n) if n else t("sinergias.despues")) if I and e["promete"] else t("sinergias.vacio")
    tope = f'{x["jornada"]:g}'; k = e["pico"]; L = [max(L) for L in e["carga"][1]]; peor = max(L) if L else 0; U = [n for n, h in zip(e["gente"], L) if h > x["jornada"]]; q = k[0]["quien"] if L else ""
    R["capacidad"] = [t("carga.vacio")] * 2 if not L else [t("carga.junto", horas=k[0]["total"], area=q, a_quien=t("carga.fundadora") if q in ("Fundadora", "Founder") else t("carga.responsable", area=q)),
        t("carga.bien", tope=tope) if peor <= x["jornada"] else t("carga.suplente", n=len(U), areas=lista(U, i, 4 if corto else 99), tope=tope) if peor <= x["jornada"] + x["suplente"] else t("carga.no", area=e["gente"][L.index(peor)], horas=peor)]
    c = [p["nombre"] for p in x["cambios"] if choca(p, x["temporada"])]; u = max(x["cambios"], key=lambda p: p["arranca"]) if x["cambios"] else None
    tm = (x["temporada"] or {}).get("nombre") or ""; tm = t("calendario.temporada", temporada=tm) if tm else t("calendario.temporada_sin_nombre")
    R["calendario"] = t("calendario.vacio") if not u else t("calendario.uno", cambio=c[0], temporada=tm) if len(c) == 1 else t("calendario.varios", n=len(c), temporada=tm) if c else t("calendario.bien" if x["temporada"] else "calendario.sin_temporada", mes=mes_de(e, u["arranca"], i), temporada=tm)
    B = e["tablero"]["ind"]; f = [y["n"] for y in B if y["fuera"]]; ciego = [y["n"] for y in B if y["sin"] or y["sin_lim"]]; pocas = [y["n"] for y in B if y["pocas"]]
    R["alerta"] = t("tablero.vacio") if not B else t("tablero.uno", indicador=f[0]) if len(f) == 1 else t("tablero.varios", n=len(f)) if f else t("tablero.ciego", indicador=ciego[0]) if len(ciego) == 1 else t("tablero.ciegos", n=len(ciego)) if ciego else t("tablero.lectura", indicador=pocas[0]) if len(pocas) == 1 else t("tablero.lecturas", n=len(pocas)) if pocas else t("tablero.seis", n=len(B)) if len(B) < 6 else t("tablero.avanza")
    R["recuperacion"] = t("recuperacion.vacio") if not I or e["prima"] <= 0 else t("recuperacion.no_a_tiempo" if llega >= 100 and not tarde else "recuperacion.no", falta=exacto(falta), n=falta) if e["cruza"] is None else t("recuperacion.si", tiempo=anos(e["cruza"], i), tiempo2=anos(e["cruza_tarde"], i)) if e["cruza_tarde"] is not None else t("recuperacion.si_no", tiempo=anos(e["cruza"], i))
    return R
def mes_de(e, t, i):
    m = MES[i][(e["cierre"] + t) % 12]; return dice("t.calendario.mes", i, mes=m) if (e["cierre"] + t) // 12 == 1 else m
def decision(caso, idioma="es", llega=100, tarde=0, prima=None):
    """La respuesta en dos renglones: si la prima se paga y cuánto puede fallar antes de que deje de pagarse"""
    a = (caso, llega, tarde, prima); e = calcula(*a); m = margenes(*a); i = idioma; t = lambda q, **v: dice("d." + q, i, **v)
    if not e["inic"] or e["prima"] <= 0: return dict(bien=None, s=t("vacio"), d="")
    so = max(0, e["queda"] - e["prima"]); fa = e["falta"]
    if fa: return dict(bien=False, s=t("no", falta=exacto(fa), n=fa), d=t("no_detalle_a_tiempo" if llega >= 100 and not tarde else "no_detalle", maxima=exacto(max(0, e["queda"])), prima=exacto(e["prima"])))
    g = m["aguanta"] or 0; at = t("a.uno") if g == 1 else t("a.mas") if g >= 60 else t("a.n", n=g)
    return dict(bien=True, s=t("justo" if so < 1 else "si", tiempo=anos(e["cruza"], i), sobra=so, n=so), d=t("si_detalle" if g else "justo_detalle", minimo=min(100, m["minimo"]), atraso=at))
def revisa(caso, idioma="es"):
    """Lo que falta y lo que no cuadra, con el paso en que se corrige"""
    x = limpio(caso); e = calcula(caso); R = []
    def di(paso, q, **v): R.append(dict(paso=paso, tipo=q.split(".")[0], texto=dice("a." + q, idioma, **v)))
    if not x["sola"]: di("prima", "falta.sola")
    if not x["prima"]: di("prima", "falta.prima")
    if not x["sinergias"]: di("prima", "falta.sinergias")
    if x["venta"] and not x["margen"]: di("fuga", "falta.margen")
    if not x["riesgos"]: di("fuga", "falta.riesgos")
    s = sum(r["venta"] for r in x["riesgos"])
    if x["venta"] and s > x["venta"] * 1.001: di("fuga", "ojo.dos_veces", suma=s, venta=x["venta"])
    for r in x["riesgos"]:
        if not r["retiene"]: di("fuga", "falta.retiene", grupo=r["grupo"])
        if r["con"] > r["sin"]: di("fuga", "ojo.peor_con_plan", grupo=r["grupo"])
    d = sum(a["dinero"] for a in x["areas"] if a["decision"] in ("ya", "cuidado"))
    if x["areas"] and x["sinergias"] and abs(d - e["promete"]) >= 1: di("alcance", "ojo.areas", suma=d, promete=e["promete"])
    for a in x["areas"]:
        if a["decision"] == "no" and e["promete"] and a["dinero"] > .1 * e["promete"]: di("alcance", "ojo.no_tocar_vale", area=a["nombre"], dinero=a["dinero"])
    C = {p["nombre"]: p for p in x["cambios"]}
    for i in x["sinergias"]:
        if not i["responsable"]: di("sinergias", "falta.responsable", sinergia=i["nombre"])
        if i["parte"] > .95: di("sinergias", "ojo.parte_alta", parte=round(i["parte"] * 100), sinergia=i["nombre"])
        if i["cambio"] in C and i["mes"] < (C[i["cambio"]]["prueba"] if C[i["cambio"]]["prueba"] is not None else C[i["cambio"]]["arranca"]): di("sinergias", "ojo.antes_de_tiempo", sinergia=i["nombre"], cambio=i["cambio"])
    if x["sinergias"] and not x["costos"]: di("prima", "falta.costos")
    if not x["gente"]: di("capacidad", "falta.gente")
    for g, L in carga(x, False).items():
        h = max(L)
        if h > x["jornada"] + x["suplente"]: di("capacidad", "ojo.horas", area=g, horas=ent(h), mes=L.index(h), tope=f'{x["jornada"]:g}')
    for p in x["cambios"]:
        if choca(p, x["temporada"]): di("calendario", "ojo.temporada", cambio=p["nombre"], temporada=x["temporada"].get("nombre") or dice("t.calendario.temporada_sin_nombre", idioma))
        if p["espera"] in C and p["prepara"] >= C[p["espera"]]["arranca"] and p["arranca"] < C[p["espera"]]["termina"]: di("calendario", "ojo.espera_arranque", cambio=p["nombre"], espera=p["espera"])
        if p["espera"] in C and p["prepara"] < C[p["espera"]]["arranca"]: di("calendario", "ojo.espera_prepara", cambio=p["nombre"], espera=p["espera"])
    if x["cambios"] and not x["temporada"]: di("calendario", "falta.temporada")
    R += [dict(paso="calendario", tipo="ojo", texto=y) for y in avisos_de(ojo_cierre(caso), idioma)]
    B = e["tablero"]["ind"]
    if len(B) < 6: di("alerta", "falta.indicadores", n=len(B))
    for y in B:
        if y["sin"]: di("alerta", "falta.lectura", indicador=y["n"])
        elif y["pocas"]: di("alerta", "falta.dos_semanas", indicador=y["n"])
        if y["sin_lim"]: di("alerta", "falta.limite", indicador=y["n"])
    if e["prima"] > 0 and x["sinergias"] and e["falta"]: di("prima", "ojo.prima", falta=exacto(e["falta"]), prima=exacto(e["prima"]), maxima=exacto(max(0, e["queda"])))
    return R
def ve(caso, idioma="es", llega=100, tarde=0, prima=None):
    """Todo lo que la app pinta de un jalón"""
    a = (llega, tarde, prima); return dict(e=calcula(caso, *a), frases=frases(caso, idioma, *a), decision=decision(caso, idioma, *a), margenes=margenes(caso, *a), revisa=revisa(caso, idioma))
con_u = lambda v, u: f"${v:g}" if u == "$" else f"{v:g}%" if u == "%" else f"{v:g} {u}".strip()
def nota(caso, idioma="es", llega=100, tarde=0, prima=None):
    """La nota de una página para el comité, en HTML"""
    i = idioma; a = (caso, i, llega, tarde, prima); b = (caso, llega, tarde, prima); e, F, D = calcula(*b), frases(*a, corto=False), decision(*a); x = limpio(ajusta(*b)); h = lambda s: html.escape(str(s)); P = pesos; t = lambda q, **v: dice("n." + q, i, **v); mes = lambda q: mes_de(e, q, i)
    tabla = lambda C, R, al=(): "<table><tr>" + "".join(f"<th>{h(c)}</th>" for c in C.split(" | ")) + "</tr>" + "".join(("<tr class=al>" if k in al else "<tr>") + "".join(f"<td>{h(c)}</td>" for c in r) + "</tr>" for k, r in enumerate(R)) + "</table>"; o = [f"<h1>{h(x['nombre'] or t('titulo_vacio'))}</h1>", f"<p class=sub>{h(x['compra'])}{'. ' if x['compra'] else ''}{t('montos', moneda=x.get('moneda') or ('pesos mexicanos' if i == 'es' else 'Mexican pesos'))}</p>", f"<p class=dec><b>{h(D['s'])}</b> {h(D['d'])}</p>"]
    if llega != 100 or tarde: o.append("<p>" + h(t("controles" if llega != 100 and tarde else "controles.sinergias" if llega != 100 else "controles.atraso", llega=llega, tarde=tarde, n=tarde)) + "</p>")
    pago = t("prima.pago", precio=x["sola"] + x["prima"], sola=x["sola"]) + " " if x["sola"] else ""; pct = lambda v: f"{round(v * 100, 1):g}"
    o += [f"<h2>{t('prima.t')}</h2><p>{h(pago)}{h(F['prima'])} {h(t('prima.base', impuesto=pct(x['impuesto']), tasa=pct(x['tasa']), de_hoy='pesos' if not x.get('moneda') else 'dinero' if i == 'es' else 'money'))}</p>", tabla(t("prima.tabla"), [[s["n"], P(s["promete"]), P(s["cuenta"]), P(s["vale"]), s["quien"] or t("falta"), mes(s["mes"])] for s in e["inic"]] + [[n, "", "", exacto(v), "", ""] for n, v in zip(t("prima.renglones").split(" | "), (-e["costo"], -e["fuga"], e["queda"]))])] if e["inic"] else []
    if e["riesgo"]: o += [f"<h2>{t('fuga.t')}</h2>", tabla(t("fuga.tabla"), [[r["n"], uno(r["sin"]), uno(r["con"]), r["que"] or t("falta")] for r in e["riesgo"]])]
    if e["areas"]: o += [f"<h2>{t('alcance.t')}</h2>", tabla(t("alcance.tabla"), [[", ".join(y["n"] for y in e["areas"] if y["q"] == q) for q in ("ya", "cuidado", "luego", "no")]])]
    if e["proy"]: o += [f"<h2>{t('calendario.t')}</h2><p>{h(F['calendario'])} {h(F['capacidad'][1])}</p>", tabla(t("calendario.tabla"), [[p["n"], t("calendario.antes") if p["de"] < 0 else mes(p["de"]), "" if p["prueba"] is None else mes(p["prueba"]), mes(p["va"])] for p in e["proy"]])]
    if e["tablero"]["ind"]: o += [f"<h2>{t('tablero.t')}</h2><p>{h(F['alerta'])}{' ' + h(x['tablero']['causa']) if x['tablero']['causa'] else ''} {h(e['tablero']['haz'])}</p>", tabla(t("tablero.tabla"), [[y["n"], t("falta") if y["sin"] or y["s"][-1] is None else con_u(y["s"][-1], y["u"]), t("falta") if y["sin_lim"] else t("tablero.max" if y["mal"] == "+" else "tablero.min") + " " + con_u(y["lim"], y["u"])] for y in e["tablero"]["ind"]], [k for k, y in enumerate(e["tablero"]["ind"]) if y["fuera"]])]
    for q in ("supuestos", "pendientes"):
        if x[q]: o += [f"<h2>{t(q + '.t')}</h2><ul>" + "".join(f"<li>{h(y)}</li>" for y in x[q]) + "</ul>"]
    r = [y for y in revisa(caso, i) if not (y["paso"] == "prima" and y["tipo"] == "ojo")]   # la prima ya se dijo en el primer renglón
    for q, n in zip(("falta", "ojo"), t("avisos.t").split(" / ")):
        L = [y["texto"] for y in r if y["tipo"] == q]; o += [f"<h2>{n}</h2><ul>" + "".join(f"<li>{h(y)}</li>" for y in L) + "</ul>"] if L else []
    return "\n".join(o)
HOJA = "<!doctype html><html lang=%IDIOMA%><meta charset=utf-8><meta name=viewport content='width=device-width'><title>%TITULO%</title><style>body{font:15px/1.45 Archivo,system-ui,sans-serif;color:#0d1626;max-width:820px;margin:32px auto;padding:0 20px}h1{font-size:28px;margin:0}h2{font-size:17px;margin:22px 0 6px;color:#0d47a1}p{margin:6px 0}.sub{color:#3f4c62}.dec{font-size:18px;margin:14px 0}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid #cbd4e0;vertical-align:top}th{color:#3f4c62;font-weight:600}.al td{background:#fbf0d6;color:#6b4c0c;font-weight:600;-webkit-print-color-adjust:exact;print-color-adjust:exact}@media print{@page{size:letter;margin:12mm 15mm}body{font-size:11px;line-height:1.3;margin:0;max-width:none;padding:0}h1{font-size:20px}.dec{font-size:14px;margin:6px 0}p{margin:2px 0}h2{font-size:13px;margin:9px 0 1px;break-after:avoid}th,td{padding:2px 8px 2px 0}tr{break-inside:avoid}}</style>%NOTA%</html>"
def hoja(caso, idioma="es", llega=100, tarde=0, prima=None): return HOJA.replace("%IDIOMA%", idioma).replace("%TITULO%", html.escape(str(caso.get("nombre") or ""))).replace("%NOTA%", con_signo(nota(caso, idioma, llega, tarde, prima), caso))
def con_signo(s, caso):
    """El motor escribe todos los montos con $; si el caso trae otro signo («€», «R$»), se cambia al final"""
    q = str(caso.get("signo") or "$").strip(); return s if q == "$" else s.replace("$", q + (" " if q[-1:].isalpha() else ""))
# ---------- cifras escritas a mano, en un campo o en un archivo. La app lee igual (lectura, en app.js)
def _digitos(v):
    """Signo y dígitos, sin $, % ni espacios entre miles. None si trae letras, sumas o dos números"""
    m = re.fullmatch(r"([-+]?) ?\$? ?([-+]?)(\d{1,3}(?:[ '’]\d{3})+(?:[.,]\d*)?|[\d.,]*\d[\d.,]*) ?[%$]?", re.sub(r"\s", " ", str(v)).replace("−", "-").strip(), re.A); return m and ("-" if "-" in m[1] + m[2] else "", re.sub("[ '’]", "", m[3]))
def _decimal(t):
    """El signo que separa los decimales: el último si vienen los dos, o el que no agrupa de tres en tres. Vacío si puede ser cualquiera, como en 1,234 y 1.234"""
    c, p = t.count(","), t.count(".")
    if c and p: return "," if t.rfind(",") > t.rfind(".") else "."
    if c > 1 or p > 1: return "." if c else ","
    if c or p: a, b = re.split("[.,]", t); return ("," if c else ".") if len(b) != 3 or len(a) > 3 or a in ("", "0") else ""
    return ""
def lectura(v, col="."):
    """La cifra y, si la coma separó sus decimales, cómo se leyó. 1,250.50 y 1.250,50 son 1250.5; 1,234 es mil doscientos treinta y cuatro; 3,5 es 3.5. col: el signo decimal de su columna, para lo que puede ser cualquiera. None si no se puede leer"""
    if isinstance(v, (int, float)) and not isinstance(v, bool): return float(v), ""
    z = _digitos(v)
    if not z: return None, ""
    d = _decimal(z[1]) or (col if re.search("[.,]", z[1]) else "."); o = "." if d == "," else ","; m = d in ".," and re.fullmatch(r"(\d{1,3}(?:[%s]\d{3})+|\d*)(?:[%s](\d*))?" % (o, d), z[1])
    return (float(z[0] + (m[1].replace(o, "") or "0") + "." + (m[2] or "0")), z[0] + m[1].replace(".", ",") + ("." + m[2] if m[2] else "") if d == "," else "") if m else (None, "")
def columna(V):
    """Las cifras de una columna y lo que hay que avisar. Si una celda trae coma decimal, así se lee toda la columna; si unas traen coma y otras punto, lo que puede ser cualquiera no se lee"""
    S = {_decimal(z[1]) for z in (_digitos(v) for v in V if isinstance(v, str)) if z} - {""}; col = "?" if len(S) > 1 else "".join(S) or "."; L = [lectura(v, col) for v in V]
    A = [["no_lee", str(v), ""] for v, (n, _) in zip(V, L) if n is None][:3]; Y = [[str(v).strip(), y] for v, (_, y) in zip(V, L) if y]; q = next((q for q in Y if "." in q[1]), Y[0] if Y else None); W = [str(v).strip() for v, (n, _) in zip(V, L) if n]
    if q: A.insert(0, ["leimos", *q])
    elif W and all(isinstance(v, str) for v in V) and all(re.fullmatch(r"[-+−$\s]*[1-9]\d{0,2}\.\d{3}[$\s]*", w) for w in W): A.insert(0, ["miles", W[0], W[0].replace(".", ",")])
    return [n for n, _ in L], A
def pegadas(H):
    """Un CSV separado por comas con cifras como 3,5 sin comillas: la cifra se parte en dos columnas y ya no se sabe cuál es cuál"""
    H = [f for f in H if any(v.strip() for v in f)]; return any(any(str(v).strip() for v in f[len(H[0]):]) and any(re.search(r"\d$", a.strip()) and re.match(r"\d", b.strip()) for a, b in zip(f, f[1:])) for f in H[1:])
CIFRAS = set("sola prima precio venta margen impuesto tasa regresa suplente jornada promete parte mes lleno monto de a sin con dinero prepara prueba arranca termina no_antes desde limite valores".split())
def _cien(n, o, k): return n / 100 if n is not None and o.strip()[-1:] == "%" and k in ("parte", "sin", "con", "margen", "impuesto", "tasa", "regresa") else n   # 80% de una parte es 0.8
def _cifras_json(o, A, k="", papa=""):
    """Las cifras que en el JSON vienen entre comillas, «3,5», se vuelven números; 80% de una parte es 0.8"""
    if isinstance(o, dict): return {a: _cifras_json(b, A, a, k) for a, b in o.items()}
    if isinstance(o, list): return [_cifras_json(b, A, k, papa) for b in o]
    if not isinstance(o, str) or not o.strip() or k not in CIFRAS and papa not in ("gente", "horas"): return o
    n, y = lectura(o); n is None and A.append(["no_lee", o.strip(), k]); y and A.append(["leimos", o.strip(), y]); return _cien(n, o, k)
def avisos_de(L, i="es"): return [dice("k." + k, i, cifra=x, lugar=y) for k, x, y in L]
# ---------- archivos del visitante
CAMPOS = dict(sinergias=dict(nombre="sinergia synergy", razon="razon reason", promete="prometido promised", parte="parte share", mes="empieza starts", lleno="completa complete full", responsable="responsable lead owner", cambio="cambio change"), riesgos=dict(grupo="grupo group", venta="venta sales", sin="sin_plan without_plan", con="con_plan with_plan", retiene="que_lo_retiene para_retener what_keeps_them retention_plan"), areas=dict(nombre="area", dinero="dinero money", decision="decision"), cambios=dict(nombre="cambio change", prepara="prepara prepare", prueba="prueba test", arranca="arranca start", termina="termina end"), costos=dict(nombre="costo cost", monto="monto amount", de="desde from", a="hasta to"))
def lee(ruta):
    """Abre un caso.json, o listas en CSV o Excel: cada hoja con los encabezados de una lista (por ejemplo: sinergia, prometido, parte, empieza, completa, responsable). En «avisos» van las cifras que se leyeron con coma decimal. Si una no se puede leer, no entra nada del archivo y solo regresan los avisos"""
    A = []; d = _cifras_json(_abre(ruta, A), A); A += ojo_cierre(d); return {"avisos": [a for a in A if a[0] in ("no_lee", "comas", "cierre")]} if any(a[0] in ("no_lee", "comas", "cierre") for a in A) else {**d, "avisos": A} if A else d
def _abre(ruta, A):
    p = pathlib.Path(ruta); llano = lambda s: re.sub(r"\W+", "_", str(s or "").strip().lower().translate(str.maketrans("áéíóúñ", "aeioun"))).strip("_")
    if p.suffix.lower() == ".json": b = p.read_bytes(); d = json.loads(b.decode("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "cp1252" if _latino(b) else "utf-8-sig")); assert isinstance(d, dict), "caso.json"; return d
    if p.suffix.lower() == ".xlsx":
        try: import openpyxl
        except ImportError: sys.exit("Falta openpyxl para leer archivos de Excel. Guarda la hoja como CSV y vuelve a correr el comando.\n\nCannot read Excel files because openpyxl is missing. Save the sheet as CSV and run the command again.")
        H = [[[c for c in f] for f in w.iter_rows(values_only=True)] for w in openpyxl.load_workbook(p, data_only=True).worksheets]
    else:
        import csv; t = p.read_bytes(); t = t.decode("utf-8-sig") if b"\xff" not in t[:2] and not _latino(t) else t.decode("latin-1"); s = max(",;\t", key=t.lstrip().split("\n")[0].count); H = [list(csv.reader(t.splitlines(), delimiter=s))]
        if s == "," and pegadas(H[0]): A.append(["comas", "", ""])
    R = {}
    for h in H:
        h = [f for f in h if any(v not in (None, "") for v in f)]
        if len(h) < 2: continue
        cab = [llano(c) for c in h[0]]; mejor = max(CAMPOS, key=lambda k: sum(any(n in cab for n in v.split()) for v in CAMPOS[k].values())); Q = {k: next(cab.index(n) for n in v.split() if n in cab) for k, v in CAMPOS[mejor].items() if any(n in cab for n in v.split())}
        if len(Q) < 2: continue
        L, pct = [], set()   # pct: los que ya venían escritos con su signo de porcentaje
        F = [{k: f[j] for k, j in Q.items() if j < len(f) and f[j] not in (None, "")} for f in h[1:]]
        for k in Q:   # cada columna de cifras se lee completa
            if k not in ("nombre", "razon", "responsable", "cambio", "grupo", "retiene", "decision"):
                V = [y for y in F if k in y]; N, a = columna([y[k] for y in V]); A += [[q, x, z or str(h[0][Q[k]]).strip()] for q, x, z in a]; pct |= {(k, id(y)) for y in V if str(y[k]).strip().endswith("%")}
                for y, n in zip(V, N): y[k] = n or 0.
        for y in F:
            if "decision" in y: y["decision"] = next((d for d, n in (("no", ("no_", "leave")), ("cuidado", ("cuidado", "care")), ("ya", ("ya", "now"))) if any(q in llano(y["decision"]) + "_" for q in n)), "luego")
            if y: L.append(y)
        for k in ("parte", "sin", "con"):
            cien = any(y.get(k, 0) > 1 for y in L if (k, id(y)) not in pct)
            for y in L:
                if k in y and ((k, id(y)) in pct or cien): y[k] = y[k] / 100
        R[mejor] = L
    if not R: raise ValueError("no encontré ninguna lista")
    return R
def _latino(t):
    try: t.decode("utf-8-sig"); return False
    except UnicodeDecodeError: return True
def ejemplo(cual="super", idioma="es"): return copy.deepcopy(EJEMPLOS[idioma][cual])
ROT = {"es": dict(prima="Prima", fuga="Fuga", alcance="Alcance", sinergias="Sinergias", capacidad="Carga", calendario="Calendario", alerta="Tablero", recuperacion="Recuperación", falta="falta", ojo="no cuadra"), "en": dict(prima="Premium", fuga="Loss", alcance="Scope", sinergias="Synergies", capacidad="Workload", calendario="Calendar", alerta="Dashboard", recuperacion="Recovery", falta="missing", ojo="does not add up")}
if __name__ == "__main__":
    [z.reconfigure(encoding="utf-8") for z in (sys.stdout, sys.stderr) if hasattr(z, "reconfigure")]   # en Windows, para que no truene con «−» ni con acentos
    A = sys.argv[1:]; sale = None
    for z in ("--guardar", "--save"):
        if z in A: k = A.index(z); sale = (A[k + 1:k + 2] or [None])[0]; A = A[:k] + A[k + 2:]
    i = "en" if "--en" in A else "es"; A = [a for a in A if a != "--en"]
    if not A or A[0] in ("-h", "--help"): print(__doc__); sys.exit()
    for s in (sale, *(z for q in ("--html", "--acomodar") if q in A for z in A[A.index(q) + 1:A.index(q) + 2] if not z.startswith("--"))):   # nada se escribe encima de un archivo que ya existe
        if s and pathlib.Path(s).exists(): sys.exit(dice("k.existe", i, archivo=s))
    if A[0] == "--ejemplo":
        t = json.dumps(ejemplo(A[1] if len(A) > 1 else "super", i), ensure_ascii=False, indent=1)
        if sale: pathlib.Path(sale).write_text(t, encoding="utf-8"); t = sale
        print(t); sys.exit()
    c = lee(A[0]); op = {}; di = lambda *z: print(*(con_signo(str(q), c) for q in z))
    ojo = c.pop("avisos", []); [print(z, file=sys.stderr) for z in avisos_de(ojo, i)]
    if ojo and not c: sys.exit(1)
    if "--si" in A:
        for s in A[A.index("--si") + 1:]:
            if s.startswith("--"): break
            k, t = s.split("=")
            if k == "cierre" and t.strip(): c[k] = t; continue   # el mes también se escribe como 2027-02; abajo se revisa
            v, y = lectura(t)
            if v is None or y: print(*avisos_de([["leimos", t, y] if y else ["no_lee", t, k]], i), file=sys.stderr)
            if v is None: sys.exit(1)
            v = _cien(v, t, k.split(".")[-1])
            if k in ("prima", "llega", "tarde"): op[k] = int(v) if k == "tarde" else v
            elif k == "fuga": [r.update(con=min(1, num(r.get("con")) * v)) for r in c.get("riesgos") or []]   # fuga=2: se va el doble
            else:                                       # sinergias.1.parte=0.5, riesgos.2.con=0.2, tasa=0.10
                o, *P = [int(q) - 1 if q.isdigit() else q for q in k.split(".")]; P = [o] + P; o = c
                for q in P[:-1]: o = o[q]
                assert P[-1] in o or P[-1] in BASE, k; o[P[-1]] = v
    if ojo_cierre(c): print(*avisos_de(ojo_cierre(c), i), file=sys.stderr); sys.exit(1)
    if "--html" in A: s = A[A.index("--html") + 1]; pathlib.Path(s).write_text(hoja(c, i, **op), encoding="utf-8"); print(s)
    elif "--revisar" in A: [di(f"[{ROT[i].get(r['tipo'], r['tipo'])}] {ROT[i][r['paso']]}: {r['texto']}") for r in revisa(c, i)] or di(dice("k.cuadra", i))
    elif "--acomodar" in A:
        r = acomoda(c); k = A.index("--acomodar") + 1; [di("- " + dice("k.corregida", i, sinergia=y)) for y in r["corregidas"]]; n = (limpio(c)["cierre"], MES[i]); di("\n".join([f"- {m['n']}: {n[1][(n[0] + m['de']) % 12]}, {'mes' if i == 'es' else 'month'} {m['de']} → {n[1][(n[0] + m['a']) % 12]}, {'mes' if i == 'es' else 'month'} {m['a']}" for m in r["movidos"]] + [dice("k.gana", i, gana=r["gana"])] if r["movidos"] else [dice("k.ya_bien", i)]))
        if k < len(A) and not A[k].startswith("--"): pathlib.Path(A[k]).write_text(json.dumps(r["caso"], ensure_ascii=False, indent=1), encoding="utf-8"); print(A[k])
    else:
        d, F, m = decision(c, i, **op), frases(c, i, **op, corto=False), margenes(c, **op); di(d["s"], d["d"], "\n"); [di(f"- {ROT[i][k]}: {v if isinstance(v, str) else ' / '.join(v)}") for k, v in F.items()]; di("\n" + dice("k.sin", i)); [di(f"- {s['n']}{' (' + dice('k.con_ella', i, sinergias=lista(s['con'], i, 9)) + ')' if s['con'] else ''}: {exacto(s['queda'])}") for s in m["sin"]]
