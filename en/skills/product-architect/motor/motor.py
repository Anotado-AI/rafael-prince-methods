"""Decide si un producto digital que escribió la IA está listo para abrirse, y arma el expediente para programarlo.
python3 motor.py nuevo | ejemplo [prestamo|reserva] [completo] | caso.json | sombra archivo.csv [caso.json] | expediente caso.json   (--en para inglés)
Con --guardar archivo (o --save) escribe el resultado en ese archivo; así no depende de cómo guarde los acentos la terminal."""
import copy, json, math, re, sys
from decimal import Decimal, ROUND_HALF_UP
import prestamo as p, sombra as s
from frases import T
import reserva as aire
from arquitectura import PRODUCTOS, TITULOS

PIEZAS = ("identidad", "historial", "decision", "contrato", "deposito", "cobranza")
ARREGLO = dict(ine="espera", renapo="espera", vida="otro", antifraude="espera", imss="persona", buro="espera", listas="espera", spei="espera")
REVISION = dict(sembrados=40, modelo=14, casos=17, persona=6, reales=52)


def ejemplo(idioma="es", cual="piloto", tipo="prestamo", con_dia=True):
    """Dos ejemplos en el mismo formato que recibe la app y guarda la skill."""
    if tipo not in ("prestamo", "reserva"):
        raise ValueError("PRODUCTO")
    vuelo = tipo == "reserva"
    tabla = PRODUCTOS[idioma][int(vuelo)]
    ok = cual == "completo"
    if vuelo:
        t = aire.T[idioma]
        con = aire.conexiones(tabla)
        preguntas = [dict(pregunta=q, responde=r, respuesta=a) for q, r, a in t["preguntas"]]
        piezas = [[z[0], f'{z[1]} → {z[2]}', dato, area]
                  for z, dato, area in zip(tabla["mods"], t["guarda"], t["responsables"])]
        extras = dict(piezas=piezas, casos=list(t["casos"]), ia=list(t["ia"]), sal=list(t["sal"]))
        config = aire
        arreglo, revision = aire.ARREGLO, aire.REVISION
    else:
        con = [dict(x, nombre=nombre, da=da, via=via, plan=plan)
               for x, (nombre, da, via, plan) in zip(p.CONEXIONES, tabla["con"])]
        preguntas = T[idioma]["preguntas"]
        extras = {}
        config = p
        arreglo, revision = ARREGLO, REVISION
    k = dict(idioma=idioma, tipo=tipo, producto=tabla["nombre"], c=dict(config.CASO),
             conexiones=[dict(x, medida=True) for x in con], que=dict(arreglo) if ok else dict.fromkeys(arreglo, "sigue"),
             controles=ok, preguntas=[dict(q, respuesta=q["respuesta"] if ok else "") for q in preguntas],
             revision=dict(revision) if ok else None, **extras)
    if con_dia:
        k["sombra"] = comparar(arreglada=ok, tipo=tipo)["resumen"]
        k["origen_dia"] = "ejemplo"
    return k


def nuevo(idioma="es"):
    """Un caso en blanco para otro producto. Lo que se queda en null sale como pendiente, no se inventa."""
    return dict(idioma=idioma, producto="", tipo="otro", moneda=None, c={a: None for a in ("deja", "cuesta", *p.CASO)}, preguntas=[], piezas=[], conexiones=[], que={}, casos=[], ia=[], controles=False, revision=None, sombra=None, supuestos=[])


def resumen(x): return {k: x[k] for k in ("sin_monto", "promedio", "extras", "dinero_extra", "pagos_app", "dinero_improcedente", "solicitudes", "aprueba_banco", "aprueba_app", "de_mas", "de_menos", "sin_respuesta", "monto_de_mas", "dinero_de_mas", "monto_de_menos", "dinero_de_menos", "monto_menor", "dinero_menor", "repetidas", "firmadas", "salieron", "dinero_salio", "malas", "dinero", "fraudes", "en_espera", "raros", "tope95", "por", "horas", "perfil")}


