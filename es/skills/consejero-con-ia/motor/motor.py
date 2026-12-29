"""La cuenta del consejero: qué pasa con un proyecto nuevo si se repite lo que pasó con los proyectos que la empresa ya terminó.

  python3 motor.py --ejemplo > caso.json     el caso de la distribuidora, para ver el formato (con --en, en inglés)
  python3 motor.py caso.json                 el resultado y sus frases (con --en, en inglés; con --serie, también la caja de cada mes)

Desde otro programa: decide(caso) hace toda la cuenta y textos(caso, resultado, "es") la dice con palabras.
El formato del caso está en la hoja «caso» de las referencias de esta guía.

Cómo cuenta los meses. El mes 0 es el mes en que se firma. La caja de hoy es el saldo con el que empieza ese mes, y cada saldo es el del cierre del mes.
Lo que opera hoy la empresa deja su dinero desde el mes 0. La obra se paga del mes 1 al mes en que abre, y el proyecto empieza a dejar dinero el mes siguiente.
"""
import json
import math
import sys

from frases import FRASES

CASI = 1e-6                     # dos montos más cercanos que esto son el mismo
CASI_NADA = 1e-11               # lo que se perdona al buscar un tope, como parte del tamaño del caso: solo el redondeo de la computadora
MESES_DESPUES = 12              # meses que se cuentan después de abrir
MESES_SIN_PLAZO = 60            # los que se cuentan después de abrir si el proyecto no cubre su mensualidad y no se sabe cuántos pagos son
MESES_MAXIMO = 240              # 20 años: el plazo más largo que se acepta
PAGOS_MAXIMO = 600
SALIDA_MAXIMA = 360             # el último mes que puede tener una salida
RETRASO_MAXIMO = 360
PARECIDO = 1.5                  # un plan hasta 1.5 veces más largo o más corto que los anteriores se parece a ellos
MUCHO_MAS_GRANDE = 2            # veces el costo del proyecto anterior más grande
ETAPA_MINIMA = 0.25             # una etapa menor a esta parte del proyecto no se propone
TRIMESTRE = 3                   # el primer pago se mueve por trimestres completos


# ---------- números

def redondea(x, d):
    """Al más cercano, y el medio hacia arriba, como Math.round. Python redondea el medio al número par y daría otra cosa que JavaScript."""
    p = 10 ** d
    return math.floor(x * p + 0.5 + 1e-9) / p


def hacia_abajo(x, d):
    p = 10 ** d
    return math.floor(x * p + CASI) / p


def decimales(costo):
    """Decimales con los que se enseñan los montos, según el tamaño del proyecto."""
    if costo >= 50:
        return 0
    if costo >= 5:
        return 1
    return 2


def copia(x):
    return json.loads(json.dumps(x))


def o(x, si_falta):
    return si_falta if x is None else x


def con_nombre(x, si_falta):
    return si_falta if x is None or x == "" else str(x)


def es_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ---------- lo que se recibe

OPCIONES = {"unidad": ["millones", "miles", "pesos"], "retraso_en": ["meses", "proporcion"], "se_paga": ["conforme_avanza", "al_firmar"], "entrega": ["al_firmar", "conforme_avanza"]}


def es_ficha(x):
    return isinstance(x, dict)


def es_lista(x):
    return isinstance(x, list)


def revisa_forma(caso):
    """Lo que solo pasa si el caso.json se escribió a mano: un bloque que no es bloque, o una palabra que no es de las que se aceptan."""
    errores = []

    def mal(campo, esperado):
        errores.append({"clave": "formato", "datos": {"campo": campo, "esperado": esperado}})

    if not es_ficha(caso):
        mal("caso", "{...}")
        return errores
    for campo in ["proyecto", "caja", "credito", "etapa"]:
        if caso.get(campo) is not None and not es_ficha(caso[campo]):
            mal(campo, "{...}")
    for campo in ["anteriores", "salidas"]:
        if caso.get(campo) is not None and not es_lista(caso[campo]):
            mal(campo, "[...]")
        elif caso.get(campo) is not None:
            for x in caso[campo]:
                if not es_ficha(x):
                    mal(campo, "[{...}]")
    if len(errores) > 0:
        return errores
    etapa = o(caso.get("etapa"), {})
    if etapa.get("credito") is not None and not es_ficha(etapa["credito"]):
        mal("etapa.credito", "{...}")
        return errores

    def palabra(x, campo, opciones):
        if x is not None and x not in OPCIONES[opciones]:
            mal(campo, ", ".join(OPCIONES[opciones]))

    palabra(caso.get("unidad"), "unidad", "unidad")
    palabra(caso.get("retraso_en"), "retraso_en", "retraso_en")
    palabra(o(caso.get("proyecto"), {}).get("se_paga"), "proyecto.se_paga", "se_paga")
    palabra(o(caso.get("credito"), {}).get("entrega"), "credito.entrega", "entrega")
    palabra(o(etapa.get("credito"), {}).get("entrega"), "etapa.credito.entrega", "entrega")
    return errores


def revisa(caso):
    """Lista de errores que impiden hacer la cuenta. Vacía si el caso está bien."""
    errores = revisa_forma(caso)
    if len(errores) > 0:
        return errores

    def numero(x, campo, minimo, maximo, obligatorio):
        if x is None:
            if obligatorio:
                errores.append({"clave": "falta", "datos": {"campo": campo}})
            return
        if not es_numero(x):
            errores.append({"clave": "no_es_numero", "datos": {"campo": campo}})
        elif minimo == CASI and x < CASI:
            errores.append({"clave": "mayor_que_cero", "datos": {"campo": campo}})
        elif minimo is not None and x < minimo:
            errores.append({"clave": "muy_chico", "datos": {"campo": campo, "limite": minimo}})
        elif maximo is not None and x > maximo:
            errores.append({"clave": "muy_grande", "datos": {"campo": campo, "limite": maximo}})

    anteriores = o(caso.get("anteriores"), [])
    if len(anteriores) == 0:
        errores.append({"clave": "falta", "datos": {"campo": "anteriores"}})
    for i in range(len(anteriores)):
        p = anteriores[i]
        campo = "anteriores." + str(i + 1) + "."
        numero(p.get("meses_plan"), campo + "meses_plan", 1, MESES_MAXIMO, False)
        numero(p.get("meses_real"), campo + "meses_real", 0, MESES_MAXIMO, False)
        numero(p.get("costo_plan"), campo + "costo_plan", CASI, None, False)
        numero(p.get("costo_real"), campo + "costo_real", 0, None, False)
        numero(p.get("ampliacion"), campo + "ampliacion", 0, None, False)
        numero(p.get("meses_ampliacion"), campo + "meses_ampliacion", 0, MESES_MAXIMO, False)
        tiempo = p.get("meses_plan") is not None and p.get("meses_real") is not None
        dinero = p.get("costo_plan") is not None and p.get("costo_real") is not None
        if not tiempo and not dinero:
            errores.append({"clave": "anterior_sin_datos", "datos": {"campo": "anteriores." + str(i + 1), "nombre": con_nombre(p.get("nombre"), "#" + str(i + 1))}})

    p = o(caso.get("proyecto"), {})
    numero(p.get("meses"), "proyecto.meses", 1, MESES_MAXIMO, True)
    numero(p.get("costo"), "proyecto.costo", CASI, None, True)
    numero(p.get("deja_al_mes"), "proyecto.deja_al_mes", None, None, False)

    caja = caso.get("caja")
    if caja is not None:
        numero(caja.get("hoy"), "caja.hoy", None, None, True)
        numero(caja.get("minimo"), "caja.minimo", 0, None, False)
        numero(caja.get("operacion_al_mes"), "caja.operacion_al_mes", None, None, False)

    c = caso.get("credito")
    if c is not None:
        numero(c.get("monto"), "credito.monto", 0, None, True)
        numero(c.get("comision_pct"), "credito.comision_pct", 0, 100, False)
        numero(c.get("primer_pago"), "credito.primer_pago", 1, MESES_MAXIMO, False)
        numero(c.get("pago_al_mes"), "credito.pago_al_mes", 0, None, False)
        numero(c.get("pago_en_gracia"), "credito.pago_en_gracia", 0, None, False)
        numero(c.get("numero_pagos"), "credito.numero_pagos", 1, PAGOS_MAXIMO, False)
        numero(c.get("tasa_anual_pct"), "credito.tasa_anual_pct", 0, 100, False)
        if es_numero(c.get("tasa_anual_pct")) and 0 < c.get("tasa_anual_pct") < 1:
            errores.append({"clave": "tasa_en_puntos", "datos": {"campo": "credito.tasa_anual_pct"}})
        if o(c.get("monto"), 0) != 0 and c.get("pago_al_mes") is None and c.get("numero_pagos") is None:
            errores.append({"clave": "falta_pago", "datos": {"campo": "credito.pago_al_mes"}})

    salidas = o(caso.get("salidas"), [])
    for i in range(len(salidas)):
        campo = "salidas." + str(i + 1) + "."
        numero(salidas[i].get("monto"), campo + "monto", None, None, True)
        numero(salidas[i].get("mes"), campo + "mes", 0, SALIDA_MAXIMA, True)

    e = caso.get("etapa")
    if e is not None:
        numero(e.get("costo"), "etapa.costo", CASI, None, True)
        numero(e.get("meses"), "etapa.meses", 1, MESES_MAXIMO, False)
        numero(e.get("deja_al_mes"), "etapa.deja_al_mes", None, None, False)
        suyo = o(e.get("credito"), {})
        numero(suyo.get("monto"), "etapa.monto", 0, None, False)
        numero(suyo.get("pago_al_mes"), "etapa.pago_al_mes", 0, None, False)
        for campo in ["comision_pct", "primer_pago", "pago_en_gracia", "numero_pagos", "tasa_anual_pct"]:
            numero(suyo.get(campo), "etapa.otro", 1 if campo == "primer_pago" or campo == "numero_pagos" else 0, PAGOS_MAXIMO, False)
        if o(suyo.get("monto"), 0) != 0 and (c is None or o(c.get("monto"), 0) == 0):
            errores.append({"clave": "etapa_con_credito", "datos": {"campo": "credito.monto"}})
    return errores


def tasa_al_mes(credito):
    return o(credito["tasa_anual_pct"], 0) / 100 / 12


def saldo_al_empezar_a_pagar(credito, meses):
    """Lo que se debe un mes antes del primer pago. Los intereses que no se pagan en la gracia se suman al saldo.
    Cada peso causa intereses desde que el banco lo entrega: si es conforme avanza, en partes iguales durante los meses del plan. Lo que falte por entregar cuenta con su valor de ese mes."""
    i = tasa_al_mes(credito)
    saldo = credito["monto"] * reparto(credito["entrega"], 0, meses)
    for mes in range(1, credito["primer_pago"]):
        saldo = saldo * (1 + i) + credito["monto"] * reparto(credito["entrega"], mes, meses) - credito["pago_en_gracia"]
    vale = 1
    for mes in range(credito["primer_pago"], meses + 1):
        vale = vale / (1 + i)
        saldo = saldo + credito["monto"] * reparto(credito["entrega"], mes, meses) * vale
    return saldo


def pago_mensual(credito, meses):
    """Mensualidad fija que liquida el crédito en numero_pagos. Sin tasa reparte el saldo en partes iguales, que es lo menos que se puede pagar."""
    saldo = saldo_al_empezar_a_pagar(credito, meses)
    i = tasa_al_mes(credito)
    n = credito["numero_pagos"]
    if i == 0:
        return saldo / n
    crece = 1
    for k in range(n):
        crece = crece * (1 + i)
    return saldo * i * crece / (crece - 1)


def saldo_final(credito, meses):
    """Lo que se seguiría debiendo después de la última mensualidad. Sin tasa se cuenta solo el capital."""
    saldo = saldo_al_empezar_a_pagar(credito, meses)
    for k in range(credito["numero_pagos"]):
        saldo = saldo * (1 + tasa_al_mes(credito)) - credito["pago_al_mes"]
    return saldo


def completa(caso):
    """El mismo caso con todos los campos puestos. Lo que faltaba se llena y queda apuntado en «supuestos»."""
    x = copia(caso)
    supuestos = []

    def supone(clave, datos):
        supuestos.append({"clave": clave, "datos": datos})

    for i in range(len(x["anteriores"])):
        p = x["anteriores"][i]
        p["nombre"] = con_nombre(p.get("nombre"), "#" + str(i + 1))
        for campo in ["meses_plan", "meses_real", "costo_plan", "costo_real", "ampliacion", "meses_ampliacion"]:
            p[campo] = p.get(campo)
    p = x["proyecto"]
    p["nombre"] = o(p.get("nombre"), "")
    p["meses"] = int(redondea(p["meses"], 0))
    p["deja_al_mes"] = p.get("deja_al_mes")
    x["retraso_en"] = x.get("retraso_en")
    x["unidad"] = o(x.get("unidad"), "millones")
    x["caja"] = x.get("caja")
    x["credito"] = x.get("credito")
    x["etapa"] = x.get("etapa")
    x["salidas"] = o(x.get("salidas"), [])
    for i in range(len(x["salidas"])):
        s = x["salidas"][i]
        s["nombre"] = o(s.get("nombre"), "")
        s["mes"] = int(redondea(s["mes"], 0))
        s["se_puede_posponer"] = o(s.get("se_puede_posponer"), False)

    if x["caja"] is None:
        p["se_paga"] = o(p.get("se_paga"), "conforme_avanza")
        x["credito"] = None
        return {"caso": x, "supuestos": supuestos}

    if x["caja"].get("minimo") is None:
        x["caja"]["minimo"] = 0
        supone("minimo_cero", {})
    if x["caja"].get("operacion_al_mes") is None:
        x["caja"]["operacion_al_mes"] = 0
        supone("operacion_cero", {})
    elif x["caja"]["operacion_al_mes"] != 0:
        supone("operacion_igual", {"monto": x["caja"]["operacion_al_mes"]})
    if p.get("se_paga") is None:
        p["se_paga"] = "conforme_avanza"
        supone("obra_por_avance", {})

    c = x["credito"]
    if c is not None and c["monto"] == 0:
        x["credito"] = None
        c = None
    if c is None:
        supone("sin_credito", {})
    else:
        c["numero_pagos"] = None if c.get("numero_pagos") is None else int(redondea(c["numero_pagos"], 0))
        c["tasa_anual_pct"] = c.get("tasa_anual_pct")
        if c.get("entrega") is None:
            c["entrega"] = "al_firmar"
            supone("credito_al_firmar", {})
        if c.get("comision_pct") is None:
            c["comision_pct"] = 0
            supone("sin_comision", {})
        if c.get("primer_pago") is None:
            c["primer_pago"] = 1
            supone("primer_pago_inmediato", {})
        c["primer_pago"] = int(redondea(c["primer_pago"], 0))
        if c.get("pago_en_gracia") is None:
            c["pago_en_gracia"] = 0
            if c["primer_pago"] > 1:
                supone("intereses_al_saldo", {"primer_pago": c["primer_pago"]})
        c["pago_calculado"] = c.get("pago_al_mes") is None
        if c["pago_calculado"]:
            c["pago_al_mes"] = pago_mensual(c, p["meses"])
            if c["tasa_anual_pct"] is None:
                supone("pago_sin_intereses", {"pago": c["pago_al_mes"], "n": c["numero_pagos"]})
            else:
                supone("pago_calculado", {"pago": c["pago_al_mes"], "n": c["numero_pagos"], "pct": c["tasa_anual_pct"]})
    supone("solo_lo_escrito", {})
    return {"caso": x, "supuestos": supuestos}