def _limpia(k):
    k = copy.deepcopy(k or {}); [k.pop(a) for a in ("rev", "sal", "idioma", "producto", "supuestos", "sombra", "revision", "explicadas") if a in k and k[a] is None]; k.update({a: b for a, b in dict(c={}, que={}, preguntas=[], piezas=[], conexiones=[], casos=[], ia=[]).items() if a in k and k[a] is None}); vuelo = k.get("tipo") == "reserva"
    base = ejemplo(k.get("idioma", "es"), tipo="reserva" if vuelo else "prestamo", con_dia=False)
    [k.setdefault(a, b) for a, b in base.items() if a not in ("sombra", "revision", "preguntas")]; dadas = {a for a, b in k["c"].items() if b is not None}; k["c"] = dict(base["c"], **{a: k["c"][a] for a in dadas}); c = k["c"]
    if not vuelo and "deja" in dadas:
        k["tipo"] = "otro"
    otro = k["tipo"] == "otro"
    if otro: c.setdefault("deja", 0.0)
    k["preguntas"] = [dict(q, pregunta=str(q.get("pregunta") or "")) for q in k.get("preguntas") or [] if isinstance(q, dict)]
    if isinstance(k.get("piezas"), list): k["piezas"] = [list(z) for z in k["piezas"] if isinstance(z, (list, tuple)) and z]
    k["del_ejemplo"] = [a for a in (("deja", *BASICAS) if otro or vuelo else [z for z in p.CASO if z not in ("abandona", "persona", "controles")]) if a not in dadas]; k["producto"] = k["producto"] or ("" if otro else base["producto"])
    for a, b in c.items():
        if not isinstance(b, (int, float)) or isinstance(b, bool) or not math.isfinite(b) or b < 0 and a != "deja": raise ValueError("NUMERO:" + a)
    for a in ("aprueba", "incumple", "incumple_rechazado", "recupera", "recupera_fraude", "abandona", "generales"):
        if c.get(a, 0) > 1: raise ValueError("PARTE:" + a)
    for a in ("aprueba", "meses", "monto", "horas", "al_dia", "acepta", "primer_ano"):
        if not c.get(a, 1): raise ValueError("NUMERO:" + a)
    if not vuelo:
        c["meses"] = max(1, int(c["meses"]))
    c["al_dia"] = max(1, int(c["al_dia"]))
    for x in k["conexiones"]:
        x["medida"] = x.get("medida", True) and x.get("falla") is not None; x["nombre"] = x.get("nombre") or str(x["id"])
        defaults = dict(falla=0 if vuelo else .01, provoca=False, pieza="busqueda" if vuelo else "decision", da="")
        if not vuelo:
            defaults.update(rechaza=0, fraude=False, reserva=0, otro=60_000)
        for a, b in defaults.items():
            if x.get(a) is None: x[a] = b
        if any(isinstance(x[a], bool) or not isinstance(x[a], (int, float)) for a in ("falla", "rechaza", "reserva", "otro") if a in defaults): raise ValueError("NUMERO:" + str(x["nombre"]))
        if not 0 <= x["falla"] <= 1 or not 0 <= x.get("rechaza", 0) <= 1: raise ValueError("PARTE:" + str(x.get("nombre", x["id"])))
        k["que"][x["id"]] = k["que"].get(x["id"]) or "pendiente"
        if k["que"][x["id"]] not in p.QUE_HACE + (("consulta", "vigente", "despues") if vuelo else ()): raise ValueError("QUE_HACE:" + str(k["que"][x["id"]]))
    return k


BASICAS = ("monto", "al_dia", "acepta", "horas")
SEMBRADOS = 10      # con menos errores de prueba no se califica la revisión; la guía pide lo mismo y fuente/app.src.js lo repite
VACIAS = re.compile(r"(|no_se|no_se_sabe|falta|n_a|na|ninguno|nadie|no_one|nobody|none|(aun_|todavia_)?no_(lo_)?(se|sabemos|sabe_nadie)(_.*)?|nadie_(lo_)?sabe.*|(sin|por|falta)_(definir|decidir|confirmar|asignar|responsable|nombre).*|pendiente.*|pending.*|tbd.*|unknown|(i_|we_)?don_?t_know.*|not_sure.*|to_be_.*|unassigned)$")
def _vacia(z):
    """«No sé», «Pendiente» y «Por confirmar» no son respuestas. «No se deposita» sí lo es."""
    x = s._llano(z or ""); return bool(VACIAS.match(x)) and not re.match(r"no_se_(?!sabe)", x)
def _pendiente(q): return _vacia(q.get("respuesta"))
def _dia(so, vuelo=False):
    """La carga por hora del día que se repitió, si trae bastantes solicitudes. En la reserva cuentan las compras con lugar, minuto por minuto, como en el día del ejemplo; los casos guardados antes del 29-dic solo traen medias horas."""
    d = [int(z) for z in str(so["perfil"]).split()] if vuelo and so and so.get("perfil") else [h[0] + h[2] if vuelo else sum(h) for h in so["horas"]] if so and so.get("horas") else None; return d if d and sum(d) >= 300 else None