# ---------- lo que ya pasó

def proyecto_pasado(p):
    """Cuánto se atrasó y cuánto costó de más un proyecto, sin contar lo que el consejo decidió ampliar."""
    r = {"nombre": p["nombre"], "retraso": None, "retraso_pct": None, "sobrecosto_pct": None, "ampliacion_pct": None}
    if p["meses_plan"] is not None and p["meses_real"] is not None:
        r["retraso"] = p["meses_real"] - o(p["meses_ampliacion"], 0) - p["meses_plan"]
        r["retraso_pct"] = 100 * r["retraso"] / p["meses_plan"]
    if p["costo_plan"] is not None and p["costo_real"] is not None:
        r["sobrecosto_pct"] = 100 * (p["costo_real"] - o(p["ampliacion"], 0) - p["costo_plan"]) / p["costo_plan"]
        r["ampliacion_pct"] = 100 * o(p["ampliacion"], 0) / p["costo_plan"]
    return r


def promedio(lista, campo):
    """Promedio simple: cada proyecto pesa lo mismo. None si ninguno trae el dato."""
    suma = 0
    n = 0
    for x in lista:
        if x[campo] is not None:
            suma = suma + x[campo]
            n = n + 1
    return None if n == 0 else suma / n


def el_mayor(lista, campo):
    """El primer renglón con el valor más alto. None si ninguno trae el dato."""
    mayor = None
    for x in lista:
        if x[campo] is not None and (mayor is None or x[campo] > mayor[campo] + CASI):
            mayor = x
    return mayor


def historia(caso):
    """Lo que dicen los proyectos terminados. Recibe el caso completo."""
    lista = []
    for p in caso["anteriores"]:
        lista.append(proyecto_pasado(p))
    h = {"n": len(lista), "proyectos": lista}
    h["retraso"] = promedio(lista, "retraso")
    h["retraso_pct"] = promedio(lista, "retraso_pct")
    h["sobrecosto_pct"] = promedio(lista, "sobrecosto_pct")
    h["ampliacion_pct"] = o(promedio(lista, "ampliacion_pct"), 0)

    con_tiempo = []
    mayor_costo = None
    for p in caso["anteriores"]:
        if p["meses_plan"] is not None and p["meses_real"] is not None:
            con_tiempo.append(p)
        if p["costo_plan"] is not None and (mayor_costo is None or p["costo_plan"] > mayor_costo):
            mayor_costo = p["costo_plan"]
    h["plan_promedio"] = promedio(con_tiempo, "meses_plan")
    h["mayor_costo"] = mayor_costo

    # Un retraso de 5 meses no dice lo mismo de un plan de 12 que de uno de 36: si el plan nuevo no se parece en duración, el retraso se cuenta en proporción.
    h["retraso_en"] = caso["retraso_en"]
    if h["retraso_en"] is None:
        h["retraso_en"] = "meses"
        if h["plan_promedio"] is not None:
            veces = caso["proyecto"]["meses"] / h["plan_promedio"]
            if veces > PARECIDO + CASI or veces < 1 / PARECIDO - CASI:
                h["retraso_en"] = "proporcion"

    tarde = el_mayor(lista, "retraso_pct" if h["retraso_en"] == "proporcion" else "retraso")
    caro = el_mayor(lista, "sobrecosto_pct")
    h["peor_retraso"] = tarde
    h["peor_sobrecosto"] = caro
    return h


# ---------- lo que pasaría

def retraso_en_meses(h, meses, retraso, retraso_pct):
    """Retraso para un plan de tantos meses, en meses enteros. Nunca menor a cero: no se cuenta con terminar antes de lo que promete el plan."""
    x = retraso
    if h["retraso_en"] == "proporcion":
        x = None if retraso_pct is None else meses * retraso_pct / 100
    return min(RETRASO_MAXIMO, max(0, int(redondea(o(x, 0), 0))))


def escenario(caso, nombre, retraso, sobrecosto_pct):
    """Cuándo abre y cuánto cuesta el proyecto con ese retraso y ese sobrecosto."""
    p = caso["proyecto"]
    extra = p["costo"] * max(0, sobrecosto_pct) / 100
    return {"nombre": nombre, "retraso": retraso, "sobrecosto_pct": max(0, sobrecosto_pct), "abre": p["meses"] + retraso, "costo": p["costo"] + extra, "extra": extra, "caja": None}


def reparto(como, mes, abre):
    """Qué parte del total se mueve ese mes: toda en el mes 0, o partes iguales del mes 1 al mes en que abre."""
    if como == "al_firmar":
        return 1 if mes == 0 else 0
    return 1 / abre if mes >= 1 and mes <= abre else 0


def pago_del_mes(credito, mes):
    if mes < 1:
        return 0
    if mes < credito["primer_pago"]:
        return credito["pago_en_gracia"]
    if credito["numero_pagos"] is not None and mes >= credito["primer_pago"] + credito["numero_pagos"]:
        return 0
    return credito["pago_al_mes"]


def movimientos(caso, e, mes):
    """Lo que entra (+) y sale (-) de la caja en un mes."""
    p = caso["proyecto"]
    c = caso["credito"]
    m = {"operacion": caso["caja"]["operacion_al_mes"], "salidas": 0, "credito": 0, "obra": 0, "comision": 0, "sobrecosto": 0, "pagos": 0, "deja": 0}
    for s in caso["salidas"]:
        if s["mes"] == mes:
            m["salidas"] = m["salidas"] - s["monto"]
    parte = reparto(p["se_paga"], mes, e["abre"])
    m["obra"] = -p["costo"] * parte
    m["sobrecosto"] = -e["extra"] * parte
    if c is not None:
        m["credito"] = c["monto"] * reparto(c["entrega"], mes, e["abre"])
        if mes == 0:
            m["comision"] = -c["monto"] * c["comision_pct"] / 100
        m["pagos"] = -pago_del_mes(c, mes)
    if mes > e["abre"]:
        if p["deja_al_mes"] is None:
            # Nadie dijo cuánto deja al abrir: se supone lo justo para que la caja no siga bajando.
            m["deja"] = max(0, -m["pagos"] - m["operacion"])
        else:
            m["deja"] = p["deja_al_mes"]
    return m


def suma(m):
    return m["operacion"] + m["salidas"] + m["credito"] + m["obra"] + m["comision"] + m["sobrecosto"] + m["pagos"] + m["deja"]


def falta_para_la_mensualidad(caso):
    """Lo que le falta cada mes a la empresa para pagar la mensualidad con el proyecto ya abierto. 0 si alcanza, si no hay crédito o si no se sabe cuánto deja."""
    c = caso["credito"]
    deja = caso["proyecto"]["deja_al_mes"]
    if c is None or deja is None:
        return 0
    falta = c["pago_al_mes"] - deja - caso["caja"]["operacion_al_mes"]
    return falta if falta > CASI else 0


def ultimo_mes(caso, abre):
    """Hasta qué mes se cuenta: un año después de abrir o la última salida. Si se sabe cuánto deja el proyecto, hasta el último pago del crédito."""
    hasta = abre + MESES_DESPUES
    for s in caso["salidas"]:
        hasta = max(hasta, s["mes"])
    c = caso["credito"]
    if c is not None and caso["proyecto"]["deja_al_mes"] is not None:
        if c["numero_pagos"] is not None:
            hasta = max(hasta, c["primer_pago"] + c["numero_pagos"] - 1)
        elif falta_para_la_mensualidad(caso) > 0:
            hasta = max(hasta, abre + MESES_SIN_PLAZO)
    return hasta


def camina(caso, e):
    """La caja al cierre de cada mes, desde el mes 0."""
    saldo = caso["caja"]["hoy"]
    serie = []
    for mes in range(0, ultimo_mes(caso, e["abre"]) + 1):
        saldo = saldo + suma(movimientos(caso, e, mes))
        serie.append(saldo)
    return serie


def cuenta_al_mes(caso, e, mes):
    """La misma caja, explicada en renglones que suman: de lo que hay hoy a lo que queda ese mes."""
    t = {"operacion": 0, "salidas": 0, "credito": 0, "obra": 0, "comision": 0, "sobrecosto": 0, "pagos": 0, "deja": 0}
    pagos = 0
    for k in range(0, mes + 1):
        m = movimientos(caso, e, k)
        for clave in t:
            t[clave] = t[clave] + m[clave]
        if m["pagos"] != 0:
            pagos = pagos + 1
    r = [{"clave": "hoy", "monto": caso["caja"]["hoy"]}]
    for s in caso["salidas"]:
        if s["mes"] <= mes:
            r.append({"clave": "salida", "nombre": s["nombre"], "monto": -s["monto"]})
    if mes >= e["abre"]:
        r.append({"clave": "aportacion", "monto": t["credito"] + t["obra"]})
    else:
        r.append({"clave": "credito", "monto": t["credito"]})
        r.append({"clave": "obra", "monto": t["obra"]})
    r.append({"clave": "comision", "monto": t["comision"]})
    r.append({"clave": "sobrecosto", "monto": t["sobrecosto"]})
    r.append({"clave": "operacion", "meses": mes + 1, "monto": t["operacion"]})
    c = caso["credito"]
    clave = "pagos" if pagos != 1 else "pagos_uno"
    if c is not None and c["pago_en_gracia"] > 0 and c["primer_pago"] > 1:
        clave = "pagos_gracia"
    r.append({"clave": clave, "mensualidades": pagos, "monto": t["pagos"]})
    r.append({"clave": "deja", "meses": max(0, mes - e["abre"]), "monto": t["deja"]})
    total = 0
    limpio = []
    for x in r:
        total = total + x["monto"]
        if x["monto"] != 0:
            limpio.append(x)
    limpio.append({"clave": "queda", "mes": mes, "monto": total})
    return limpio


def aguanta(caso, e, perdona=CASI):
    """Si la caja nunca baja del mínimo."""
    for saldo in camina(caso, e):
        if saldo < caso["caja"]["minimo"] - perdona:
            return False
    return True


def mira_caja(caso, e):
    """La caja de un escenario contra el mínimo."""
    serie = camina(caso, e)
    minimo = caso["caja"]["minimo"]
    minima = serie[0]
    mes_minima = 0
    mes_corta = None
    for mes in range(0, len(serie)):
        if serie[mes] < minima - CASI:
            minima = serie[mes]
            mes_minima = mes
        if mes_corta is None and serie[mes] < minimo - CASI:
            mes_corta = mes
    return {"abre": e["abre"], "minima": minima, "mes_minima": mes_minima, "aguanta": mes_corta is None, "sobra": minima - minimo, "falta": max(0, minimo - minima), "mes_corta": mes_corta, "al_abrir": serie[e["abre"]], "serie": serie, "cuenta": cuenta_al_mes(caso, e, mes_minima)}


def peor_caja(a_la_peor, a_la_media):
    """Tardar más reparte la obra en más meses y a veces eso alivia la caja: lo peor se vería mejor que el promedio. Cuenta la que quede más abajo de las dos."""
    return a_la_media if a_la_media["minima"] < a_la_peor["minima"] - CASI else a_la_peor


def veredicto(plan, medio, peor):
    if medio["caja"] is None:
        return "sin_caja"
    if medio["caja"]["aguanta"] and peor["caja"]["aguanta"]:
        return "aguanta"
    if medio["caja"]["aguanta"]:
        return "aguanta_el_promedio"
    if plan["caja"]["aguanta"]:
        return "no_aguanta"
    return "no_aguanta_ni_en_plan"


def evalua(caso, h):
    """El proyecto como lo promete el plan, con el promedio de los anteriores, con lo peor que ha pasado y repitiendo cada uno."""
    meses = caso["proyecto"]["meses"]
    tarde = o(h["peor_retraso"], {"nombre": None, "retraso": None, "retraso_pct": None})
    caro = o(h["peor_sobrecosto"], {"nombre": None, "sobrecosto_pct": None})
    plan = escenario(caso, "plan", 0, 0)
    medio = escenario(caso, "promedio", retraso_en_meses(h, meses, h["retraso"], h["retraso_pct"]), o(h["sobrecosto_pct"], 0))
    peor = escenario(caso, "peor", retraso_en_meses(h, meses, tarde["retraso"], tarde["retraso_pct"]), o(caro["sobrecosto_pct"], 0))
    cada_uno = []
    aguantan = 0
    for p in h["proyectos"]:
        # Si a un proyecto le falta el tiempo o el costo, se usa el promedio de los demás.
        meses_tarde = retraso_en_meses(h, meses, o(p["retraso"], h["retraso"]), o(p["retraso_pct"], h["retraso_pct"]))
        x = escenario(caso, p["nombre"], meses_tarde, o(o(p["sobrecosto_pct"], h["sobrecosto_pct"]), 0))
        r = {"nombre": x["nombre"], "abre": x["abre"], "costo": x["costo"], "caja_minima": None, "aguanta": None}
        if caso["caja"] is not None:
            c = mira_caja(caso, x)
            r["caja_minima"] = c["minima"]
            r["aguanta"] = c["aguanta"]
            if c["aguanta"]:
                aguantan = aguantan + 1
        cada_uno.append(r)
    if caso["caja"] is not None:
        plan["caja"] = mira_caja(caso, plan)
        medio["caja"] = mira_caja(caso, medio)
        peor["caja"] = peor_caja(mira_caja(caso, peor), medio["caja"])
    return {"veredicto": veredicto(plan, medio, peor), "escenarios": {"plan": plan, "promedio": medio, "peor": peor}, "cada_uno": cada_uno, "aguantan": None if caso["caja"] is None else aguantan}


# ---------- qué tendría que cambiar

def a_escala(caso, costo):
    """El mismo proyecto a otro tamaño: el crédito, las mensualidades y lo que deja cambian en la misma proporción. Los meses no cambian."""
    x = copia(caso)
    f = costo / caso["proyecto"]["costo"]
    x["proyecto"]["costo"] = costo
    if x["proyecto"]["deja_al_mes"] is not None:
        x["proyecto"]["deja_al_mes"] = x["proyecto"]["deja_al_mes"] * f
    if x["credito"] is not None:
        x["credito"]["monto"] = x["credito"]["monto"] * f
        x["credito"]["pago_al_mes"] = x["credito"]["pago_al_mes"] * f
        x["credito"]["pago_en_gracia"] = x["credito"]["pago_en_gracia"] * f
    return x