def autorizar(caso=None):
    """La decisión del comité: no abrir y qué falta, abrir con un tope diario o abrir completo."""
    k = _limpia(caso or ejemplo())
    c, que, con = k["c"], k["que"], k["conexiones"]
    v, a, so, rv = p.valores(c), p.puertas(que, con), k.get("sombra"), k.get("revision")
    vuelo = k["tipo"] == "reserva"
    dia = aire.minutos() if vuelo and (k.get("origen_dia") == "ejemplo" or not _dia(so)) else _dia(so, vuelo)
    t = p.tope(c, dia=dia)
    diseno = not so and not rv
    rev = None
    if rv and rv.get("sembrados"): h = sum(rv.get(z) or 0 for z in ("modelo", "casos", "persona")); rev = dict(s.revision(rv["sembrados"], h, rv.get("reales") or 0), hallados=h)
    if rev and vuelo and rv.get("reales") is None:
        rev["quedan"] = None
    pr, pz = k.get("preguntas") or [], k.get("piezas"); falta = (["cifras"] if set(k["del_ejemplo"]) & {"deja", *BASICAS} else []) + (["lista"] if not pr else ["preguntas"] if [q for q in pr if _pendiente(q)] else []) + ([] if pz is None else ["piezas"] if not pz else ["duenos"] if [z for z in pz if len(z) < 4 or _vacia(z[3])] else []) + (["conexiones"] if not con else []) + (["puerta"] if a["todas"] else []) + (["casos"] if "casos" in k and not k["casos"] else []); construir = not falta
    dif = so["malas"] + so.get("extras", 0) + so.get("de_menos", 0) + so.get("monto_de_menos", 0) if so else 0; raros = (so or {}).get("raros") or 0
    if not diseno: falta += (["medir"] if [x for x in con if not x["medida"]] else []) + (["sombra"] if not so else (["ilegibles"] if raros > .01 * (raros + so["solicitudes"]) else []) + (["diferencias"] if dif else ["pocas"] if so["tope95"] > .01 else [])) + (["revision"] if not rev or rv["sembrados"] < SEMBRADOS or not rev["hallados"] else []) + (["tope"] if not k["controles"] else [])
    n = c["al_dia"] if falta and not k["controles"] else t["prestamos"]; actividad = lambda n: aire.actividad(c, que, n, con) if vuelo else p.mes(c, que, n, k["controles"], con)
    m = actividad(n)
    sale = "no_deja" if v["bueno"] <= 0 and "deja" not in k["del_ejemplo"] else ("construye" if construir else "disena") if diseno else "cierra" if falta else "abre" if t["cabe"] else "tope" if t["prestamos"] else "nada"
    return dict(caso=k, sale=sale, falta=falta, puertas=a, tope=t, horas_para=p.horas_para(c, dia=dia), construir=construir, diferencias=dif, pendientes=[i for i, q in enumerate(pr) if _pendiente(q)], mes=m, completo=actividad(c["al_dia"]), valores=v, pago=None if vuelo else p.pago(c["monto"], c["tasa"], c["meses"]), revision=rev, sombra=so)


def topes(caso, horas):
    """Volumen diario, tope en pesos y exposición según el tiempo de respuesta."""
    k = _limpia(caso)
    vuelo, so = k["tipo"] == "reserva", k.get("sombra")
    dia = aire.minutos() if vuelo and (k.get("origen_dia") == "ejemplo" or not _dia(so)) else _dia(so, vuelo)
    curva = []
    for h in horas:
        tope = p.tope(k["c"], h, dia=dia)
        curva.append([h, tope["prestamos"], tope["dinero"], tope["pierde"]])
    return curva


def comparar(ruta=None, mapa=None, monto=None, arreglada=False, firmadas=(), tipo="prestamo", que=None):
    """Con archivo se comparan sus filas. Sin archivo se repite el día del producto."""
    if ruta:
        r = s.leer(ruta, mapa)
    else:
        if tipo == "reserva":
            reglas = que if que is not None else aire.ARREGLO if arreglada else dict.fromkeys(aire.ARREGLO, "sigue")
            filas = list(aire.filas(reglas, monto or aire.MONTO))
        else:
            filas = s.martes(arreglada=arreglada if que is None else False)
            if que is not None:
                for z in filas:
                    if z["app"] == "aprobada" and z["sin"] and que.get(z["sin"]) not in ("sigue", "pendiente"):
                        z["app"] = "espera"
        r = dict(filas=filas, raros=0, lecturas=[], columnas=[], mapa={})
    x = dict(s.compara(r["filas"], monto, firmadas, ejemplo=not ruta), raros=r["raros"])
    return dict(x, resumen=resumen(x), lecturas=r["lecturas"], columnas=r["columnas"], mapa=r["mapa"])


def archivo_ejemplo(idioma="es", arreglada=False, tipo="prestamo", monto=None):
    if tipo == "reserva":
        que = aire.ARREGLO if arreglada else dict.fromkeys(aire.ARREGLO, "sigue")
        return aire.csv_dia(aire.filas(que, monto or aire.MONTO), idioma)
    return s.a_csv(s.martes(arreglada=arreglada), idioma)


# ---------- Lo que se lleva ----------
def _medio(a, u): return Decimal(a).quantize(Decimal(u), ROUND_HALF_UP)      # el medio sube, como en la app: Python solo lo manda al par, y $69,250.50 salía $69,251 en la app y $69,250 en la nota
def _d(x, t): a = abs(x); m = f'{_medio(a / 1e5, "1") / 10:,f}'.removesuffix(".0"); return ("−" if x < -.5 else "") + (t["un_mill" if m == "1" else "mill"].format(m) if a >= 999_500 else f'{t["s"]}{_medio(a, "1"):,}')
def _c(x, t):
    """Una diferencia, con sus centavos si los trae: $248.45."""
    a = abs(x); return ("−" if x < 0 else "") + f'{t["s"]}{a:,.2f}' if a < 999_500 and round(a * 100) % 100 else _d(x, t)
def _otro(z, k):
    """Si el producto no es un préstamo, las frases hablan de operaciones."""
    for a, b in T[k["idioma"]]["otro"] if k["tipo"] == "otro" else aire.T[k["idioma"]]["palabras"] if k["tipo"] == "reserva" else (): z = z.replace(a, b)
    return z
def _num(z, F):
    """[préstamo|préstamos]: singular o plural según la cifra que va junto."""
    def va(m):
        q = min((min(abs(v.start() - m.end()), abs(m.start() - v.end())), v[1]) for v in re.finditer(r"\{(\w+)\}", z))[1]
        return m[1] if re.sub(r"[^\d.]", "", str(F.get(q, ""))) == "1" else m[2]
    return re.sub(r"\[([^\[\]|]*)\|([^\[\]|]*)\]", va, z)
def _y(x, t, q="y"):
    """INE e Incode; reservas u Operación."""
    if len(x) < 2: return "".join(x)
    z = " e " if t[q] == " y " and re.match(r"h?[ií](?!e)", x[-1], re.I) else " u " if t[q] == " o " and re.match(r"h?[oó]", x[-1], re.I) else t[q]
    return ", ".join(x[:-1]) + ("," if len(x) > 2 and t["y"] == " and " else "") + z + x[-1]      # en inglés va coma antes de «and»


def _todo(x, k): return _otro(x, k) if isinstance(x, str) else {a: _todo(b, k) for a, b in x.items()} if isinstance(x, dict) else [_todo(b, k) for b in x]


def _lapso(h, t):
    """48 horas, 7 días, 40 minutos o 50 segundos, hacia abajo."""
    u, x = ("dia", h / 24) if h >= 72 and h % 24 == 0 else ("segundo", max(1, math.floor(h * 3600))) if h < 1 / 60 else ("minuto", math.floor(h * 60)) if h < 1 else ("hora", math.floor(h * 10) / 10); return f'{x:g} {t["unidad"][u][x != 1]}'


def _moneda(t, k):
    """Con qué signo salen los montos: «US$», «€», «USD». Un caso sin el campo se queda como la página: $ en español y MXN en inglés, que son pesos mexicanos."""
    if not k.get("moneda"): return t
    m = str(k["moneda"]).strip(); m += " " if m[-1:].isalpha() else ""; en = k["idioma"] == "en"
    return dict(t, s=m, mill=m + ("{} million" if en else "{} millones"), un_mill=m + ("{} million" if en else "{} millón"))