def busca(cabe, bajo, alto):
    """El valor más alto que todavía cabe, partiendo a la mitad. «bajo» cabe y «alto» no."""
    for i in range(60):
        medio = (bajo + alto) / 2
        if cabe(medio):
            bajo = medio
        else:
            alto = medio
    return bajo


def perdona_al_tope(caso):
    """Un tope no puede dejar la caja abajo del mínimo ni por un peso: con el margen de CASI, en millones, se pasaba hasta $2.
    Nunca perdona más que CASI: en pesos, el tope diría que cabe un monto que la cuenta de la etapa rechaza."""
    return min(CASI, CASI_NADA * max(abs(caso["caja"]["hoy"]), caso["caja"]["minimo"], caso["proyecto"]["costo"]))


def monto_maximo(caso, e):
    """El costo autorizado más grande con el que la caja no baja del mínimo, con el retraso y el sobrecosto de ese escenario.
    0 si la caja no aguanta ni sin proyecto; None si ni 10 veces este proyecto la baja del mínimo."""
    def cabe(costo):
        x = a_escala(caso, costo)
        return aguanta(x, escenario(x, "", e["retraso"], e["sobrecosto_pct"]), perdona_al_tope(caso))
    if not cabe(0):
        return 0
    tope = 10 * caso["proyecto"]["costo"]
    if cabe(tope):
        return None
    return busca(cabe, 0, tope)


def montos_maximos(caso, medio, peor):
    """El tope con el promedio y con lo peor. El segundo nunca es mayor que el primero, por lo mismo que en peor_caja."""
    a = monto_maximo(caso, medio)
    b = monto_maximo(caso, peor)
    if b is None or (a is not None and a < b):
        b = a
    return {"promedio": a, "peor": b}


def sobrecosto_maximo(caso, e):
    """El sobrecosto más alto que aguanta la caja si el retraso es el de ese escenario, en porcentaje. Negativo si no aguanta ni el presupuesto. None si no hay tope hasta 300% o no aguanta con nada."""
    def cabe(pct):
        x = copia(e)
        x["extra"] = caso["proyecto"]["costo"] * pct / 100
        return aguanta(caso, x, perdona_al_tope(caso))
    if not cabe(-100) or cabe(300):
        return None
    return busca(cabe, -100, 300)


def mueve_primer_pago(caso, meses):
    """Si la mensualidad la dio el visitante, se queda igual. Si la calculó el motor, se vuelve a calcular con los intereses de esos meses."""
    x = copia(caso)
    x["credito"]["primer_pago"] = x["credito"]["primer_pago"] + meses
    if x["credito"]["pago_calculado"]:
        x["credito"]["pago_al_mes"] = pago_mensual(x["credito"], x["proyecto"]["meses"])
    return x


def pospone(caso):
    """Sin las salidas que se pueden posponer."""
    x = copia(caso)
    quedan = []
    for s in x["salidas"]:
        if not s["se_puede_posponer"]:
            quedan.append(s)
    x["salidas"] = quedan
    return x


def resultado_del_cambio(caso, h):
    v = evalua(caso, h)
    medio = v["escenarios"]["promedio"]["caja"]
    peor = v["escenarios"]["peor"]["caja"]
    return {"veredicto": v["veredicto"], "caja_promedio": medio["minima"], "mes_promedio": medio["mes_minima"], "caja_peor": peor["minima"], "mes_peor": peor["mes_minima"]}


def meses_minimos(caso, medio):
    """Los menos meses que hay que mover el primer pago para que la caja aguante con el promedio. None si no alcanza ni con 60."""
    for meses in range(0, 61):
        if aguanta(mueve_primer_pago(caso, meses), medio):
            return meses
    return None


def cuando_se_puede_pagar(caso, medio, monto):
    """Primer mes después de abrir en que la caja alcanza para lo que se pospuso y ya no vuelve a bajar del mínimo, con el promedio. None si no se sabe cuánto deja el proyecto o no alcanza."""
    if caso["proyecto"]["deja_al_mes"] is None or not aguanta(caso, medio):
        return None
    serie = camina(caso, medio)
    mes = None
    menor = serie[len(serie) - 1]
    for k in range(len(serie) - 1, medio["abre"], -1):
        menor = min(menor, serie[k])
        if menor - monto >= caso["caja"]["minimo"] - CASI:
            mes = k
    return mes


def caso_etapa(caso, etapa):
    """El caso de la primera etapa. Lo que la etapa no diga se toma del proyecto completo, en proporción."""
    x = a_escala(caso, etapa["costo"])
    x["proyecto"]["nombre"] = o(etapa.get("nombre"), "")
    x["proyecto"]["meses"] = int(redondea(o(etapa.get("meses"), caso["proyecto"]["meses"]), 0))
    x["proyecto"]["deja_al_mes"] = o(etapa.get("deja_al_mes"), x["proyecto"]["deja_al_mes"])
    x["etapa"] = None
    if caso["credito"] is None:
        return x
    suyo = o(etapa.get("credito"), {})                               # aunque no diga nada de su crédito: si dura otros meses, la mensualidad calculada cambia
    c = x["credito"]
    if suyo.get("monto") is not None and suyo["monto"] == 0:
        x["credito"] = None
        return x
    if suyo.get("monto") is not None:
        f = suyo["monto"] / c["monto"]
        c["monto"] = suyo["monto"]
        c["pago_al_mes"] = c["pago_al_mes"] * f
        c["pago_en_gracia"] = c["pago_en_gracia"] * f
    for campo in ["comision_pct", "primer_pago", "pago_en_gracia", "numero_pagos", "tasa_anual_pct", "entrega"]:
        c[campo] = o(suyo.get(campo), c[campo])
    if suyo.get("pago_al_mes") is not None:
        c["pago_al_mes"] = suyo["pago_al_mes"]
        c["pago_calculado"] = False
    elif c["pago_calculado"]:
        c["pago_al_mes"] = pago_mensual(c, x["proyecto"]["meses"])
    return x


ORDEN = {"no_aguanta_ni_en_plan": 0, "no_aguanta": 1, "aguanta_el_promedio": 2, "aguanta": 3}


def mira_etapa(caso, h, completo, tope):
    """La primera etapa: la que trae el caso o, si no trae, la más grande que aguanta con lo peor que ha pasado. None si no hace falta o sale muy chica."""
    etapa = caso["etapa"]
    sugerida = etapa is None
    if sugerida:
        if tope is None or tope >= caso["proyecto"]["costo"] or tope < ETAPA_MINIMA * caso["proyecto"]["costo"]:
            return None
        etapa = {"costo": hacia_abajo(tope, decimales(caso["proyecto"]["costo"]))}
    x = caso_etapa(caso, etapa)
    v = evalua(x, h)
    maximos = montos_maximos(x, v["escenarios"]["promedio"], v["escenarios"]["peor"])
    return {"nombre": x["proyecto"]["nombre"], "sugerida": sugerida, "costo": x["proyecto"]["costo"], "credito": 0 if x["credito"] is None else x["credito"]["monto"], "pago_al_mes": 0 if x["credito"] is None else x["credito"]["pago_al_mes"],
            "conviene": ORDEN[v["veredicto"]] >= 2 and ORDEN[v["veredicto"]] > ORDEN[completo], "veredicto": v["veredicto"], "escenarios": v["escenarios"], "cada_uno": v["cada_uno"], "aguantan": v["aguantan"], "monto_maximo": maximos, "avisos": avisos(x, h, v)}


def condiciones(ya, nivel, cambios):
    """Lo menos que hay que pedir para llegar a ese nivel: primero lo que decide la empresa, después lo que decide el banco, al final las dos. [] si ya llega; None si no alcanza."""
    if ORDEN[ya] >= nivel:
        return []
    if cambios["posponer"] is not None and ORDEN[cambios["posponer"]["veredicto"]] >= nivel:
        return ["posponer"]
    if cambios["primer_pago"] is not None and ORDEN[cambios["primer_pago"]["veredicto"]] >= nivel:
        return ["primer_pago"]
    if cambios["juntos"] is not None and ORDEN[cambios["juntos"]["veredicto"]] >= nivel:
        return ["posponer", "primer_pago"]
    return None


def que_cambiar(caso, h, v):
    """Cada cambio por separado, los dos juntos y la etapa. Solo con caja."""
    medio = v["escenarios"]["promedio"]
    peor = v["escenarios"]["peor"]
    r = {"monto_maximo": montos_maximos(caso, medio, peor), "sobrecosto_maximo_pct": sobrecosto_maximo(caso, medio), "posponer": None, "primer_pago": None, "juntos": None}

    monto = 0
    nombres = []
    for s in caso["salidas"]:
        if s["se_puede_posponer"]:
            monto = monto + s["monto"]
            nombres.append(s["nombre"])
    if len(nombres) > 0:
        r["posponer"] = resultado_del_cambio(pospone(caso), h)
        r["posponer"]["nombres"] = nombres
        r["posponer"]["monto"] = monto
        r["posponer"]["se_puede_pagar_en"] = cuando_se_puede_pagar(pospone(caso), medio, monto)

    # El primer pago conviene después de abrir, aun con el peor retraso, para que lo cubra el proyecto y no la caja. Se pide por trimestres completos.
    c = caso["credito"]
    if c is not None and peor["abre"] + 1 > c["primer_pago"]:
        meses = TRIMESTRE * math.ceil((peor["abre"] + 1 - c["primer_pago"]) / TRIMESTRE)
        x = mueve_primer_pago(caso, meses)
        r["primer_pago"] = resultado_del_cambio(x, h)
        r["primer_pago"]["meses"] = meses
        r["primer_pago"]["primer_pago"] = c["primer_pago"] + meses
        r["primer_pago"]["pago_al_mes"] = x["credito"]["pago_al_mes"]
        r["primer_pago"]["meses_minimos"] = meses_minimos(caso, medio)
        if len(nombres) > 0:
            r["juntos"] = resultado_del_cambio(pospone(x), h)
            r["juntos"]["meses"] = meses
            r["juntos"]["primer_pago"] = c["primer_pago"] + meses
            r["juntos"]["meses_minimos"] = meses_minimos(pospone(caso), medio)
            r["juntos"]["se_puede_pagar_en"] = cuando_se_puede_pagar(pospone(x), medio, monto)

    r["condiciones"] = {"promedio": condiciones(v["veredicto"], 2, r), "peor": condiciones(v["veredicto"], 3, r)}
    r["etapa"] = mira_etapa(caso, h, v["veredicto"], r["monto_maximo"]["peor"])

    r["supuestos"] = []
    if c is not None:
        r["supuestos"].append({"clave": "misma_proporcion", "datos": {"pct": 100 * c["monto"] / caso["proyecto"]["costo"]}})
    if r["primer_pago"] is not None and not c["pago_calculado"]:
        r["supuestos"].append({"clave": "mismo_pago_al_mover", "datos": {"pago": c["pago_al_mes"]}})
    if r["etapa"] is not None:
        if r["etapa"]["sugerida"]:
            r["supuestos"].append({"clave": "etapa_se_puede_partir", "datos": {}})
        elif caso["etapa"].get("meses") is None:
            r["supuestos"].append({"clave": "etapa_mismo_plazo", "datos": {"meses": caso["proyecto"]["meses"]}})
        r["supuestos"].append({"clave": "etapa_sin_la_segunda", "datos": {}})
    return r


# ---------- lo que se supuso y lo que hay que mirar

def supuestos_de_la_historia(caso, h):
    r = []

    def supone(clave, datos):
        r.append({"clave": clave, "datos": datos})

    supone("historia_se_repite", {"proyectos": h["n"]})
    if h["retraso"] is None:
        supone("sin_dato_de_tiempo", {})
    elif h["retraso_en"] == "proporcion":
        supone("retraso_en_proporcion", {"pct": max(0, h["retraso_pct"]), "meses": caso["proyecto"]["meses"], "plan_promedio": h["plan_promedio"]})
    else:
        supone("retraso_en_meses", {"plan_promedio": h["plan_promedio"]})
    if h["sobrecosto_pct"] is None:
        supone("sin_dato_de_costo", {})
    if (h["retraso"] is not None and h["retraso"] < 0) or (h["sobrecosto_pct"] is not None and h["sobrecosto_pct"] < 0):
        supone("no_mejora_el_plan", {})
    tarde = h["peor_retraso"]
    caro = h["peor_sobrecosto"]
    if tarde is not None and caro is not None and tarde["nombre"] != caro["nombre"] and tarde["retraso"] > 0 and caro["sobrecosto_pct"] > 0:
        supone("peor_de_dos_proyectos", {"nombre_retraso": tarde["nombre"], "nombre_sobrecosto": caro["nombre"]})
    sin_revisar = 0
    for p in caso["anteriores"]:
        if p["ampliacion"] is None and p["costo_plan"] is not None and p["costo_real"] is not None and p["costo_real"] > p["costo_plan"]:
            sin_revisar = sin_revisar + 1
    if sin_revisar > 0:
        supone("sobrecosto_sin_separar", {})
    return r


def supuestos_de_la_caja(caso, medio, peor):
    r = []
    if peor["caja"]["abre"] != peor["abre"]:
        r.append({"clave": "peor_igual_al_promedio", "datos": {}})
    if medio["extra"] > 0 and caso["credito"] is not None:
        r.append({"clave": "extra_de_tu_caja", "datos": {"monto": medio["extra"]}})
    if caso["proyecto"]["deja_al_mes"] is None:
        pago = 0 if caso["credito"] is None else caso["credito"]["pago_al_mes"]
        hace_falta = pago - caso["caja"]["operacion_al_mes"]
        if hace_falta > CASI:
            r.append({"clave": "al_abrir_se_sostiene", "datos": {"monto": hace_falta}})
    if falta_para_la_mensualidad(caso) > 0 and caso["credito"]["numero_pagos"] is None:
        r.append({"clave": "credito_sin_plazo", "datos": {"meses": MESES_SIN_PLAZO}})
    return r