def nota(caso, r=None):
    """Una página para quien autoriza: la decisión, por qué, qué se pide y qué la cambiaría."""
    r = r or autorizar(caso); k = r["caso"]; t = _moneda(T[k["idioma"]], k); n = t["nota"]; c, m, so, rv, tp, pu = k["c"], r["mes"], r["sombra"] or {}, r["revision"], r["tope"], r["puertas"]; D = lambda x: _d(x, t); Q = lambda x: _c(x or 0, t); N = lambda x: f"{x or 0:,.0f}"
    nom = {x["id"]: x["nombre"] for x in k["conexiones"]}; L = lambda x, q="y": _y([nom.get(i, i) for i in x], t, q); sin_cifras = "cifras" in r["falta"]; sin_monto = "monto" in k["del_ejemplo"] and not c.get("cuesta"); pend = [q for q in k.get("preguntas") or [] if _pendiente(q)]; uno = r["valores"]["fraude"]; deja = c.get("deja") or 0
    F = {a: N(so.get(a)) for a in ("solicitudes", "malas", "salieron", "fraudes", "en_espera", "de_menos", "monto_de_mas", "monto_de_menos", "monto_menor", "repetidas", "firmadas", "raros")} | dict(salieron=N(so.get("salieron", so.get("malas"))), dinero_de_menos=Q(so.get("dinero_de_menos")), dinero_menor=Q(so.get("dinero_menor")), renglones=N(so.get("solicitudes", 0) + (so.get("raros") or 0)), dinero_de_mas=Q(so.get("dinero_de_mas")), dinero=D(so.get("dinero_salio", so.get("dinero")) or 0), tope95=f'{so.get("tope95", 0) * 100:.2f}')
    F |= dict(reserva=D(m["reserva"]), fraude=D(-uno), producto=k["producto"] or n["sin_nombre"], sin_contestar=len(pend), datos=_y([t["campos"][a] for a in k["del_ejemplo"]], t), al_dia=N(c["al_dia"]), tope=D(tp["dinero"]), caben=N(tp["prestamos"]), salen=N(math.ceil(tp["salen"])), acepta=D(c["acepta"]), lapso=_lapso(c["horas"], t), para=_lapso(r["horas_para"], t), cuando=n["cuando"][0 if tp["ventana"] == 24 else 1].format(lapso=_lapso(tp["ventana"], t)), falsas=N(-uno / deja) if deja > 0 else "", deja=D(r["completo"]["bruto"] - m["bruto"]))
    F |= dict(abiertas=L(pu["todas"], "o"), siguen=L([i for i in pu["siguen"] if i not in pu["provoca"] + pu["reserva"] + pu["firmadas"]]), provoca=L([i for i in pu["provoca"] if i not in pu["firmadas"]]), con_reserva=L(pu["reserva"]), sin_medir=L([x["id"] for x in k["conexiones"] if not x["medida"]]), duenos=_y([str(z[0]) for z in k.get("piezas") or [] if len(z) < 4 or _vacia(z[3])], t))
    if rv: F |= dict(hallados=N(rv["hallados"]), sembrados=N(k["revision"]["sembrados"]), reales=N(k["revision"].get("reales")), quedan=N(math.ceil(rv["quedan"] or 0)), omitidos=N(rv["sembrados_sin_ver"]))
    f = lambda z: _otro(_num(z, F).format(**F), k); por = []; di = lambda a, si=True: por.append(f(n[a])) if si else None
    vuelo = k["tipo"] == "reserva"
    simulada = k.get("origen_dia") == "ejemplo"
    F.update(extras=N(so.get("extras")), extra=Q(so.get("dinero_extra")), sin_monto=N(so.get("sin_monto")), promedio=D(so.get("promedio") or 0), alta=D(c.get("alta") or 0))
    if vuelo:
        a = aire.T[k["idioma"]]
        # Los filtros sólo miden errores sembrados. No se infieren errores reales.
        n = dict(n, **{z: a[z] for z in ("dia", "espera", "saldo", "limite", "para", "ejemplo")})
        n.update(sale={**n["sale"], **a["sale"]}, pide={**n["pide"], **a["pide"]}, siguen=a["sigue"], firma=a["firma"],
                 provoca=a["provoca"], provoca_x=a["provoca"])
        if rv and k["revision"].get("reales") is None: n["revision"] = a["revision"]
        bruto = c["deja"] * (so.get("aprueba_app", 0) - so.get("de_mas", 0))
        reubica = so.get("de_mas", 0) * c["cuesta"]
        h = r["horas_para"]
        F.update(uno=D(c["deja"]), monto=D(c["monto"]), cuesta=D(c["cuesta"]), indebidas=N(so.get("de_mas")), importe=D(reubica),
                 bruto=D(bruto), saldo=D(bruto - reubica),
                 para=_lapso(math.floor(h) if h >= 1 else math.floor(h * 12 + 1e-9) / 12 + 1e-9 if h >= 1 / 12 else h, t))
        di("ejemplo", simulada)
        if so and not _dia(so, True) and not sin_cifras: por.append(a["perfil"])
    di("ejemplo", simulada and k["tipo"] == "prestamo")
    di("reserva" if sin_cifras else "reserva_x", not vuelo and pu["reserva"]); di("provoca" if sin_monto or (simulada and k["tipo"] == "prestamo") else "provoca_x", F["provoca"]); di("siguen", F["siguen"])
    for x in k["conexiones"]:
        if x["id"] in pu["firmadas"]: por.append(f(n["firma"]).replace("«x»", x["nombre"]).replace("«f»", str(x["firma"])))
    if so:
        if not vuelo and k.get("origen_dia") == "ejemplo" and k["tipo"] == "prestamo":
            count = so.get("por", {}).get("buro", {}).get("casos", 0)
            if count:
                F.update(n=N(count)); di("sin_buro")
        if vuelo and simulada:
            if so.get("sin_respuesta"): di("dia")
            if so.get("en_espera"):
                validas = so["aprueba_banco"] - so["aprueba_app"]
                F.update(validas=N(validas), lote=D(validas * c["monto"]))
                di("espera")
        elif so.get("salieron", so["malas"]): por.append(f(n["sombra_mal1" if so.get("salieron", so["malas"]) == 1 else "sombra_mal"].replace("{por_dinero}", n["por_dinero"] if so.get("dinero_salio", so["dinero"]) else "")) + (f(n["eran_fraude"]) if so.get("fraudes") and not vuelo else ""))
        elif not so["malas"] and not so.get("extras"): di("sombra_bien" if so["en_espera"] else "sombra_limpia")
        for campo in ("monto_de_mas", "repetidas", "de_menos", "monto_de_menos", "monto_menor", "firmadas"): di(campo + ("1" if so.get(campo) == 1 else ""), so.get(campo))
        if so.get("extras"):
            por.append(f(aire.T[k["idioma"]]["dobles"]))
        di("sin_monto" if so.get("promedio") else "sin_monto0", so.get("sin_monto"))
        if vuelo and simulada and so["de_mas"]: di("saldo")
        di("raros", "ilegibles" in r["falta"])
    if rv and vuelo and k["revision"].get("reales") is None:
        di("revision_nada" if not rv["hallados"] else "revision" if rv["sembrados_sin_ver"] else "revision_todo")
    elif rv and k["revision"]["sembrados"] < SEMBRADOS and 0 < rv["hallados"] and rv["sembrados_sin_ver"]: por.append(f(aire.T[k["idioma"]]["revision"]))      # con tan pocos no se estima cuántos errores reales quedan
    elif rv: di("revision_nada" if not rv["hallados"] else "revision0" if not k["revision"].get("reales") else "revision_todo" if not rv["quedan"] else "revision1" if rv["quedan"] <= 1 else "revision")
    di("falsas", not vuelo and F["falsas"] and not sin_monto and -uno / deja >= 1 if deja > 0 else False)
    if r["sale"] not in ("no_deja", "nada") and not sin_cifras:
        if vuelo:
            di("limite")
            di("para", not tp["cabe"])
        else:
            di("cabe" if tp["cabe"] else "tope")
            di("alta", k["tipo"] == "prestamo" and c["alta"])
            di("subir" if r["sale"] == "tope" else "caben", not tp["cabe"])
    di("del_ejemplo", k["del_ejemplo"] and not sin_cifras)
    if k.get("supuestos"): por.append(n["supuestos"].format("; ".join(str(z).rstrip(".") for z in ([k["supuestos"]] if isinstance(k["supuestos"], str) else k["supuestos"]))))
    diseno = r["sale"] in ("disena", "construye"); cual = lambda x: x + "1" if x == "preguntas" and len(pend) == 1 else "diferencias0" if x == "diferencias" and not so["malas"] and not so.get("extras") else "revision_pocos" if x == "revision" and rv and k["revision"]["sembrados"] < SEMBRADOS else x; pide = [f(n["pide"][cual(x)]) for x in r["falta"]]
    if diseno and pend: pide[r["falta"].index("preguntas")] += n["primeras"].format("; ".join(f'{q["pregunta"]} ({q.get("responde") or t["exp"]["nadie"]})' for q in pend[:3]))
    if vuelo:
        return dict(titulo=f(n["titulo_diseno" if diseno else "titulo"]),
                    decision=f(n["sale"][r["sale"]]), por=por,
                    pide=pide + ([f(z) for z in n["despues"]] if diseno else [a["prueba"]]),
                    cambia=list(a["cambia"]))
    return dict(titulo=f(n["titulo_diseno" if diseno else "titulo"]), decision=f(n["sale"][r["sale"]]), por=por, pide=pide + [f(z) for z in n["despues" if diseno else "siempre"]], cambia=[f(z) for z in n["cambia"][:2] + [n["cambia"][2 if c["horas"] >= 48 else 3]]])


def expediente(caso, r=None):
    """Lo que se le da a la herramienta que escribe el código, y a quien la revisa. Markdown."""
    r = r or autorizar(caso); k = r["caso"]; t = T[k["idioma"]]; e = _todo(t["exp"], k); c = k["c"]; n = nota(k, r); L = [f'# {e["titulo"].format(producto=k["producto"] or t["nota"]["sin_nombre"])}', "", e["intro"], "", f'## {e["h_dec"]}', "", n["decision"], ""] + [f"- {x}" for x in n["por"]] + ["", f'## {e["h_reglas"]}', "", e["p_reglas"], ""] + [f"{i + 1}. {x}" for i, x in enumerate(e["reglas"])]
    vuelo = k["tipo"] == "reserva"
    arq = PRODUCTOS[k["idioma"]][int(vuelo)] if k["tipo"] != "otro" and k["producto"] == PRODUCTOS[k["idioma"]][int(vuelo)]["nombre"] else None
    a = aire.T[k["idioma"]]
    reglas = aire.ARREGLO if vuelo else ARREGLO
    def accion(x):
        q = k["que"][x["id"]]
        if arq and q == reglas.get(x["id"]) and x.get("plan"):
            return x["plan"]
        return (t["que"] | a["acciones"])[q]
    if vuelo:
        e.update(ia=a["ia"], sal=a["sal"], fijos=a["casos"], piezas=[])
        if k.get("origen_dia") == "ejemplo": e["p_con"] = a["ejemplo_con"]
    if arq:
        q_ = TITULOS[k["idioma"]]; tabla = lambda cab, R: ["| " + " | ".join(z) + " |" for z in (cab, ["---"] * len(cab), *R)]
        L += ["", "## " + a["capas"], "", *tabla(q_["c"], arq["caps"])]
        L += ["", "## " + a["falla"], "", q_["p3"], "", *tabla([q_["c3"][j] for j in (0, 3, 4)], [[z[j] for j in (0, 3, 4)] for z in arq["mods"]])]
    if k.get("preguntas"): L += ["", f'## {e["h_preg"]}', "", e["p_preg"], "", "| " + " | ".join(e["c_preg"]) + " |", "|---|---|---|"] + ["| " + " | ".join(str(z).replace("|", "/").replace("\n", " ") for z in (q["pregunta"], q.get("responde") or e["nadie"], e["propuesta"].format(q["propuesta"]) if _pendiente(q) and q.get("propuesta") else e["pendiente"] if _pendiente(q) else q["respuesta"])) + " |" for q in k["preguntas"]]
    piezas, casos = k.get("piezas", e["piezas"]), k.get("casos", e["fijos"]); vacio = lambda x: [] if x else [e["pendiente"] + "."]
    L += ["", f'## {e["h_piezas"]}', "", e["p_piezas"], "", "| " + " | ".join(e["c_piezas"]) + " |", "|---|---|---|---|"] + ["| " + " | ".join(str(q or e["pendiente"]) for q in z) + " |" for z in piezas] + ([] if piezas else ["| " + " | ".join([e["pendiente"]] * 4) + " |"])
    L += ["", f'## {e["h_con"]}', "", e["p_con"], "", "| " + " | ".join(e["c_con"]) + " |", "|---|---|---|---|---|"] + ["| " + " | ".join([x["nombre"], x["da"] + (". " + x["via"] if x.get("via") else ""), f'{round(x["falla"] * 100, 2):g}%' if x["medida"] else e["sin_medir"], accion(x), e["si"] if x["provoca"] else e["no"]]).replace("\n", " ") + " |" for x in k["conexiones"]] + ([] if k["conexiones"] else ["| " + " | ".join([e["pendiente"]] * 5) + " |"])
    L += ["", f'## {e["h_casos"]}', "", e["p_casos"], ""]; j = 0
    for x in k["conexiones"]:
        j += 1
        q = k["que"][x["id"]]
        if (arq and q == reglas.get(x["id"])) or q in a["acciones"]:
            prueba = a["plan"].format(nombre=x["nombre"], accion=accion(x))
        else:
            prueba = e["caso"][q].format(x=x["nombre"])
        L.append(f"{j}. {prueba}")
    for z in casos: j += 1; L.append(f"{j}. {z}")
    if arq: L += ["", "## " + q_["h4"], "", q_["p4"], "", *tabla(q_["c4"], arq["prb"])]
    for h, q in (("h_ia", "ia"), ("h_rev", "rev"), ("h_sal", "sal")): L += ["", f"## {e[h]}", ""] + [f"- {z}" for z in k.get(q, e[q])] + vacio(k.get(q, e[q]))
    return "\n".join(L + [""])