def avisos(caso, h, v):
    """Lo que un director debe mirar aunque la cuenta salga bien, de lo más grave a lo menos."""
    r = []

    def avisa(clave, datos):
        r.append({"clave": clave, "datos": datos})

    p = caso["proyecto"]
    c = caso["credito"]
    if caso["caja"] is not None:
        medio = v["escenarios"]["promedio"]
        peor = v["escenarios"]["peor"]
        minimo = caso["caja"]["minimo"]
        solo = a_escala(caso, 0)
        sin_proyecto = mira_caja(solo, escenario(solo, "", medio["retraso"], 0))
        if not sin_proyecto["aguanta"]:
            avisa("caja_ya_corta", {"minima": sin_proyecto["minima"], "minimo": minimo, "mes": sin_proyecto["mes_corta"]})
        if v["veredicto"] == "aguanta":
            sobra = min(medio["caja"]["sobra"], peor["caja"]["sobra"])
            if sobra < (0.10 * minimo if minimo > 0 else 0.05 * p["costo"]):
                avisa("margen_corto", {"minima": minimo + sobra, "minimo": minimo})
        if c is not None:
            if falta_para_la_mensualidad(caso) > 0:
                avisa("no_se_paga_solo", {"monto": falta_para_la_mensualidad(caso)})
            if c["numero_pagos"] is not None:
                queda = saldo_final(c, p["meses"])
                if queda > 0.01 * c["monto"]:
                    avisa("pago_no_liquida", {"pago": c["pago_al_mes"], "n": c["numero_pagos"], "saldo": queda})
            n = medio["abre"] - c["primer_pago"] + 1
            if c["numero_pagos"] is not None:
                n = min(n, c["numero_pagos"])
            if n > 0:
                avisa("pagas_antes_de_abrir", {"mensualidades": n, "monto": n * c["pago_al_mes"], "abre": medio["abre"]})
            if c["monto"] > p["costo"] + CASI:
                avisa("credito_mayor", {"monto": c["monto"], "costo": p["costo"]})
    if h["n"] < 3:
        avisa("pocos_proyectos", {"proyectos": h["n"]})
    if h["mayor_costo"] is not None and p["costo"] > MUCHO_MAS_GRANDE * h["mayor_costo"] + CASI:
        avisa("mucho_mas_grande", {"costo": p["costo"], "mayor": h["mayor_costo"]})
    if h["ampliacion_pct"] > 0:
        avisa("ampliacion_separada", {"pct": h["ampliacion_pct"], "costo": v["escenarios"]["promedio"]["costo"] + p["costo"] * h["ampliacion_pct"] / 100})
    return r


# ---------- la cuenta completa

def decide(caso):
    """Todo de una vez. Si algo falta, «errores» lo dice y lo demás va en None."""
    errores = revisa(caso)
    if len(errores) > 0:
        return {"errores": errores, "historia": None, "veredicto": None, "escenarios": None, "cada_uno": None, "aguantan": None, "cambios": None, "supuestos": [], "avisos": []}
    lleno = completa(caso)
    x = lleno["caso"]
    h = historia(x)
    v = evalua(x, h)
    supuestos = supuestos_de_la_historia(x, h)
    cambios = None
    if x["caja"] is not None:
        supuestos = supuestos + supuestos_de_la_caja(x, v["escenarios"]["promedio"], v["escenarios"]["peor"])
        cambios = que_cambiar(x, h, v)
    return {"errores": [], "historia": h, "veredicto": v["veredicto"], "escenarios": v["escenarios"], "cada_uno": v["cada_uno"], "aguantan": v["aguantan"], "cambios": cambios, "supuestos": supuestos + lleno["supuestos"], "avisos": avisos(x, h, v)}


# ---------- con palabras

DINERO = ["monto", "pago", "minima", "minimo", "costo", "saldo", "mayor", "promedio", "peor"]
MESES = ["meses", "plan_promedio"]


def con_comas(x, d):
    return f"{redondea(x, d):,.{d}f}"          # en JavaScript: redondea(x, d).toLocaleString("en-US", {minimumFractionDigits: d, maximumFractionDigits: d})


def cifra(x, costo, contra):
    """El número como se enseña, sin signo de pesos. «contra» es el mínimo con el que se compara, o None:
    si al redondear parecieran iguales y no lo son, lleva un decimal más. Los ceros al final se quitan."""
    d = decimales(costo)
    if d == 0 and abs(x) < 10 and abs(x - redondea(x, 0)) >= 0.05:
        d = 1
    if contra is not None and abs(x - contra) > CASI:
        while d < 4 and redondea(x, d) == redondea(contra, d):
            d = d + 1
    while d > 0 and redondea(x, d) == redondea(x, d - 1):
        d = d - 1
    return con_comas(abs(x), d)


def dinero(x, caso, idioma, contra):
    """El monto completo: «$18 millones», «−$3 millones», «$18 million»."""
    texto = cifra(x, caso["proyecto"]["costo"], contra)
    unidad = FRASES[idioma]["unidades"][o(caso.get("unidad"), "millones")]
    if texto == "0":
        return "$0"
    return ("−" if x < 0 else "") + "$" + texto + (unidad["uno"] if texto == "1" else unidad["varios"])


def cuantos(x, que, idioma):
    """«1 mes», «5 meses», «3 mensualidades»."""
    d = 0 if abs(x - redondea(x, 0)) < 0.05 else 1
    texto = con_comas(x, d)
    return texto + " " + FRASES[idioma]["cuantos"][que]["uno" if texto == "1" else "varios"]


def dice(grupo, clave, datos, caso, idioma):
    """La frase de FRASES con sus datos puestos. Con un solo proyecto anterior no hay promedio ni peor caso: si esa frase tiene versión en «uno», se usa esa."""
    frase = FRASES[idioma][grupo][clave]
    uno = FRASES[idioma]["uno"].get(grupo)
    if len(o(caso.get("anteriores"), [])) == 1 and uno is not None and uno.get(clave) is not None:
        frase = uno[clave]
    for k in datos:
        x = datos[k]
        if k in DINERO:
            texto = dinero(x, caso, idioma, datos.get("minimo") if k == "minima" or k == "promedio" or k == "peor" else None)
        elif k in MESES:
            texto = cuantos(x, "meses", idioma)
        elif k == "proyectos" or k == "mensualidades":
            texto = cuantos(x, k, idioma)
        elif k == "pct":
            texto = con_comas(x, 0 if abs(x) >= 1 or x == 0 else 1) + "%"
        else:
            texto = str(x)
        frase = frase.replace("{" + k + "}", texto)
    return frase[0].upper() + frase[1:]


def junta_nombres(lista, idioma):
    """«A», «A y B», «A, B y C»."""
    nombres = []
    for x in lista:
        nombres.append(con_nombre(x, FRASES[idioma]["sin_nombre"]))
    if len(nombres) == 1:
        return nombres[0]
    return ", ".join(nombres[:-1]) + FRASES[idioma]["y"] + nombres[-1]


def renglones(caso, cuenta, idioma):
    """La cuenta lista para enseñarse: nombre, monto y cifra con signo. Lleva un decimal más que los resultados para que se vea que suma."""
    d = 0 if caso["proyecto"]["costo"] >= 1000 else decimales(caso["proyecto"]["costo"]) + 1
    r = []
    for x in cuenta:
        nombre = dice("cuenta", x["clave"], x, caso, idioma)
        if x["clave"] == "salida":
            nombre = con_nombre(x["nombre"], nombre)
        signo = "−" if x["monto"] < 0 else ""
        if x["monto"] > 0 and x["clave"] != "hoy" and x["clave"] != "queda":
            signo = "+"
        r.append({"texto": nombre, "monto": x["monto"], "cifra": signo + "$" + con_comas(abs(x["monto"]), d)})
    return r