def a_md(n, t): return "\n".join([f'# {n["titulo"]}', "", f'**{n["decision"]}**', ""] + [f"- {x}" for x in n["por"]] + ["", f'## {t["nota"]["h_pide"]}', ""] + [f"{i + 1}. {x}" for i, x in enumerate(n["pide"])] + ["", f'## {t["nota"]["h_cambia"]}', ""] + [f"- {x}" for x in n["cambia"]] + [""])


def explica(e, idioma="es"):
    a, _, b = str(e).partition(":"); q = T[idioma]["error"]; b = T[idioma]["campos"].get(b, b) if a in ("NUMERO", "PARTE") else b; a = f"FALTAN_{b.split(chr(124))[0]}" if a == "FALTAN" and "," not in b.split("|")[0] else a; return q.get(a, q["OTRO"]).format(b.split("|")[0], b.split("|")[-1])


def _abre(ruta):
    """Un caso, aunque lo haya escrito la terminal de Windows, que con «>» guarda en UTF-16 o en cp1252."""
    b = open(ruta, "rb").read()
    for cod in ("utf-16",) if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try: return json.loads(b.decode(cod))
        except UnicodeDecodeError: continue
    raise ValueError("OTRO")


def terminal(a):
    en = "--en" in a; sale = None
    for z in ("--guardar", "--save"):
        if z in a: j = a.index(z); sale = (a[j + 1:j + 2] or [None])[0]; a = a[:j] + a[j + 2:]
    a = [x for x in a if not x.startswith("--")]; i = "en" if en else "es"
    def saca(texto):
        if not sale: return print(texto)
        with open(sale, "w", encoding="utf-8", newline="\n") as f: f.write(texto.rstrip("\n") + "\n")
        print(sale)
    try:
        if not a or a[0] == "ejemplo":
            args = [z for z in a[1:] if z not in ("piloto", "completo")]
            tipo = args[0] if args else "prestamo"
            if tipo in ("aire", "aerolinea", "vuelo", "boleto", "booking", "1"): tipo = "reserva"
            if tipo in ("loan", "0"): tipo = "prestamo"
            if len(args) > 1 or tipo not in ("prestamo", "reserva"):
                print("ejemplo [prestamo|reserva] [completo] [--en]", file=sys.stderr)
                return 2
            saca(json.dumps(ejemplo(i, "completo" if "completo" in a else "piloto", tipo), ensure_ascii=False, indent=1))
            return 0
        if a[0] == "nuevo": saca(json.dumps(nuevo(i), ensure_ascii=False, indent=1)); return 0
        if a[0] == "sombra":
            q = _abre(a[2]) if len(a) > 2 else {}; x = comparar(a[1] if len(a) > 1 else None, monto=(q.get("c") or {}).get("monto"), firmadas=[z["folio"] if isinstance(z, dict) else z for z in q.get("explicadas") or []])
            if len(a) > 2:      # deja lo medido en el caso
                q["origen_dia"] = "archivo"; q["sombra"] = x["resumen"]; json.dump(q, open(a[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            saca(json.dumps(dict(columnas_usadas=x["mapa"], renglones_sin_leer=x["raros"], lecturas=x["lecturas"], **{a: b for a, b in x["resumen"].items() if a not in ("horas", "perfil")}, lista=x["lista"][:10], rechazo_de_mas=x["menos"][:10], montos_menores=x["menores"][:10]), ensure_ascii=False, indent=1)); return 0
        q = _abre(a[-1]); q["idioma"] = "en" if en else q.get("idioma") or i; r = autorizar(q); saca(expediente(q, r) if a[0] == "expediente" else a_md(nota(q, r), T[r["caso"]["idioma"]])); return 0
    except (ValueError, OSError, KeyError) as e: print(explica(e, i), file=sys.stderr); return 2


if __name__ == "__main__":
    [z.reconfigure(encoding="utf-8") for z in (sys.stdout, sys.stderr) if hasattr(z, "reconfigure")]; sys.exit(terminal(sys.argv[1:]))