def textos(caso, r, idioma):
    """El resultado dicho con palabras. Regresa listas de frases; la app decide cuáles enseña y dónde."""
    t = {"errores": [], "veredicto": None, "cuenta": [], "cambios": {}, "supuestos": [], "supuestos_cambios": [], "avisos": [], "avisos_etapa": []}
    for x in r["errores"]:
        campo = x["datos"]["campo"]
        if x["clave"] == "formato":
            t["errores"].append(dice("errores", "formato", x["datos"], {}, idioma))
            continue
        partes = campo.split(".")
        # «anteriores.2.costo_plan» se busca como «anteriores.costo_plan» y se le agrega el número de renglón.
        corto = campo
        renglon = ""
        if len(partes) == 3:
            corto = partes[0] + "." + partes[2]
            renglon = " (" + partes[1] + ")"
        elif x["clave"] == "anterior_sin_datos":
            corto = "anteriores"
        datos = copia(x["datos"])
        datos["campo"] = FRASES[idioma]["campos"][corto] + renglon
        t["errores"].append(dice("errores", x["clave"], datos, caso, idioma))
    if r["veredicto"] is None:
        return t

    medio = r["escenarios"]["promedio"]
    peor = r["escenarios"]["peor"]
    datos = {"abre": medio["abre"], "costo": medio["costo"], "abre_peor": peor["abre"], "peor": peor["costo"]}
    if medio["caja"] is not None:
        minimo = o(caso["caja"].get("minimo"), 0)
        cual = {"aguanta": peor, "aguanta_el_promedio": peor, "no_aguanta": medio, "no_aguanta_ni_en_plan": r["escenarios"]["plan"]}[r["veredicto"]]
        datos = {"minima": cual["caja"]["minima"], "minimo": minimo, "mes": cual["caja"]["mes_minima"], "abre": medio["abre"], "promedio": medio["caja"]["minima"]}
        t["cuenta"] = renglones(caso, medio["caja"]["cuenta"], idioma)
    clave = r["veredicto"]
    if clave == "no_aguanta" and datos["mes"] == datos["abre"]:
        clave = "no_aguanta_mismo_mes"  # para no decir el mismo mes dos veces
    t["veredicto"] = dice("veredicto", clave, datos, caso, idioma)

    k = r["cambios"]
    if k is not None:
        topes = k["monto_maximo"]
        if topes["promedio"] == 0 or topes["peor"] == 0:
            t["cambios"]["monto_maximo"] = dice("cambios", "monto_cero", {}, caso, idioma)
        elif topes["promedio"] is not None and topes["peor"] is not None:
            d = decimales(caso["proyecto"]["costo"])
            t["cambios"]["monto_maximo"] = dice("cambios", "monto_maximo", {"promedio": hacia_abajo(topes["promedio"], d), "peor": hacia_abajo(topes["peor"], d)}, caso, idioma)
        for cambio in ["posponer", "primer_pago", "juntos"]:
            x = k[cambio]
            if x is not None:
                datos = {"minima": x["caja_promedio"], "minimo": minimo, "peor": x["caja_peor"]}
                if cambio != "primer_pago":
                    datos["nombre"] = junta_nombres(k["posponer"]["nombres"], idioma)
                if cambio != "posponer":
                    datos["meses"] = x["meses"]
                    datos["primer_pago"] = x["primer_pago"]
                t["cambios"][cambio] = dice("cambios", cambio + ("_alcanza" if ORDEN[x["veredicto"]] >= 2 else "_no_alcanza"), datos, caso, idioma)
        e = k["etapa"]
        if e is not None:
            aguanta = ORDEN[e["veredicto"]] >= 2
            datos = {"costo": e["costo"], "minima": e["escenarios"]["promedio"]["caja"]["minima"], "minimo": minimo, "peor": e["escenarios"]["peor"]["caja"]["minima"]}
            t["cambios"]["etapa"] = dice("cambios", "etapa_" + (e["veredicto"] if aguanta else "no_aguanta"), datos, caso, idioma)
            ya = []
            for x in r["avisos"]:
                ya.append(x["clave"])
            for x in e["avisos"]:
                if x["clave"] not in ya:
                    t["avisos_etapa"].append(dice("avisos", x["clave"], x["datos"], caso, idioma))
        for x in k["supuestos"]:
            t["supuestos_cambios"].append(dice("supuestos", x["clave"], x["datos"], caso, idioma))
    for x in r["supuestos"]:
        t["supuestos"].append(dice("supuestos", x["clave"], x["datos"], caso, idioma))
    for x in r["avisos"]:
        t["avisos"].append(dice("avisos", x["clave"], x["datos"], caso, idioma))
    return t


# ---------- el ejemplo y la línea de comandos

def ejemplo(idioma):
    """La distribuidora de la página, con las cifras de su archivo."""
    en = idioma == "en"
    return {
        "idioma": idioma,
        "unidad": "millones",
        "anteriores": [
            {"nombre": "León", "meses_plan": 10, "meses_real": 14, "costo_plan": 60, "costo_real": 67},
            {"nombre": "Puebla", "meses_plan": 12, "meses_real": 17, "costo_plan": 95, "costo_real": 112},
            {"nombre": "Mérida", "meses_plan": 9, "meses_real": 16, "costo_plan": 70, "costo_real": 88},
            {"nombre": "Toluca", "meses_plan": 12, "meses_real": 16, "costo_plan": 120, "costo_real": 138},
            {"nombre": "Tijuana", "meses_plan": 14, "meses_real": 19, "costo_plan": 130, "costo_real": 156},
        ],
        "proyecto": {"nombre": "Distribution center" if en else "Centro de distribución", "meses": 12, "costo": 180, "deja_al_mes": 6},
        "caja": {"hoy": 92, "minimo": 40, "operacion_al_mes": 1},
        "credito": {"monto": 150, "comision_pct": 1, "primer_pago": 15, "pago_al_mes": 5, "numero_pagos": 48, "pago_en_gracia": 0, "entrega": "al_firmar"},
        "salidas": [{"nombre": "February dividend" if en else "Dividendo de febrero", "monto": 18, "mes": 2, "se_puede_posponer": True}],
        "etapa": {"nombre": "First stage" if en else "Primera etapa", "costo": 100, "meses": 12, "deja_al_mes": 4, "credito": {"monto": 90, "pago_al_mes": 3}},
    }


def sin_series(x):
    """Quita la caja de cada mes, que es larga, para leer el resultado."""
    if isinstance(x, dict):
        return {k: sin_series(v) for k, v in x.items() if k != "serie"}
    if isinstance(x, list):
        return [sin_series(v) for v in x]
    return round(x, 4) if isinstance(x, float) else x


def _lee_json(ruta):
    """Abre un JSON aunque PowerShell o el Bloc de notas lo hayan guardado con otra codificación."""
    with open(ruta, "rb") as f:
        b = f.read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return json.loads(b.decode("utf-16"))
    try:
        return json.loads(b.decode("utf-8-sig"))
    except UnicodeDecodeError:
        return json.loads(b.decode("cp1252"))


def main(args):
    idioma = "en" if "--en" in args else None
    archivos = [a for a in args if not a.startswith("--")]
    if "--ejemplo" in args:
        print(json.dumps(ejemplo(idioma or "es"), ensure_ascii=False, indent=1))
        return 0
    if len(archivos) != 1:
        print(__doc__)
        return 2
    caso = _lee_json(archivos[0])
    r = decide(caso)
    t = textos(caso, r, idioma or caso.get("idioma") or "es")
    print(json.dumps({"textos": t, "resultado": r if "--serie" in args else sin_series(r)}, ensure_ascii=False, indent=1))
    return 1 if r["errores"] else 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
