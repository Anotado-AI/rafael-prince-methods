"""La cuenta de «Valuar una empresa». La usan la app (motor.js, que da lo mismo) y la guía para IA.
Recibe un caso.json y contesta cuánto vale la empresa como está, mejor operada y para quien la compra, y qué tiene que pasar para que el precio convenga.

    efectivo de un año = EBITDA − impuestos − inversión − lo que sube el dinero detenido
    como está          = el efectivo de 25 años y de los que siguen, traído a hoy
    mejor operada      = como está + cada mejora − lo que cuesta hacerla
    precio máximo      = mejor operada + lo que ahorra unirla con otra − lo que cuesta unirlas − los clientes que se van

Son valores de la operación completa, antes de pagar la deuda. Todo va en pesos de cada año, con su inflación, y la tasa también.

    python3 motor.py caso.json            imprime {"textos", "resultado"}; con --en, los textos en inglés
    python3 motor.py --ejemplo cafe       da el caso de un ejemplo: cafe, autos, internet, cines o software

No usa librerías. Necesita junto datos.py (tasas y reglas), frases.py (los textos) y ejemplos.py. El formato del caso está en la hoja «caso» de las referencias de la guía.
Por dentro todo va en millones de pesos y en fracciones; al entrar y al salir se pasa a la unidad del caso."""
import base64
import json
import math
import sys

from datos import DATOS
from ejemplos import EJEMPLOS
from frases import FRASES

FORMATO = "valuar-una-empresa/1"
CASI = 1e-9
MUCHO = 1000000                                                   # las ventas más grandes que acepta, en millones
ANOS = DATOS["cuenta"]["anos"]
ISR = DATOS["impuestos"]["isr_pct"] / 100
INFLA = DATOS["cuenta"]["inflacion_pct"] / 100
UNIDADES = {"millones": 1, "miles": 1000, "pesos": 1000000}      # cuántas hay en un millón de pesos
CURVA = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20]                  # años en los que se prueba perder la ventaja
TOLERA = {"no": 0, "en_parte": 0.5, "si": 1}                      # qué parte de una mejora ya venía en el plan


# ---------- números

def o(x, si_falta):
    return si_falta if x is None else x


def redondea(x, d):
    """Al más cercano, y el medio hacia arriba, como Math.round. round() de Python hace otra cosa con el medio."""
    p = 10 ** d
    return math.floor(x * p + 0.5 + CASI) / p


def al_grano(x, grano):
    """Redondea a enteros, a décimos o a centésimos de millón, según el tamaño de la empresa."""
    return redondea(math.floor(x / grano + 0.5) * grano, 2)


def el_grano(valor, ventas):
    """Enteros desde $100 millones, un decimal desde $10 y dos abajo. Se decide con «como está»; si vale menos de la décima parte de lo que vende, con eso."""
    x = max(abs(valor), ventas / 10)
    return 1 if x >= 100 else 0.1 if x >= 10 else 0.01


def potencia(x, n):
    """x a la n, con n entero de cero en adelante, a puras multiplicaciones: así da el mismo número en Python y en JavaScript."""
    r = 1.0
    for _ in range(n):
        r = r * x
    return r


def es_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and -1e300 < x < 1e300


def copia(x):
    return json.loads(json.dumps(x))


# ---------- lo que se recibe

BLOQUES = ["empresa", "negocio", "efectivo", "valor", "precio", "comprador", "socio"]
LISTAS = ["mejoras"]
# ruta, mínimo, máximo; «v» quiere decir que el tope es ese número de veces las ventas
NUMEROS = [
    ["negocio.ventas", 0, None], ["negocio.crece_cantidad_pct", -50, 200], ["negocio.crece_precio_pct", -20, 60], ["negocio.crece_despues_pct", -20, 100],
    ["negocio.mercado_crece_pct", -50, 200], ["negocio.cliente_mayor_pct", 0, 100], ["negocio.cliente_mayor_deja_pct", 0, 100],
    ["negocio.se_va_con_el_dueno_pct", 0, 100], ["negocio.protege_ano", 0, 20],
    ["efectivo.utilidad_operacion", "-5v", "1v"], ["efectivo.depreciacion", 0, "1v"], ["efectivo.ebitda", "-5v", "1v"], ["efectivo.ebitda_en_10_anos_pct", -100, 95],
    ["efectivo.costos_fijos", 0, "6v"], ["efectivo.invierte_al_ano", 0, "3v"], ["efectivo.de_eso_para_crecer", 0, "3v"], ["efectivo.capital_de_trabajo", "-3v", "3v"],
    ["efectivo.por_cobrar", 0, "3v"], ["efectivo.inventario", 0, "3v"], ["efectivo.por_pagar", 0, "3v"], ["efectivo.anticipos", 0, "3v"], ["efectivo.otros_de_trabajo", "-3v", "3v"],
    ["valor.tasa_pct", 5, 60], ["valor.deuda", 0, None], ["valor.caja_libre", 0, None], ["valor.capital_al_cierre", "-3v", "3v"], ["valor.inmuebles_aparte", 0, None],
    ["valor.impuestos_y_gastos_de_la_venta", 0, None], ["valor.pasivos_laborales", 0, None], ["valor.perdidas_fiscales", 0, None], ["valor.perdidas_fiscales_anos", 0, 20],
    ["precio.monto", 0, None],
    ["comprador.costos_repetidos", 0, "6v"], ["comprador.ahorra_al_ano", 0, "6v"], ["comprador.cuesta_unir", 0, None], ["comprador.pierde_de_una_vez", 0, None],
    ["socio.pct", 0, 99], ["socio.dinero", 0, None],
]
DE_MEJORA = [["deja_al_ano", "-3v", "3v"], ["libera_de_una_vez", "-3v", "3v"], ["baja_inversion", "-3v", "3v"], ["sube_crecimiento_pct", -50, 100], ["en_anos", 1, 10],
             ["cuesta", 0, None], ["repone_cada_anos", 1, 50]]
TEXTOS = ["empresa.nombre", "empresa.que_hace", "comprador.quien"]
DE_SI_O_NO = ["precio.incluye_deuda", "comprador.activa", "valor.limite_deducciones"]
PALABRAS = [
    ["unidad", ["millones", "miles", "pesos"]], ["para", ["comprar", "vender", "socio"]], ["ejemplo", ["cafe", "autos", "internet", "cines", "software"]],
    ["empresa.sector", None], ["socio.entra_a", ["a_la_empresa", "al_dueno"]],
]


def lee(caso, ruta):
    """lee(caso, "negocio.ventas"): el dato, o None si no está."""
    x = caso
    for parte in ruta.split("."):
        if not isinstance(x, dict):
            return None
        x = x.get(parte)
    return x


def revisa(caso):
    """Lo que está mal en el caso: [{clave, datos: {campo, ...}}]. Un dato que no se sabe va en null y no es error, salvo las ventas y lo que deja."""
    errores = []

    def mal(clave, campo, mas):
        datos = {"campo": campo}
        datos.update(mas)
        errores.append({"clave": clave, "datos": datos})

    if not isinstance(caso, dict):
        mal("formato", "caso", {})
        return errores
    if o(caso.get("formato"), FORMATO) != FORMATO:
        mal("otro_formato", "formato", {})
        return errores
    for k in BLOQUES:
        if caso.get(k) is not None and not isinstance(caso[k], dict):
            mal("formato", k, {})
    for k in LISTAS:
        if caso.get(k) is not None and (not isinstance(caso[k], list) or not all(isinstance(x, dict) for x in caso[k])):
            mal("formato", k, {})
    if errores:
        return errores
    for k in ["ajustes", "obras"]:
        x = lee(caso, "efectivo." + k)
        if x is not None and (not isinstance(x, list) or not all(isinstance(y, dict) for y in x)):
            mal("formato", "efectivo." + k, {})
    x = lee(caso, "valor.multiplos")
    if x is not None and (not isinstance(x, list) or not all(isinstance(y, dict) for y in x)):
        mal("formato", "valor.multiplos", {})
    if o(caso.get("moneda"), "MXN") != "MXN":
        mal("otra_moneda", "moneda", {})
    if errores:
        return errores
    for ruta in TEXTOS:
        if lee(caso, ruta) is not None and not isinstance(lee(caso, ruta), str):
            mal("formato", ruta, {})
    for ruta in DE_SI_O_NO:
        if lee(caso, ruta) is not None and not isinstance(lee(caso, ruta), bool):
            mal("formato", ruta, {})
    for lista, ruta in [[caso.get("mejoras"), "mejoras."], [lee(caso, "valor.multiplos"), "valor.multiplos."]]:
        for i, x in enumerate(o(lista, [])):
            if x.get("que") is not None and not isinstance(x["que"], str):
                mal("formato", ruta + str(i + 1) + ".que", {})
            if x.get("activa") is not None and not isinstance(x["activa"], bool):
                mal("formato", ruta + str(i + 1) + ".activa", {})
    if errores:
        return errores
    for ruta, opciones in PALABRAS:
        x = lee(caso, ruta)
        if x is not None and x not in (opciones or list(DATOS["sectores"].keys())):
            mal("opcion", ruta, {})
            if ruta == "unidad":
                return errores

    ventas = lee(caso, "negocio.ventas")

    def numero(x, campo, minimo, maximo):
        if x is None:
            return
        if not es_numero(x):
            mal("no_es_numero", campo, {})
            return
        a = float(minimo[:-1]) * ventas if isinstance(minimo, str) else minimo
        b = float(maximo[:-1]) * ventas if isinstance(maximo, str) else maximo
        if x < a:
            mal("muy_chico", campo, {"limite": a})
        elif b is not None and x > b:
            if campo == "efectivo.ebitda":
                mal("ebitda_mayor", campo, {})
            else:
                mal("muy_grande", campo, {"limite": b})

    if ventas is None:
        mal("falta", "negocio.ventas", {})
        return errores
    if not es_numero(ventas) or ventas <= 0:
        mal("no_es_numero" if not es_numero(ventas) else "falta", "negocio.ventas", {})
        return errores
    if ventas > MUCHO * UNIDADES[o(caso.get("unidad"), "millones")]:        # casi siempre es la unidad equivocada
        mal("muy_grande", "negocio.ventas", {"limite": MUCHO * UNIDADES[o(caso.get("unidad"), "millones")]})
        return errores
    tasa = lee(caso, "valor.tasa_pct")
    en_fraccion = es_numero(tasa) and 0 < tasa < 1
    if en_fraccion:
        mal("tasa_en_puntos", "valor.tasa_pct", {})
    for ruta, a, b in NUMEROS:
        if not (ruta == "valor.tasa_pct" and en_fraccion):
            numero(lee(caso, ruta), ruta, a, b)
    ef = o(caso.get("efectivo"), {})
    if ef.get("ebitda") is None:
        if ef.get("utilidad_operacion") is None:
            mal("falta", "efectivo.ebitda", {})
        elif ef.get("depreciacion") is None:
            mal("falta", "efectivo.depreciacion", {})
        elif es_numero(ef["utilidad_operacion"]) and es_numero(ef["depreciacion"]) and ef["utilidad_operacion"] <= ventas and ef["depreciacion"] <= ventas:
            x = ef["utilidad_operacion"] + ef["depreciacion"]
            for y in o(ef.get("ajustes"), []):
                x = x + (y["suma"] if es_numero(y.get("suma")) else 0)
            if x > ventas or x < -5 * ventas:
                if x > ventas:
                    mal("ebitda_mayor", "efectivo.ebitda", {})
                else:
                    mal("muy_chico", "efectivo.ebitda", {"limite": -5 * ventas})
    for i, x in enumerate(o(ef.get("ajustes"), [])):
        if x.get("suma") is not None:
            numero(x["suma"], "efectivo.ajustes." + str(i + 1) + ".suma", "-3v", "3v")
    for i, x in enumerate(o(ef.get("obras"), [])):
        for k, a, b in [["ano", 1, ANOS], ["monto", 0, None]]:
            campo = "efectivo.obras." + str(i + 1) + "." + k
            if x.get(k) is None:
                mal("falta", campo, {})
            else:
                numero(x[k], campo, a, b)
    for i, x in enumerate(o(caso.get("mejoras"), [])):
        for k, a, b in DE_MEJORA:
            numero(x.get(k), "mejoras." + str(i + 1) + "." + k, a, b)
        if x.get("en_el_plan") is not None and x["en_el_plan"] not in list(TOLERA.keys()):
            mal("opcion", "mejoras." + str(i + 1) + ".en_el_plan", {})
    s = caso.get("socio")
    if caso.get("para") == "socio" and s is not None and s.get("pct") is None and s.get("dinero") is None:
        mal("falta", "socio.dinero", {})
    return errores


# ---------- la tasa

def puntos_por_tamano(ventas):
    """Entre un tamaño y otro va en línea recta sobre el logaritmo de las ventas (en millones)."""
    t = DATOS["tasa"]["tamano"]
    if ventas <= t[0][0]:
        return t[0][1] / 100
    for i in range(1, len(t)):
        if ventas <= t[i][0]:
            a, b = t[i - 1], t[i]
            q = (math.log10(ventas) - math.log10(a[0])) / (math.log10(b[0]) - math.log10(a[0]))
            return (a[1] + (b[1] - a[1]) * q) / 100
    return t[-1][1] / 100


def arma_tasa(sector, ventas, deuda_pct=None):
    """El costo de capital con el sector y el tamaño. ventas en millones. deuda_pct: la parte que pone el banco, si se sabe; cada ejemplo trae la de la página. Regresa cada renglón, para enseñar la suma."""
    d, s = DATOS["tasa"], DATOS["sectores"][sector]
    peso = 0 if s.get("sin_deuda") else o(deuda_pct, d["peso_deuda_pct"]) / 100
    beta = s["beta"] * (1 + (1 - ISR) * peso / (1 - peso))
    bono, riesgo, tamano = d["bono_pct"] / 100, beta * d["prima_pct"] / 100, puntos_por_tamano(ventas)
    socios, deuda = bono + riesgo + tamano, d["deuda_pct"] / 100 * (1 - ISR)
    exacta, paso = (1 - peso) * socios + peso * deuda, d["redondeo_pct"] / 100
    return {"bono": bono, "beta": beta, "riesgo": riesgo, "tamano": tamano, "socios": socios, "deuda_antes": d["deuda_pct"] / 100, "deuda": deuda, "peso_deuda": peso,
            "exacta": exacta, "total": redondea(math.floor(exacta / paso + 0.5 + CASI) * paso, 6)}


# ---------- de caso.json a lo que usa la cuenta

def lee_enteros(texto):
    """Los futuros de un ejemplo: enteros de 16 bits (× 20,000) en base64."""
    b = base64.b64decode(texto)
    r = []
    for i in range(0, len(b), 2):
        x = b[i] + 256 * b[i + 1]
        r.append((x - 65536 if x >= 32768 else x) / 20000)
    return r


FUTUROS = {}


def futuros_de(clave):
    """Lo que hace distinto cada futuro del ejemplo: golpes a la venta, al nivel de venta del año, al margen, a la inversión y al dinero detenido. Se lee una sola vez."""
    if clave not in FUTUROS:
        e = EJEMPLOS[clave]["futuros"]
        n = len(e["pesos"])
        r = {"n": n, "pesos": e["pesos"]}
        for k in ["venta", "nivel", "margen", "inversion", "detenido"]:
            r[k] = [0] * (n * ANOS) if e[k] is None else lee_enteros(e[k])
        FUTUROS[clave] = r
    return FUTUROS[clave]


UN_FUTURO = {"n": 1, "pesos": [1], "venta": [0] * ANOS, "nivel": [0] * ANOS, "margen": [0] * ANOS, "inversion": [0] * ANOS, "detenido": [0] * ANOS}


def crece_despues(pedido, cantidad, tasa):
    """Lo que crece para siempre después del año diez, en fracción, y su tope. Ninguna empresa crece más que la economía para siempre,
    y muy cerca de la tasa el valor se dispara. Si la cantidad cae, a la larga crece menos que la inflación."""
    k = DATOS["cuenta"]
    if pedido is None:
        x = k["crece_despues_pct"] if cantidad >= 0 else min(k["crece_despues_si_cae_pct"], k["crece_despues_pct"] + cantidad / 2)
    else:
        x = pedido
    tope = min(k["techo_largo_pct"], 100 * tasa - k["separa_de_la_tasa_pct"])
    return {"largo": min(x, tope) / 100, "pedido": x / 100, "tope": tope / 100}


def igual_al_ejemplo(caso):
    """Si el negocio y el efectivo del caso son los del ejemplo, sin cambios. Entonces «como está» y sus pruebas son las que publica la página."""
    if caso.get("ejemplo") is None:
        return False
    e = EJEMPLOS[caso["ejemplo"]]["caso"]
    if o(caso.get("unidad"), "millones") != "millones":
        return False
    for b in ["negocio", "efectivo"]:
        for k in e[b]:
            if es_numero(e[b][k]) and lee(caso, b + "." + k) != e[b][k]:
                return False
    if len(o(lee(caso, "efectivo.obras"), [])) > 0 or lee(caso, "efectivo.ebitda") is not None or lee(caso, "empresa.sector") != e["empresa"]["sector"]:
        return False
    return lee(caso, "valor.tasa_pct") is None and o(lee(caso, "valor.perdidas_fiscales"), 0) == 0


def prepara(caso):
    """De caso.json a la ficha que usa la cuenta: montos en millones, porcentajes en fracción, y la lista de lo que hubo que suponer."""
    q, S, K = UNIDADES[o(caso.get("unidad"), "millones")], DATOS["si_falta"], DATOS["cuenta"]
    N, E, V = o(caso.get("negocio"), {}), o(caso.get("efectivo"), {}), o(caso.get("valor"), {})
    B, P = o(caso.get("comprador"), {}), o(caso.get("precio"), {})
    supuestos = []

    def monto(bloque, k):
        return None if bloque.get(k) is None else bloque[k] / q

    def supone(clave, valor):
        supuestos.append({"clave": clave, "valor": valor})
        return valor

    ventas = N["ventas"] / q
    sector = o(o(caso.get("empresa"), {}).get("sector"), "otro")
    ej = None if caso.get("ejemplo") is None else EJEMPLOS[caso["ejemplo"]]

    # lo que deja
    dep = monto(E, "depreciacion")
    ebitda = monto(E, "ebitda")
    if ebitda is None:
        ebitda = monto(E, "utilidad_operacion") + dep
        for a in o(E.get("ajustes"), []):
            ebitda = ebitda + o(a.get("suma"), 0) / q
    elif E.get("ajustes") is None:
        supone("ebitda_ya_corregido", ebitda)

    # crecimiento
    cantidad, precio = N.get("crece_cantidad_pct"), N.get("crece_precio_pct")
    if cantidad is None:
        cantidad = supone("crece_cantidad_pct", S["crece_cantidad_pct"])
    if precio is None:
        precio = supone("crece_precio_pct", S["crece_precio_pct"])
    g0 = (cantidad + precio) / 100

    # máquinas y locales
    inv = monto(E, "invierte_al_ano")
    paga_crecer = 0                       # si la inversión se supuso, crecer en cantidad paga máquinas aparte
    if inv is None:
        inv = supone("invierte_al_ano", dep if dep is not None else S["invierte_entre_ventas"] * ventas)
        paga_crecer = max(0, cantidad / 100)
    if dep is None:
        dep = supone("depreciacion", inv)

    # dinero detenido
    ct = monto(E, "capital_de_trabajo")
    if ct is None:
        partes = [monto(E, "por_cobrar"), monto(E, "inventario"), monto(E, "otros_de_trabajo"), monto(E, "por_pagar"), monto(E, "anticipos")]
        if any(x is not None for x in partes):
            ct = o(partes[0], 0) + o(partes[1], 0) + o(partes[2], 0) - o(partes[3], 0) - o(partes[4], 0)
        else:
            ct = supone("capital_de_trabajo", S["dias_de_ventas"] / 365 * ventas)

    fijos = monto(E, "costos_fijos")
    if fijos is None:
        fijos = supone("costos_fijos", S["fijos_entre_costos"] * (ventas - ebitda))
    if ej is None and o(N.get("cliente_mayor_pct"), 0) >= 5 and N.get("cliente_mayor_deja_pct") is None:
        supone("cliente_mayor_deja", (ebitda + fijos) / ventas)      # si nadie dice cuánto deja, se toma el promedio de la empresa antes de costos fijos
    m0 = ebitda / ventas
    m10 = m0
    if E.get("ebitda_en_10_anos_pct") is not None:
        m10 = E["ebitda_en_10_anos_pct"] / 100
    else:
        supone("margen_igual", m0)

    # la tasa
    renglones = arma_tasa(sector, ventas, None if ej is None or sector != ej["caso"]["empresa"]["sector"] else ej["tecnico"]["deuda_pct"])
    if V.get("tasa_pct") is not None:
        r = V["tasa_pct"] / 100
    else:
        r = supone("tasa_pct", renglones["total"])
    largo = crece_despues(N.get("crece_despues_pct"), cantidad, r)
    if N.get("crece_despues_pct") is None:
        supone("crece_despues_pct", largo["largo"])

    para_crecer = monto(E, "de_eso_para_crecer")
    nueva = para_crecer / ventas / g0 if o(para_crecer, 0) > 0 and g0 > 0 else S["anos_de_inversion_por_venta_nueva"] * inv / ventas
    con_tope = V.get("limite_deducciones")
    if con_tope is None:
        con_tope = not DATOS["sectores"][sector].get("sin_tope_fiscal")
    f = {"m0": m0, "m10": m10, "dep": dep / ventas, "dep_largo": inv / ventas, "inv": inv / ventas, "ct": ct / ventas, "g0": g0, "largo": largo["largo"], "r": r, "fijo": fijos / ventas,
         "nueva": nueva, "paga_crecer": paga_crecer, "inv_fija": S["inversion_fija"], "llega": K["precio_llega"], "imp_min": 0, "con_tope": con_tope, "guarda_perdidas": True}

    mejoras = []
    for i, x in enumerate(o(caso.get("mejoras"), [])):
        parte = 1 - TOLERA[o(x.get("en_el_plan"), "no")]
        n = x.get("repone_cada_anos")
        q_n = 0 if n is None else potencia((1 + INFLA) / (1 + r), int(n))
        mejoras.append({"lugar": i, "que": o(x.get("que"), ""), "activa": o(x.get("activa"), True), "parte": parte, "deja": parte * o(monto(x, "deja_al_ano"), 0) / ventas, "en_anos": o(x.get("en_anos"), 3),
                        "libera": parte * o(monto(x, "libera_de_una_vez"), 0) / ventas, "baja_inversion": parte * o(monto(x, "baja_inversion"), 0) / ventas,
                        "sube_crecimiento": parte * o(x.get("sube_crecimiento_pct"), 0) / 100, "cuesta": parte * o(monto(x, "cuesta"), 0), "repone": None if n is None else int(n), "veces": 1 + q_n / (1 - q_n) if q_n < 1 else 1})

    # quien compra
    hay = len(B) > 0 and o(B.get("activa"), True) and caso.get("para") != "socio"
    ahorra = monto(B, "ahorra_al_ano") if hay else 0
    if ahorra is None:
        repetidos = monto(B, "costos_repetidos")
        ahorra = 0 if repetidos is None else supone("ahorra_al_ano", S["ahorro_entre_costos_repetidos"] * repetidos)
    unir = monto(B, "cuesta_unir") if hay else 0
    if unir is None:
        unir = supone("cuesta_unir", S["anos_de_ahorro_para_unir"] * ahorra) if ahorra > 0 else 0
    pierde = monto(B, "pierde_de_una_vez") if hay else 0
    if pierde is None:
        pierde = supone("pierde_de_una_vez", max(0, S["clientes_que_se_van"] * ventas * (m0 + fijos / ventas) * S["anos_del_cliente"] * (1 - ISR))) if ahorra > 0 else 0

    perdidas = o(monto(V, "perdidas_fiscales"), 0)
    anos_perdidas = V.get("perdidas_fiscales_anos")
    if perdidas > 0 and anos_perdidas is None:
        anos_perdidas = supone("perdidas_fiscales_anos", S["anos_de_perdidas"])
    deuda = o(monto(V, "deuda"), 0) - o(monto(V, "caja_libre"), 0)
    piden = monto(P, "monto")
    if piden is not None and not o(P.get("incluye_deuda"), True):
        piden = piden + deuda

    c = {"ventas": ventas, "f": f, "futuros": UN_FUTURO, "obras": [{"ano": x["ano"], "monto": x["monto"] / q} for x in o(E.get("obras"), [])], "mejoras": mejoras,
         "comprador": {"hay": hay, "ahorra": ahorra, "unir": unir, "pierde": pierde}, "piden": piden, "deuda": deuda, "perdidas": perdidas, "anos_perdidas": o(anos_perdidas, 0), "sector": sector, "tasa": renglones,
         "tasa_propia": V.get("tasa_pct") is not None, "largo": largo, "cantidad": cantidad / 100, "precio": precio / 100, "mayor": o(N.get("cliente_mayor_pct"), 0) / 100,
         "mayor_deja": None if N.get("cliente_mayor_deja_pct") is None else N["cliente_mayor_deja_pct"] / 100, "dueno": o(N.get("se_va_con_el_dueno_pct"), 0) / 100,
         "protege": {"cantidad": -0.10, "en": 3, "cada_ano": None, "precio": None, "deja": None}, "protege_ano": o(N.get("protege_ano"), 5), "conecta": None, "separa_precio": True, "ya_trae_anos_malos": False,
         "ejemplo": caso.get("ejemplo"), "sin_cambios": igual_al_ejemplo(caso), "supuestos": supuestos, "ebitda": ebitda, "dep": dep, "inv": inv, "ct": ct, "fijos": fijos}
    if ej is not None:                    # el ejemplo trae sus 200 futuros y lo que la página sabe de ese negocio y no se le pregunta a nadie
        t = ej["tecnico"]
        for k in ["dep_largo", "imp_min", "nueva", "inv_fija", "llega"]:
            f[k] = t[k]
        f["con_tope"] = False
        f["guarda_perdidas"] = False
        c["futuros"] = futuros_de(caso["ejemplo"])
        for k in ["protege", "conecta", "separa_precio", "ya_trae_anos_malos"]:
            c[k] = t[k]
    return c


# ---------- el valor

def rampa(desde, en, total):
    """Un cambio que empieza después del año «desde», se completa en «en» años y se queda. −0.10 deja el nivel 10% abajo."""
    r = []
    for t in range(1, ANOS + 1):
        r.append(1 + total * min(1, max(0, (t - desde) / en)))
    return r


def cada_ano(x, anos, desde):
    r = []
    for t in range(1, ANOS + 1):
        r.append(potencia(1 + x, min(anos, max(0, t - desde))))
    return r


def descuentos(r):
    """Lo que vale hoy un peso que llega a la mitad de cada año."""
    d, q = [], 1 / math.sqrt(1 + r)
    for _ in range(ANOS):
        d.append(q)
        q = q / (1 + r)
    return d


def flujo(c, p, serie):
    """Lo que vale hoy el efectivo de la operación, en millones y sin redondear. Es la única función que valúa; todo lo demás la llama con otros datos.
    p, lo que se cambia:
      margen          [[puntos, en cuántos años llega], ...]          detenido    cambio en el dinero detenido entre la venta; llega en dos años
      inversion       cambio en la inversión entre la venta           crece       cambio en el crecimiento
      crece_primero   otro crecimiento del primer año; si es mayor que el del plan, paga más máquinas
      tasa            otra tasa
      cantidad, precio   nivel de clientes y de precio contra el plan, año por año. Si se va un cliente se pierde lo que dejaba («deja», o el EBITDA más los costos fijos)
                      y de los costos fijos se recorta la mitad en cinco años a partir de «desde». Una baja de precio pega casi completa al EBITDA.
      ajusta, nueva   otra parte de los costos fijos que se recorta; otra inversión por cada peso de venta nueva
    serie: una lista vacía, si se quiere el efectivo de cada año (promedio de los futuros); o None."""
    f, K, I, z = c["f"], DATOS["cuenta"], DATOS["impuestos"], c["futuros"]
    r, L = o(p.get("tasa"), f["r"]), f["largo"]
    n, pesos = z["n"], z["pesos"]
    cantidad, precio = p.get("cantidad"), p.get("precio")
    detenido, inversion, crece = o(p.get("detenido"), 0), o(p.get("inversion"), 0), o(p.get("crece"), 0)
    margen, cobra_crecer = o(p.get("margen"), []), p.get("crece_primero") is not None
    g1 = f["g0"] if p.get("crece_primero") is None else p["crece_primero"]
    ajusta, desde, nueva = o(p.get("ajusta"), K["fijos_que_se_ajustan"]), o(p.get("desde"), 0), o(p.get("nueva"), f["nueva"])
    d = descuentos(r)

    # lo que no cambia de un futuro a otro, año por año
    G, M, W, Q, D, X, C, U = [], [], [], [], [], [], [], []
    for k in range(ANOS):
        w = min(1, k / 9)                                            # el crecimiento va en línea del primer año al de largo plazo en el año diez
        plan = f["g0"] * (1 - w) + L * w
        g = (g1 + crece) * (1 - w) + L * w
        m = f["m0"] + (f["m10"] - f["m0"]) * min(1, (k + 1) / 10)
        for x in margen:
            m = m + x[0] * min(1, (k + 1) / x[1])
        a = 1 if cantidad is None else cantidad[k]
        b = 1 if precio is None else precio[k]
        antes = 1 if cantidad is None or k == 0 else cantidad[k - 1]
        deja = m + f["fijo"] * (1 - ajusta * min(1, max(0, (k + 1 - desde) / K["anos_para_ajustar_fijos"]))) if p.get("deja") is None else p["deja"]
        maquinas = 1 + (a - 1) * (1 - f["inv_fija"])                 # la inversión solo baja en su parte que varía
        G.append(g)
        M.append(m + (a - 1) * deja + a * (b - 1) * f["llega"])
        W.append(maquinas)
        Q.append(a * b)
        D.append((f["dep"] if k < 10 else f["dep_largo"]) * maquinas)
        X.append(f["inv"] * maquinas + inversion + nueva * max(0, a - antes))
        C.append(a * b * (f["ct"] + detenido * min(1, (k + 1) / 2)))
        U.append((max(0, g - plan) if cobra_crecer else 0) + (max(0, f["paga_crecer"] + crece) * (1 - w) if f["paga_crecer"] > 0 else 0))   # crecer que se paga aparte
    if serie is not None:
        for k in range(ANOS):
            serie.append(0)

    m = f["m10"]
    for x in margen:
        m = m + x[0]
    k = ANOS - 1
    a, b = (1 if cantidad is None else cantidad[k]), (1 if precio is None else precio[k])
    deja = m + f["fijo"] * (1 - ajusta * min(1, max(0, (k + 1 - desde) / K["anos_para_ajustar_fijos"]))) if p.get("deja") is None else p["deja"]
    m_fin = m + (a - 1) * deja + a * (b - 1) * f["llega"]
    x_fin = f["inv"] * W[k] + inversion
    c_fin = (f["ct"] + detenido) * L / (1 + L)
    obras = 0
    for x in c["obras"]:
        obras = obras + x["monto"] * d[int(x["ano"]) - 1]

    total = 0
    for j in range(n):
        base, antes_ct, t, fila = c["ventas"], f["ct"] * c["ventas"], -obras, j * ANOS
        bolsa = [[c["anos_perdidas"], c["perdidas"]]] if c["perdidas"] > 0 else []      # pérdidas fiscales por restar: [último año, monto]
        for k in range(ANOS):
            antes = base
            base = base * (1 + G[k] + z["venta"][fila + k])
            v = base * max(0.4, 1 + z["nivel"][fila + k])
            ebitda, cobra = v * (M[k] + z["margen"][fila + k]), v * Q[k]
            gana = ebitda - v * D[k]
            if f["imp_min"] > 0:
                impuesto = max(ISR * max(0, gana), cobra * f["imp_min"])
            else:
                tope = f["con_tope"] and cobra > I["tope_desde_ventas"]
                if gana > 0:
                    grava = max(gana, (1 - I["tope_deducciones"]) * cobra) if tope else gana
                    impuesto = ISR * (grava - (resta_perdidas(bolsa, grava * I["tope_perdidas"] if tope else grava, k + 1) if len(bolsa) > 0 else 0))
                else:
                    impuesto = 0
                    if f["guarda_perdidas"] and gana < 0:
                        bolsa.append([k + 1 + (I["anos_perdidas_con_tope"] if tope else I["anos_perdidas"]), -gana])
                for x in bolsa:
                    x[1] = x[1] * (1 + INFLA)
            ct = v * C[k] * (1 + z["detenido"][fila + k])
            queda = ebitda - impuesto - v * (X[k] + z["inversion"][fila + k] * W[k]) - (ct - antes_ct) - U[k] * nueva * antes
            antes_ct = ct
            t = t + queda * d[k]
            if serie is not None:
                serie[k] = serie[k] + pesos[j] * queda
        v = base * (1 + L)
        gana = v * (m_fin - f["dep_largo"] * W[ANOS - 1])
        cobra = v * Q[ANOS - 1]
        if f["imp_min"] > 0:
            impuesto = max(ISR * max(0, gana), cobra * f["imp_min"])
        else:
            impuesto = ISR * (max(gana, (1 - I["tope_deducciones"]) * cobra) if f["con_tope"] and cobra > I["tope_desde_ventas"] else gana) if gana > 0 else 0
        fin = (v * m_fin - impuesto - v * x_fin - cobra * c_fin) / (r - L)
        total = total + pesos[j] * (t + fin * d[ANOS - 1])
    return total


def resta_perdidas(bolsa, cabe, ano):
    """Usa las pérdidas fiscales que todavía no vencen, de la más vieja a la más nueva, hasta «cabe». Regresa cuánto usó."""
    usa = 0
    for x in bolsa:
        if x[0] >= ano and x[1] > 0:
            q = min(x[1], cabe - usa)
            x[1] = x[1] - q
            usa = usa + q
    return usa


def vale_un_peso_al_ano(r, g, anos):
    """Lo que vale hoy un peso al año que entra en tres años y crece g: los primeros «anos», o para siempre si es None."""
    q, s, x = (1 + g) / (1 + r), 0, 1 / math.sqrt(1 + r)
    for i in range(3 if anos is None else anos):
        s = s + min(1, (i + 1) / 3) * x
        x = x * q
    return s if anos is not None else s + x / (1 - q)


def junta(p, q):
    r = {}
    for k in p:
        r[k] = p[k]
    for k in q:
        r[k] = q[k]
    return r


def con_mejoras(c, p, lista, logra):
    """Las palancas p más las mejoras de la lista, logradas en la parte «logra». Lo que cuestan se paga completo."""
    margen, detenido, inversion, crece, cuesta = [], 0, 0, 0, 0
    for x in lista:
        margen.append([logra * x["deja"], x["en_anos"]])
        detenido = detenido - logra * x["libera"]
        inversion = inversion - logra * x["baja_inversion"]
        crece = crece + logra * x["sube_crecimiento"]
        cuesta = cuesta + x["cuesta"] * x["veces"]
    return {"p": junta(p, {"margen": margen, "detenido": detenido, "inversion": inversion, "crece": crece}), "cuesta": cuesta}


def valores(c, prueba):
    """La escalera, ya redondeada: cada pieza se redondea y luego se suma, para que cuadre a la vista. prueba: lo que regresa palancas_de(), o None."""
    x = o(prueba, {"p": {}, "logra": 1, "anos_de_ahorro": None})
    hoy = flujo(c, x["p"], None)
    base = hoy if prueba is None else flujo(c, {}, None)
    grano = el_grano(base, c["ventas"])                              # con una prueba puesta se redondea igual que sin ella
    como = al_grano(hoy, grano) if prueba is None or x.get("ventaja") else redondea(al_grano(base, grano) + al_grano(hoy - base, grano), 2)      # así quita lo mismo aquí y en la lista de pruebas; la de la ventaja se publica como valor, no como cambio
    activas, suma, antes = [], [], como
    for m in c["mejoras"]:
        if m["activa"]:
            activas.append(m)
            y = con_mejoras(c, x["p"], activas, x["logra"])
            v = al_grano(flujo(c, y["p"], None) - y["cuesta"], grano)
            suma.append({"lugar": m["lugar"], "que": m["que"], "suma": redondea(v - antes, 2)})
            antes = v
        else:
            suma.append({"lugar": m["lugar"], "que": m["que"], "suma": None})
    k, r, L = c["comprador"], c["f"]["r"], c["f"]["largo"]
    neto = k["ahorra"] * (1 - ISR)
    gana, unir, pierde = al_grano(neto * vale_un_peso_al_ano(r, L, x["anos_de_ahorro"]), grano), al_grano(k["unir"], grano), al_grano(k["pierde"], grano)
    gana10 = al_grano(neto * vale_un_peso_al_ano(r, L, 10), grano)
    return {"grano": grano, "como_esta": como, "mejoras": suma, "mejor_operada": antes, "gana": gana, "unir": unir, "pierde": pierde, "sinergias": redondea(gana - unir - pierde, 2),
            "precio_maximo": redondea(antes + gana - unir - pierde, 2), "precio_maximo_si_el_ahorro_dura_10": redondea(antes + gana10 - unir - pierde, 2)}


# ---------- qué tiene que pasar para que el precio convenga

def busca(f, meta, a, b):
    """El punto entre a y b donde f, que va subiendo, llega a la meta; None si no llega ni en b, o si ya pasa de la meta en a."""
    fa, fb = f(a) - meta, f(b) - meta
    if fb < 0 or fa > 0:
        return None
    lado = 0
    for _ in range(80):
        if b - a < 1e-9 or fb - fa == 0:
            break
        x = b - fb * (b - a) / (fb - fa)
        fx = f(x) - meta
        if abs(fx) < 1e-7:
            return x
        if fx < 0:
            a, fa = x, fx
            if lado == -1:
                fb = fb / 2
            lado = -1
        else:
            b, fb = x, fx
            if lado == 1:
                fa = fa / 2
            lado = 1
    return b


def al_reves(c, piden):
    """La cuenta al revés: con ese precio, qué crecimiento del primer año o qué EBITDA de cada $100 tendría que haber, sin mejoras ni ahorro. Si la empresa ya vale el precio, hasta dónde pueden bajar."""
    g, m = c["f"]["g0"], c["f"]["m0"]
    crece = lambda x: flujo(c, {"crece_primero": x}, None)
    deja = lambda x: flujo(c, {"margen": [[x, 3]]}, None)
    sube = flujo(c, {}, None) < piden
    a = busca(crece, piden, g, max(0.40, g + 0.10)) if sube else busca(crece, piden, min(-0.40, g - 0.10), g)
    b = busca(deja, piden, 0, 0.30) if sube else busca(deja, piden, -0.30, 0)
    return {"sentido": "sube" if sube else "baja", "crecimiento_sin_mejoras": None if a is None else redondea(a, 4), "crecimiento_hoy": redondea(g, 4), "margen_sin_mejoras": None if b is None else redondea(m + b, 4), "margen_hoy": redondea(m, 4),
            "margen_en_10_sin_mejoras": None if b is None else redondea(c["f"]["m10"] + b, 4), "margen_en_10": redondea(c["f"]["m10"], 4)}


def rendimiento(c, piden):
    """Cuánto rinde al año el dinero de quien paga ese precio, en cada uno de los tres casos. Es la tasa con la que el valor sería igual al precio."""
    L, k = c["f"]["largo"], c["comprador"]
    activas = [m for m in c["mejoras"] if m["activa"]]

    def tasa(f):
        x = busca(lambda y: f(-y), piden, -1.0, -max(L + 0.005, 0.01))    # el valor sube cuando la tasa baja
        return None if x is None else redondea(-x, 4)

    def mejor(r):
        cuesta, con = 0, con_mejoras(c, {}, activas, 1)
        for m in activas:
            q = 0 if m["repone"] is None else potencia((1 + INFLA) / (1 + r), m["repone"])
            cuesta = cuesta + m["cuesta"] * (1 + q / (1 - q) if q < 1 else 1)
        return flujo(c, junta(con["p"], {"tasa": r}), None) - cuesta

    if piden <= 0:
        return None
    hoy = tasa(lambda r: flujo(c, {"tasa": r}, None))
    return {"como_esta": hoy, "mejor_operada": tasa(mejor) if len(activas) > 0 else hoy,
            "precio_maximo": tasa(lambda r: mejor(r) + k["ahorra"] * (1 - ISR) * vale_un_peso_al_ano(r, L, None) - k["unir"] - k["pierde"]) if k["hay"] and k["ahorra"] > 0 else None}


def condiciones(c, v, completo):
    """Dónde cae el precio en la escalera y qué hay que lograr. zona:
      como_esta   lo vale sin cambiar nada
      mejoras     hay que lograr «parte_de_mejoras»
      sinergias   todas las mejoras y además «parte_del_ahorro» para siempre, o el ahorro completo durante «anos_del_ahorro»: son dos caminos distintos
      sin_unir    unirlas quita valor: el precio alcanza solo si la deja operar aparte
      arriba      ni logrando todo"""
    P, k = c["piden"], c["comprador"]
    if P is None:
        return None
    hoy, mejor, tope, resta = v["como_esta"], v["mejor_operada"], v["precio_maximo"], v["sinergias"] < 0
    cuesta = 0
    for m in c["mejoras"]:
        if m["activa"]:
            cuesta = cuesta + m["cuesta"] * m["veces"]
    if resta and tope < P <= max(hoy, mejor):
        zona = "sin_unir"
    elif P <= hoy:
        zona = "como_esta"
    elif P <= mejor:
        zona = "mejoras"
    elif P <= tope:
        zona = "sinergias"
    else:
        zona = "arriba"
    r = {"zona": zona, "piden": P, "queda": redondea(tope - P, 2), "parte_de_mejoras": None, "parte_del_ahorro": None, "anos_del_ahorro": None}
    if P <= hoy:
        r["parte_de_mejoras"] = 0
    elif mejor > hoy:                                                # las mejoras se pagan completas aunque salgan a medias, y si unirlas quita valor también hay que reponerlo
        falta = P - hoy + cuesta - (0 if zona == "sin_unir" else min(0, v["sinergias"]))
        r["parte_de_mejoras"] = redondea(min(1, max(0, falta / (mejor - hoy + cuesta))), 3)
    if zona == "sinergias" or (zona == "arriba" and v["gana"] > 0):
        r["parte_del_ahorro"] = redondea((P - mejor + v["unir"] + v["pierde"]) / v["gana"], 3)
        if zona == "sinergias":
            for a in range(1, 100):
                if mejor + k["ahorra"] * (1 - ISR) * vale_un_peso_al_ano(c["f"]["r"], c["f"]["largo"], a) - k["unir"] - k["pierde"] >= P:
                    r["anos_del_ahorro"] = a
                    break
    if completo:
        for k, x in al_reves(c, P).items():
            r[k] = x
        r["rendimiento"] = rendimiento(c, P)
    return r


def sin_las_que_restan(c, v, prueba):
    """Si hay mejoras que quitan valor, el precio máximo al que se llega sin ellas. lugar: cuál es, si es una sola."""
    malas = [m["lugar"] for m in v["mejoras"] if m["suma"] is not None and m["suma"] < 0]
    if len(malas) == 0:
        return None
    d = junta(c, {"mejoras": [m if m["lugar"] not in malas else junta(m, {"activa": False}) for m in c["mejoras"]]})
    w = valores(d, prueba)
    return {"lugar": malas[0] if len(malas) == 1 else None, "precio_maximo": max(w["mejor_operada"], w["precio_maximo"])}


# ---------- de qué depende

def palancas_de(c, clave, ano):
    """Una prueba, lista para dársela a valores(). None si no aplica o falta el dato."""
    r = {"p": {}, "logra": 1, "anos_de_ahorro": None}
    if clave == "ventaja":
        r["ventaja"] = True
        x, a = c["protege"], int(o(ano, c["protege_ano"]))
        r["p"] = {"cantidad": cada_ano(x["cada_ano"], x["en"], a) if x["cada_ano"] is not None else rampa(a, x["en"], x["cantidad"]), "desde": a, "deja": x["deja"], "precio": None if x["precio"] is None else rampa(a, 1, x["precio"])}
    elif clave == "se_va_el_cliente_mayor":
        if c["mayor"] < 0.05:
            return None
        r["p"] = {"cantidad": [1 - c["mayor"]] * ANOS, "deja": c["mayor_deja"]}
    elif clave == "se_va_el_dueno":
        if c["dueno"] <= 0:
            return None
        r["p"] = {"cantidad": [1 - c["dueno"]] * ANOS}
    elif clave == "un_ano_sin_subir_precios":
        if not c["separa_precio"] or c["precio"] <= 0:
            return None
        r["p"] = {"precio": cada_ano(1 / (1 + c["precio"]) - 1, 1, 0)}
    elif clave == "un_punto_menos_de_precio_diez_anos":
        g = c["precio"] if c["separa_precio"] else 0
        r["p"] = {"precio": cada_ano((0.99 + g) / (1 + g) - 1, 10, 0)}
    elif clave == "un_punto_menos_de_clientes_diez_anos":
        r["p"] = {"cantidad": cada_ano(-0.01, 10, 0), "nueva": c["conecta"]}
    elif clave == "ano_malo_cada_siete":
        if c["ya_trae_anos_malos"]:
            return None
        q = [1] * ANOS
        for k in [2, 9, 16, 23]:
            q[k] = 0.80
            q[k + 1] = 0.91
        r["p"] = {"cantidad": q, "ajusta": 0, "nueva": 0}
    elif clave == "mejoras_a_la_mitad":
        if not any(m["activa"] for m in c["mejoras"]):
            return None
        r["logra"] = 0.5
    elif clave == "ahorro_10":
        if c["comprador"]["ahorra"] <= 0:
            return None
        r["anos_de_ahorro"] = 10
    return r


PRUEBAS = ["se_va_el_cliente_mayor", "se_va_el_dueno", "ventaja", "un_ano_sin_subir_precios", "un_punto_menos_de_precio_diez_anos", "un_punto_menos_de_clientes_diez_anos", "ano_malo_cada_siete", "mejoras_a_la_mitad", "ahorro_10"]


def pruebas(c, v):
    """Cuánto quita cada cosa que puede salir mal, de la que más quita a la que menos. «cambia» es sobre como está, salvo mejoras_a_la_mitad (mejor operada) y ahorro_10 (precio máximo)."""
    r, g = [], v["grano"]
    hoy = flujo(c, {}, None)
    for clave in PRUEBAS:
        x = palancas_de(c, clave, None)
        if x is None:
            continue
        if clave == "mejoras_a_la_mitad":
            y = con_mejoras(c, {}, [m for m in c["mejoras"] if m["activa"]], 0.5)
            cambia = redondea(al_grano(flujo(c, y["p"], None) - y["cuesta"], g) - v["mejor_operada"], 2)
        elif clave == "ahorro_10":
            cambia = redondea(v["precio_maximo_si_el_ahorro_dura_10"] - v["precio_maximo"], 2)
        elif clave == "ventaja":
            cambia = redondea(al_grano(flujo(c, x["p"], None), g) - v["como_esta"], 2)
        else:
            cambia = al_grano(flujo(c, x["p"], None) - hoy, g)
        r.append({"clave": clave, "cambia": cambia})
    return sorted(r, key=lambda x: x["cambia"])


def curva_de_la_ventaja(c, grano):
    """Lo que vale la empresa si lo que la protege se acaba en cada año."""
    r = []
    for a in CURVA:
        r.append({"ano": a, "valor": al_grano(flujo(c, palancas_de(c, "ventaja", a)["p"], None), grano)})
    return r


def si_fuera(c, grano):
    """Cuánto cambia «como está» si un supuesto está mal: [en contra, a favor]. crece_1 es crecer con el mismo margen; precio_1, subir precios un punto menos o más durante diez años con los mismos costos, igual que la prueba."""
    f, hoy, g = c["f"], flujo(c, {}, None), c["precio"] if c["separa_precio"] else 0

    def d(a, b):
        return [al_grano(flujo(c, a, None) - hoy, grano), al_grano(flujo(c, b, None) - hoy, grano)]
    return {"tasa_2": d({"tasa": f["r"] + 0.02}, {"tasa": max(f["r"] - 0.02, f["largo"] + 0.01)}), "crece_1": d({"crece": -0.01}, {"crece": 0.01}),
            "invierte_25": d({"inversion": 0.25 * f["inv"]}, {"inversion": -0.25 * f["inv"]}), "dias_15": d({"detenido": 15 / 365}, {"detenido": -15 / 365}), "margen_1": d({"margen": [[-0.01, 1]]}, {"margen": [[0.01, 1]]}),
            "precio_1": d(palancas_de(c, "un_punto_menos_de_precio_diez_anos", None)["p"], {"precio": cada_ano((1.01 + g) / (1 + g) - 1, 10, 0)})}


# ---------- el efectivo, el dueño y el socio

def por_cien(c):
    """A dónde se va cada $100 que vende hoy. Es donde se ve que el EBITDA no es efectivo."""
    f, I = c["f"], DATOS["impuestos"]
    gana = f["m0"] - f["dep"]
    impuesto = max(ISR * max(0, gana), f["imp_min"])
    if f["con_tope"] and c["ventas"] > I["tope_desde_ventas"] and gana > 0:
        impuesto = max(impuesto, ISR * (1 - I["tope_deducciones"]))
    r = {"costos": redondea(100 * (1 - f["m0"]), 1), "ebitda": redondea(100 - redondea(100 * (1 - f["m0"]), 1), 1), "impuestos": redondea(100 * impuesto, 1), "maquinas": redondea(100 * (f["inv"] + f["paga_crecer"] * f["nueva"]), 1), "detenido": redondea(100 * f["ct"] * f["g0"], 1)}
    r["queda"] = redondea(100 - r["costos"] - r["impuestos"] - r["maquinas"] - r["detenido"], 1)
    return r


def recibe(caso, c):
    """Del precio a lo que recibe el dueño, renglón por renglón. Lo que no se sabe no entra en la suma: sale en «falta»."""
    if c["piden"] is None:
        return None
    q, V = UNIDADES[o(caso.get("unidad"), "millones")], o(caso.get("valor"), {})
    R = [{"clave": "precio", "monto": c["piden"]}]
    falta = []

    def renglon(clave, signo):
        if V.get(clave) is None:
            falta.append(clave)
        elif V[clave] != 0:
            R.append({"clave": clave, "monto": signo * V[clave] / q})
    renglon("deuda", -1)
    renglon("caja_libre", 1)
    if V.get("capital_al_cierre") is None:
        falta.append("capital_al_cierre")
    elif c["ct"] - V["capital_al_cierre"] / q > 0.005:
        R.append({"clave": "falta_capital", "monto": -(c["ct"] - V["capital_al_cierre"] / q)})
    renglon("pasivos_laborales", -1)
    renglon("inmuebles_aparte", 1)
    renglon("impuestos_y_gastos_de_la_venta", -1)
    total = 0
    for x in R:
        x["monto"] = redondea(x["monto"], 2)
        total = total + x["monto"]
    return {"renglones": R, "total": redondea(total, 2), "antes_de_impuestos": V.get("impuestos_y_gastos_de_la_venta") is None, "falta": falta}


def socio(caso, c, v):
    """Dos cuentas distintas. al_dueno: compra acciones que ya existen y el dinero es para el dueño. a_la_empresa: mete dinero, se hacen acciones nuevas y todos se quedan con una parte menor.
    justo: lo que le tocaría si la empresa se valuara en lo que vale como está."""
    k = caso.get("socio")
    if k is None or c["piden"] is None or (k.get("pct") is None and k.get("dinero") is None):
        return None
    q, nuevo = UNIDADES[o(caso.get("unidad"), "millones")], o(k.get("entra_a"), "a_la_empresa") == "a_la_empresa"
    acciones, justas = c["piden"] - c["deuda"], v["como_esta"] - c["deuda"]
    r = {"entra_a": "a_la_empresa" if nuevo else "al_dueno", "acciones_hoy": redondea(acciones, 2), "acciones_como_esta": redondea(justas, 2), "dinero": None, "pct": None, "pct_como_esta": None}
    if acciones <= 0:
        return r
    if k.get("dinero") is not None:
        d = k["dinero"] / q
        pct = d / (acciones + d) if nuevo else d / acciones
    else:
        pct = k["pct"] / 100
        d = acciones * pct / (1 - pct) if nuevo else pct * acciones
    r["dinero"], r["pct"] = redondea(d, 2), redondea(100 * pct, 1)
    if justas > 0:
        r["pct_como_esta"] = redondea(100 * min(1, d / (justas + d) if nuevo else d / justas), 1)
    return r


# ---------- lo que se supuso y lo que hay que mirar

CAMBIA_CON = {"crece_cantidad_pct": "crece_1", "crece_precio_pct": "precio_1", "invierte_al_ano": "invierte_25", "capital_de_trabajo": "dias_15", "tasa_pct": "tasa_2", "margen_igual": "margen_1", "ebitda_ya_corregido": "margen_1"}
SE_ENSENA = ["crece_cantidad_pct", "crece_precio_pct", "crece_despues_pct"]      # estos supuestos se guardan en puntos, no en fracción ni en millones


def lista_de_supuestos(c, sf):
    """Todo lo que se supuso: primero los datos que faltan, con lo que mueven («cambia»: en contra y a favor), y después las reglas que siempre usa la cuenta."""
    r = []
    for x in c["supuestos"]:
        k = CAMBIA_CON.get(x["clave"])
        r.append({"clave": x["clave"], "tipo": "falta", "valor": x["valor"], "cambia": None if k is None else sf[k], "con": k})
    f = c["f"]
    if f["paga_crecer"] > 0:
        r.append({"clave": "crecer_pide_maquinas", "tipo": "regla", "valor": redondea(100 * f["nueva"], 1), "cambia": None, "con": None})
    if c["ejemplo"] is None:
        r.append({"clave": "un_solo_futuro", "tipo": "regla", "valor": None, "cambia": None, "con": None})
        r.append({"clave": "reparto_en_costos", "tipo": "regla", "valor": None, "cambia": None, "con": None})
        if f["con_tope"] and c["ventas"] > DATOS["impuestos"]["tope_desde_ventas"] and 0 < c["f"]["m0"] - c["f"]["dep"] < 1 - DATOS["impuestos"]["tope_deducciones"]:
            r.append({"clave": "impuesto_minimo", "tipo": "regla", "valor": None, "cambia": None, "con": None})
    else:
        r.append({"clave": "muchos_futuros", "tipo": "regla", "valor": None, "cambia": None, "con": None})
    r.append({"clave": "ventaja_se_renueva", "tipo": "regla", "valor": None, "cambia": None, "con": None})
    if any(m["activa"] for m in c["mejoras"]):
        r.append({"clave": "mejoras_para_siempre", "tipo": "regla", "valor": None, "cambia": None, "con": None})
    if c["comprador"]["ahorra"] > 0:
        r.append({"clave": "ahorro_para_siempre", "tipo": "regla", "valor": None, "cambia": None, "con": None})
    return r


def con_otro(c, cambios):
    """La misma empresa con otros datos técnicos: con_otro(c, {"inv": 0.05})."""
    d = {}
    for k in c:
        d[k] = c[k]
    d["f"] = junta(c["f"], cambios)
    return d


def lo_que_mas_pesa(sf):
    """De los datos de la empresa, cuál mueve más el valor: margen, inversion, detenido o crecimiento."""
    mejor, cual = -1, None
    for clave, k in [["margen", "margen_1"], ["inversion", "invierte_25"], ["detenido", "dias_15"], ["crecimiento", "crece_1"]]:
        x = abs(sf[k][0])
        if x > mejor:
            mejor, cual = x, clave
    return cual


def avisos(caso, c, v, sf, serie, rec, soc, despues):
    """Lo que hay que mirar antes de creer el resultado, en orden de importancia. donde: junto a qué se enseña (resultado, datos, mejoras, comprador, dueno, socio, tasa)."""
    r, f, g, hoy, q = [], c["f"], v["grano"], v["como_esta"], UNIDADES[o(caso.get("unidad"), "millones")]
    E, V, N = o(caso.get("efectivo"), {}), o(caso.get("valor"), {}), o(caso.get("negocio"), {})
    crudo = flujo(c, {}, None)
    igual = c["sin_cambios"]

    def avisa(clave, donde, datos):
        r.append({"clave": clave, "donde": donde, "datos": datos})

    if E.get("ebitda") is None and E.get("ajustes") is None and c["ejemplo"] is None:
        avisa("sin_corregir", "resultado", {})
    if hoy <= 0:
        avisa("valor_cero", "resultado", {"como_esta": hoy, "pesa": lo_que_mas_pesa(sf)})
    if c["ebitda"] < 0:
        avisa("pierde_dinero", "resultado", {"monto": redondea(-c["ebitda"], 2)})
    junto, hoyo, cuando = 0, 0, 0
    for i in range(10):
        junto = junto + serie[i]
        if junto < hoyo:
            hoyo, cuando = junto, i + 1
    if -hoyo > 0.01 * c["ventas"]:
        avisa("pide_dinero", "resultado", {"monto": al_grano(-hoyo, g), "ano": cuando})
    if c["sector"] == "otro":
        avisa("sector_otro", "datos", {})
    if E.get("ebitda") is not None and E.get("utilidad_operacion") is not None and E.get("depreciacion") is not None:
        y = c["dep"] + E["utilidad_operacion"] / q
        for a in o(E.get("ajustes"), []):
            y = y + o(a.get("suma"), 0) / q
        if abs(y - c["ebitda"]) > 0.01 * c["ventas"]:
            avisa("ebitda_no_cuadra", "datos", {"ebitda": redondea(c["ebitda"], 2), "suma": redondea(y, 2)})
    if N.get("crece_precio_pct") is not None and N["crece_precio_pct"] == 0:
        y = con_otro(c, {"g0": f["g0"] + INFLA})
        avisa("pesos_de_hoy", "datos", {"sube": al_grano(flujo(y, {}, None) - crudo, g), "pct": 100 * INFLA})
    if c["largo"]["pedido"] - c["largo"]["largo"] > 0.0001:
        avisa("crece_despues_tope", "datos", {"pedido": redondea(100 * c["largo"]["pedido"], 1), "pct": redondea(100 * c["largo"]["largo"], 1)})
    if f["g0"] > f["r"] + 0.0001:
        avisa("crece_mas_que_la_tasa", "datos", {"crece": redondea(100 * f["g0"], 1), "tasa": redondea(100 * f["r"], 1), "pct": redondea(100 * despues, 0) if hoy > 0 else None})
    if not igual and N.get("mercado_crece_pct") is not None and 100 * c["cantidad"] > N["mercado_crece_pct"] + 0.5:
        avisa("crece_mas_que_su_mercado", "datos", {"crece": redondea(100 * c["cantidad"], 1), "mercado": N["mercado_crece_pct"]})
    if c["ejemplo"] is None and E.get("invierte_al_ano") is not None:
        if c["inv"] < 0.8 * c["dep"]:
            y = con_otro(c, {"inv": c["dep"] / c["ventas"], "dep_largo": c["dep"] / c["ventas"]})
            avisa("invierte_menos", "datos", {"invierte": redondea(c["inv"], 2), "depreciacion": redondea(c["dep"], 2), "sube": al_grano(crudo - flujo(y, {}, None), g)})
        if c["cantidad"] > 0.02 and c["inv"] <= c["dep"] * (1 + 2 * c["cantidad"]):
            y = con_otro(c, {"paga_crecer": c["cantidad"], "nueva": max(f["nueva"], DATOS["si_falta"]["anos_de_inversion_por_venta_nueva"] * c["dep"] / c["ventas"])})
            avisa("crece_sin_invertir", "datos", {"crece": redondea(100 * c["cantidad"], 1), "baja": al_grano(crudo - flujo(y, {}, None), g)})
    if f["ct"] < 0:
        y = con_otro(c, {"ct": 0})
        x = al_grano(crudo - flujo(y, {}, None), g)
        if x > 0:
            avisa("dinero_de_otros", "datos", {"monto": redondea(-c["ct"], 2), "sube": x, "rubro": "otros" if -o(E.get("otros_de_trabajo"), 0) / q > -c["ct"] / 2 else "clientes"})
    if c["mayor"] >= 0.20:
        avisa("cliente_mayor", "datos", {"pct": redondea(100 * c["mayor"], 0)})
    if c["perdidas"] > 0:
        y = con_otro(c, {})
        y["perdidas"] = 0
        avisa("perdidas_fiscales", "resultado", {"suma": al_grano(crudo - flujo(y, {}, None), g)})
    if c["tasa_propia"] and f["r"] < DATOS["tasa"]["bono_pct"] / 100:
        avisa("tasa_baja", "tasa", {"tasa": redondea(100 * f["r"], 1), "bono": DATOS["tasa"]["bono_pct"]})
    ya = [] if c["ejemplo"] is None else EJEMPLOS[c["ejemplo"]]["caso"]["mejoras"]
    for i, m in enumerate(c["mejoras"]):
        s = v["mejoras"][i]["suma"]
        if m["activa"] and s is not None:
            if s < 0:
                avisa("mejora_resta", "mejoras", {"lugar": m["lugar"], "nombre": m["que"], "monto": -s})
            de_la_pagina = i < len(ya) and all(caso["mejoras"][i].get(y) == ya[i].get(y) for y in ["deja_al_ano", "cuesta", "libera_de_una_vez"])
            if m["cuesta"] > 0 and m["repone"] is None and m["deja"] > 0 and not de_la_pagina:
                avisa("mejora_sin_reponer", "mejoras", {"lugar": m["lugar"], "nombre": m["que"]})
    if f["m10"] - f["m0"] > 0.005 and any(m["activa"] and m["deja"] > 0 and m["parte"] == 1 for m in c["mejoras"]) and not igual:
        avisa("ya_en_el_plan", "mejoras", {"de": redondea(100 * f["m0"], 1), "a": redondea(100 * f["m10"], 1)})
    b = c["comprador"]
    if b["hay"]:
        if v["sinergias"] < 0:
            avisa("union_resta", "comprador", {"monto": -v["sinergias"]})
        if b["ahorra"] > 0 and b["unir"] == 0:
            avisa("unir_gratis", "comprador", {})
        if b["ahorra"] > DATOS["si_falta"]["ahorro_entre_costos_repetidos"] * c["fijos"] and c["ejemplo"] is None:
            avisa("ahorro_grande", "comprador", {"ahorra": redondea(b["ahorra"], 2), "fijos": redondea(c["fijos"], 2)})
    if c["deuda"] > 0 and c["deuda"] > hoy:
        avisa("deuda_mayor", "dueno", {"deuda": redondea(c["deuda"], 2), "como_esta": hoy})
    if rec is not None and rec["total"] < 0:
        avisa("precio_no_alcanza", "dueno", {"monto": -rec["total"]})
    if V.get("capital_al_cierre") is not None:
        x = V["capital_al_cierre"] / q - c["ct"]
        if x > 0.01 * c["ventas"]:
            avisa("sobra_capital", "dueno", {"monto": redondea(x, 2)})
    if o(V.get("inmuebles_aparte"), 0) > 0:
        avisa("inmueble_con_renta", "dueno", {})
    if soc is not None:
        avisa("socio_sin_acciones" if soc["acciones_hoy"] <= 0 else "socio_sin_control", "socio", {"monto": -soc["acciones_hoy"]} if soc["acciones_hoy"] <= 0 else {})
    return r


# ---------- la cuenta completa

def valua(caso, opciones=None):
    """Todo el resultado, en la unidad del caso. opciones:
      rapido   true: solo la escalera, la zona del precio, lo que recibe el dueño, el socio y los $100. Para cada tecla. Lo demás viene en None
      prueba   clave de una prueba: la escalera completa se recalcula con ella puesta. «ano», solo para «ventaja»
      caso no se modifica."""
    op = o(opciones, {})
    r = {"formato": FORMATO, "errores": revisa(caso)}
    vacio = ["unidad", "grano", "sin_cambios", "ebitda", "tasa", "valores", "condiciones", "prueba", "pruebas", "pruebas_sin_dato", "curva", "si_fuera", "recibe", "socio", "por_cien", "veces_ebitda", "veces_piden", "multiplos", "efectivo", "despues_del_10_pct", "supuestos", "avisos"]
    for k in vacio:
        r[k] = None
    if len(r["errores"]) > 0:
        return r
    c = prepara(caso)
    x = None if op.get("prueba") is None else palancas_de(c, op["prueba"], op.get("ano"))
    v = valores(c, x)
    rapido = o(op.get("rapido"), False) or x is not None
    k = condiciones(c, v, not rapido)
    if k is not None:
        k["sin_las_que_restan"] = sin_las_que_restan(c, v, x) if k["zona"] == "arriba" else None
    r["unidad"], r["grano"], r["sin_cambios"] = o(caso.get("unidad"), "millones"), v["grano"], c["sin_cambios"]
    r["ebitda"] = {"monto": redondea(c["ebitda"], 2), "pct": redondea(100 * c["f"]["m0"], 1)}
    r["valores"], r["condiciones"] = v, k
    if x is not None:
        antes = valores(c, None)
        r["prueba"] = {"clave": op["prueba"], "como_esta": redondea(v["como_esta"] - antes["como_esta"], 2), "mejor_operada": redondea(v["mejor_operada"] - antes["mejor_operada"], 2), "precio_maximo": redondea(v["precio_maximo"] - antes["precio_maximo"], 2)}
    r["recibe"], r["socio"], r["por_cien"] = recibe(caso, c), socio(caso, c, v), por_cien(c)
    e = c["ebitda"]
    r["veces_ebitda"] = redondea(v["como_esta"] / e, 1) if e > 0 and v["como_esta"] > 0 else None
    r["veces_piden"] = redondea(c["piden"] / e, 1) if e > 0 and c["piden"] is not None else None
    r["multiplos"] = [{"que": o(m.get("que"), ""), "veces": m["veces"], "valor": al_grano(m["veces"] * e, v["grano"])} for m in o(o(caso.get("valor"), {}).get("multiplos"), []) if es_numero(m.get("veces")) and e > 0]
    t = c["tasa"]
    r["tasa"] = {"total_pct": redondea(100 * c["f"]["r"], 1), "propia": c["tasa_propia"], "armada_pct": redondea(100 * t["total"], 1), "exacta_pct": redondea(100 * t["exacta"], 2), "bono_pct": redondea(100 * t["bono"], 1), "beta": redondea(t["beta"], 2),
                 "riesgo_pct": redondea(100 * t["riesgo"], 1), "tamano_pct": redondea(100 * t["tamano"], 1), "socios_pct": redondea(100 * t["socios"], 1), "deuda_antes_pct": redondea(100 * t["deuda_antes"], 1), "deuda_pct": redondea(100 * t["deuda"], 1),
                 "peso_deuda_pct": redondea(100 * t["peso_deuda"], 1), "con_dos_puntos_mas": None, "con_dos_puntos_menos": None}
    if not rapido:
        serie = []
        total = flujo(c, {}, serie)
        d = descuentos(c["f"]["r"])
        diez = 0
        for i in range(10):
            diez = diez + serie[i] * d[i]
        for y in c["obras"]:
            if y["ano"] <= 10:
                diez = diez - y["monto"] * d[int(y["ano"]) - 1]
                serie[int(y["ano"]) - 1] = serie[int(y["ano"]) - 1] - y["monto"]
        despues = 1 - diez / total if total > 0 else 0
        sf = si_fuera(c, v["grano"])
        r["pruebas"], r["curva"], r["si_fuera"] = pruebas(c, v), curva_de_la_ventaja(c, v["grano"]), sf
        r["tasa"]["con_dos_puntos_mas"], r["tasa"]["con_dos_puntos_menos"] = redondea(v["como_esta"] + sf["tasa_2"][0], 2), redondea(v["como_esta"] + sf["tasa_2"][1], 2)
        N = caso["negocio"]
        r["pruebas_sin_dato"] = [] if c["ejemplo"] is not None else [x for x, y in [["se_va_el_cliente_mayor", "cliente_mayor_pct"], ["se_va_el_dueno", "se_va_con_el_dueno_pct"]] if N.get(y) is None]
        r["efectivo"] = [al_grano(y, v["grano"]) for y in serie[:10]]
        r["despues_del_10_pct"] = redondea(100 * despues, 0) if total > 0 else None
        r["supuestos"] = lista_de_supuestos(c, sf)
        r["avisos"] = avisos(caso, c, v, sf, serie, r["recibe"], r["socio"], despues)
        for m in v["mejoras"]:                      # lo que sumaría cada mejora apagada, encima de las que sí están
            if m["suma"] is None:
                y = con_mejoras(c, {}, [z for z in c["mejoras"] if z["activa"] or z["lugar"] == m["lugar"]], 1)
                m["sumaria"] = redondea(al_grano(flujo(c, y["p"], None) - y["cuesta"], v["grano"]) - v["mejor_operada"], 2)
    return a_la_unidad(r, UNIDADES[r["unidad"]])


NO_SON_DINERO = ["formato", "errores", "unidad", "sin_cambios", "pruebas_sin_dato", "por_cien", "veces_ebitda", "veces_piden", "despues_del_10_pct", "tasa"]
SIN_UNIDAD = ["pct", "crece", "tasa", "bono", "mercado", "pedido", "de", "a", "ano", "lugar", "pct_como_esta", "parte_de_mejoras", "parte_del_ahorro", "anos_del_ahorro", "veces", "crecimiento_sin_mejoras", "crecimiento_hoy", "margen_sin_mejoras", "margen_hoy", "margen_en_10_sin_mejoras", "margen_en_10", "rendimiento", "clave", "con", "tipo"]


def a_la_unidad(r, q):
    """Pasa los montos del resultado a la unidad del caso. Con «millones» no hace nada."""
    if q == 1:
        return r

    def pasa(x):
        if isinstance(x, dict):
            y = {}
            for k in x:
                if k in SIN_UNIDAD or (k == "valor" and x.get("clave") in SE_ENSENA + ["tasa_pct", "margen_igual", "cliente_mayor_deja", "perdidas_fiscales_anos", "crecer_pide_maquinas"]):
                    y[k] = x[k]
                else:
                    y[k] = pasa(x[k])
            return y
        if isinstance(x, list):
            return [pasa(y) for y in x]
        return redondea(x * q, 2) if es_numero(x) else x
    y = {}
    for k in r:
        y[k] = r[k] if k in NO_SON_DINERO else pasa(r[k])
    for k in ["con_dos_puntos_mas", "con_dos_puntos_menos"]:
        y["tasa"][k] = pasa(y["tasa"][k])
    return y


def propone(caso, idioma):
    """Mejoras para empezar, con los datos del visitante y con el formato de caso.mejoras. Salen apagadas: la cuenta no las suma hasta que alguien las escoge."""
    if len(revisa(caso)) > 0:
        return []
    c, q = prepara(caso), UNIDADES[o(caso.get("unidad"), "millones")]
    v, inventario = c["ventas"], lee(caso, "efectivo.inventario")

    def monto(x):
        return redondea(x * q, 2 if q == 1 else 0)
    r = []
    if c["ct"] > 0 or o(lee(caso, "efectivo.por_cobrar"), 0) > 0:
        r.append({"clave": "cobrar_antes", "paso": 7, "libera_de_una_vez": monto(v * 10 / 365)})
    if es_numero(inventario) and inventario > 0:
        r.append({"clave": "menos_inventario", "paso": 7, "libera_de_una_vez": monto(0.15 * inventario / q)})
    r.append({"clave": "subir_precio", "paso": 2, "deja_al_ano": monto(0.01 * c["f"]["llega"] * v), "en_anos": 1})
    r.append({"clave": "vender_mas", "paso": 3, "deja_al_ano": monto(0.03 * (c["ebitda"] + c["fijos"])), "libera_de_una_vez": monto(-0.03 * max(0, c["ct"])), "en_anos": 3})
    r.append({"clave": "bajar_fijos", "paso": 6, "deja_al_ano": monto(0.05 * c["fijos"]), "cuesta": monto(0.05 * c["fijos"]), "en_anos": 2})
    return [junta(x, {"que": FRASES[idioma]["propuestas"][x["clave"]], "en_el_plan": "no", "activa": False}) for x in r]


# ---------- los textos

def con_comas(n):
    """1234567 → "1,234,567". n es entero y no negativo."""
    t, r = str(int(n)), ""
    while len(t) > 3:
        r = "," + t[-3:] + r
        t = t[:-3]
    return t + r


def cifra(x, d):
    """El número sin signo, con comas y con hasta d decimales; quita los ceros del final."""
    p = 10 ** d
    n = math.floor(abs(x) * p + 0.5 + CASI)
    entero = n // p
    decimales = str(int(n - entero * p))
    while len(decimales) < d:
        decimales = "0" + decimales
    while decimales.endswith("0"):
        decimales = decimales[:-1]
    return con_comas(entero) + ("." + decimales if decimales != "" else "")


def signo(x, mas):
    """El menos tipográfico, o el más si se pide."""
    return "\u2212" if x < 0 else "+" if mas and x > 0 else ""


def dinero(x, idioma):
    """x en millones de pesos: «$18 millones», «−$3.5 millones», «$850 mil»; "$18 million", "$850,000"."""
    a = abs(x)
    if 0 < a < 0.9995:
        t = cifra(1000 * a, 0)
        return signo(x, False) + ("$" + t + " mil" if idioma == "es" else "$" + t + ",000")
    t = cifra(a, 0 if a >= 1000 else 2 if a < 10 else 1)
    return signo(x, False) + "$" + t + (("" if a == 0 else " millón" if t == "1" else " millones") if idioma == "es" else "" if a == 0 else " million")


def corto(x, mas):
    """Para la columna de cifras, que ya dice la unidad: «$705», «+$58», «−$371»."""
    t = cifra(x, 2)
    return ("" if t == "0" else signo(x, mas)) + "$" + t


def pct(x, d):
    t = cifra(x, d)
    return ("" if t == "0" else signo(x, False)) + t + "%"


def en_mira(a, hoy):
    """El porcentaje que haría falta, junto al de hoy: entero si se distinguen bien, y con un decimal si se parecen."""
    return cifra(a, 0 if abs(a - hoy) >= 1.5 else 1)


def llena(t, datos):
    for k in datos:
        t = t.replace("{" + k + "}", str(datos[k]))
    return t


def dice(idioma, grupo, clave, datos):
    """Una frase de frases.json con sus datos. Empieza con mayúscula."""
    t = llena(FRASES[idioma][grupo][clave], datos)
    return t[:1].upper() + t[1:]


def en_medio(t, idioma):
    """«Otra tostadora» → «otra tostadora», para usarlo a media frase. Un nombre propio se queda como está."""
    return t[:1].lower() + t[1:] if t.split(" ")[0] in FRASES[idioma]["palabras"]["articulos"] else t


def cuantas(n, idioma):
    """«la mejora», «las dos mejoras», «las 7 mejoras». La última de la lista es la que lleva {n}."""
    k = FRASES[idioma]["palabras"]["mejoras"]
    return k[n] if n < len(k) - 1 else llena(k[len(k) - 1], {"n": n})


def anos(n, idioma):
    k = FRASES[idioma]["palabras"]
    return k["un_ano"] if n == 1 else llena(k["anos"], {"n": k["numeros"][n] if n in range(len(k["numeros"])) else cifra(n, 1)})


def escrito(t):
    """El nombre como se enseña. Uno de puros espacios es como si no lo hubieran puesto."""
    return "" if t is None else str(t).strip()


def nombra(caso, lugar, idioma):
    que = escrito(caso["mejoras"][lugar].get("que"))
    return que if que else llena(FRASES[idioma]["palabras"]["mejora_sin_nombre"], {"n": lugar + 1})


def respuesta(caso, r, idioma):
    """Lo primero que se lee: una, dos o tres frases, según para qué se usa y dónde cae el precio."""
    v, k, q, para = r["valores"], r["condiciones"], UNIDADES[r["unidad"]], o(caso.get("para"), "comprar")
    hay = para != "socio" and v["gana"] > 0
    n, L = 0, []
    for m in v["mejoras"]:
        if m["suma"] is not None and m["suma"] != 0:                 # la que ya venía en el plan no suma: no se cuenta entre las que hay que lograr
            n = n + 1
    quien = en_medio(escrito(lee(caso, "comprador.quien")) or FRASES[idioma]["palabras"]["quien_compra"], idioma)

    def d(x):
        return dinero(x / q, idioma)
    datos = {"como_esta": d(v["como_esta"]), "mejor": d(v["mejor_operada"]), "maximo": d(v["precio_maximo"]), "mejoras": cuantas(n, idioma), "suman": FRASES[idioma]["palabras"]["suma_una" if n == 1 else "suman_varias"], "quien": quien}

    def di(clave):
        L.append(dice(idioma, "respuesta", clave, datos))
    if v["como_esta"] <= 0:
        di("valor_cero")
    if k is None:
        if v["como_esta"] > 0:
            di("sin_precio")
        if n > 0 and v["mejor_operada"] != v["como_esta"]:
            di("sin_precio_mejoras")
        if hay and para == "comprar":
            di("sin_precio_unir")
        return L
    lugar = len(L) + 1
    respuesta_con_precio(caso, r, idioma, datos, n, hay, d, di)
    x = deuda_que_se_queda(caso, r)
    if x is not None:                                                # va enseguida de la primera frase, que habla de una cifra que nadie escribió
        datos["deuda"] = d(abs(x))
        L.insert(lugar, dice(idioma, "respuesta", "con_deuda" if x > 0 else "con_caja", datos))
    return L


def deuda_que_se_queda(caso, r):
    """Si escribió lo que se paga por las acciones, la cuenta le suma la deuda neta que se queda en la empresa. None si el precio es el que escribió."""
    k, escrito = r["condiciones"], lee(caso, "precio.monto")
    if k is None or o(lee(caso, "precio.incluye_deuda"), True) or abs(k["piden"] - escrito) <= 0.005:
        return None
    return k["piden"] - escrito


def respuesta_con_precio(caso, r, idioma, datos, n, hay, d, di):
    """La parte de la respuesta que depende de dónde cae el precio."""
    v, k, para = r["valores"], r["condiciones"], o(caso.get("para"), "comprar")
    P, parte = k["piden"], k["parte_de_mejoras"]
    datos["piden"], datos["parte"], datos["queda"] = d(P), pct(max(1, redondea(100 * o(parte, 0), 0)), 0), d(abs(k["queda"]))
    todas = parte is not None and parte >= 0.995
    zona = k["zona"]
    if para == "vender":
        if zona == "sin_unir":
            zona = "como_esta" if P <= v["como_esta"] else "mejoras"
        datos["mas"], datos["menos"] = d(P - max(0, v["como_esta"])), d(v["como_esta"] - P)
        if zona == "como_esta":
            di("vender_justo" if P == v["como_esta"] else "vender_como_esta")
        elif zona == "mejoras":
            di("vender_mejoras")
            datos["dif"] = d(v["mejor_operada"] - P)
            di("vender_mejoras_mas" if v["mejor_operada"] > P else "vender_mejoras_igual")
        elif zona == "sinergias":
            di("vender_sinergias" if n > 0 and v["mejor_operada"] > v["como_esta"] else "vender_arriba")
            di("vender_sinergias_mas" if k["queda"] > 0 else "vender_sinergias_igual")
        else:
            di("vender_arriba")
            if hay:
                di("vender_arriba_unida")
        if r["recibe"] is not None and r["recibe"]["total"] != P and r["recibe"]["total"] > 0:
            datos["recibe"] = d(r["recibe"]["total"])
            di("vender_recibe_antes" if r["recibe"]["antes_de_impuestos"] else "vender_recibe")
        return
    if para == "socio":
        datos["sobra"] = d(P - max(0, v["mejor_operada"]))
        di("socio_" + ("como_esta" if zona == "como_esta" else "mejoras_todas" if zona == "mejoras" and todas else "mejoras" if zona == "mejoras" else "arriba" if n > 0 else "arriba_sin_mejoras"))
        s = r["socio"]
        if s is not None and s["dinero"] is not None:
            datos["dinero"], datos["pct"] = d(s["dinero"]), pct(s["pct"], 1)
            di("socio_a_la_empresa" if s["entra_a"] == "a_la_empresa" else "socio_al_dueno")
            if s["pct_como_esta"] is not None and s["pct_como_esta"] != s["pct"]:
                datos["justo"] = pct(s["pct_como_esta"], 1)
                di("socio_justo")
        return
    if zona == "como_esta":
        di("como_esta")
        datos["sobra"] = d(v["como_esta"] - P)
        if v["como_esta"] > P:
            di("como_esta_sobra")
    elif zona == "mejoras":
        di("mejoras_todas" if todas else "mejoras")
        if k["queda"] > 0:
            di("queda")
    elif zona == "sinergias":
        datos["parte"] = pct(max(1, redondea(100 * k["parte_del_ahorro"], 0)), 0)
        todo = k["parte_del_ahorro"] >= 0.995
        di(("sinergias_todo" if todo else "sinergias") if n > 0 else ("sinergias_todo_sin_mejoras" if todo else "sinergias_sin_mejoras"))
        if k["anos_del_ahorro"] is not None and not todo:
            datos["anos"] = anos(k["anos_del_ahorro"], idioma)
            di("sinergias_anos")
        if k["queda"] > 0:
            di("queda")
    elif zona == "sin_unir":
        datos["resta"] = d(-v["sinergias"])
        di("sin_unir")
        if P > v["como_esta"]:
            di("sin_unir_mejoras_todas" if todas else "sin_unir_mejoras")
    else:
        s = k["sin_las_que_restan"]
        if s is not None and s["precio_maximo"] >= P:                    # el precio sí se justifica, pero sin las mejoras que quitan valor
            datos["maximo"], datos["nombre"] = d(s["precio_maximo"]), "" if s["lugar"] is None else nombra(caso, s["lugar"], idioma)
            di("arriba_salvo_varias" if s["lugar"] is None else "arriba_salvo_una")
            return
        tope = v["mejor_operada"] if v["sinergias"] < 0 else v["precio_maximo"]
        datos["sobra"] = d(P - max(0, tope))                         # lo menos que puede valer es cero: nadie paga de más arriba de lo que paga
        if tope <= 0 and (n > 0 or hay):
            di("arriba_sin_valor")
            return
        di("arriba" if n > 0 or hay else "arriba_como_esta")
        if tope > 0:
            di("arriba_sin_unir" if v["sinergias"] < 0 else "arriba_maximo")


def al_reves_dice(k, idioma):
    """La cuenta al revés, en una frase."""
    c, m = k["crecimiento_sin_mejoras"], k["margen_sin_mejoras"]
    if k["zona"] == "como_esta" and k["sentido"] == "baja" and c is None and m is None:
        return None
    ya_cambia = abs(k["margen_en_10"] - k["margen_hoy"]) >= 0.005        # si el plan ya cambia el margen, se compara contra lo que promete para el año diez
    m1, m0 = 100 * o(k["margen_en_10_sin_mejoras"] if ya_cambia else m, 0), 100 * k["margen_en_10" if ya_cambia else "margen_hoy"]
    c1, c0 = 100 * o(c, 0), 100 * k["crecimiento_hoy"]
    datos = {"crece": signo(c1, False) + en_mira(c1, c0) + "%", "crece_hoy": pct(c0, 1), "margen": signo(m1, False) + "$" + cifra(m1, 1), "margen_hoy": signo(m0, False) + "$" + cifra(m0, 1), "cuando": " " + FRASES[idioma]["palabras"]["en_diez_anos"] if ya_cambia else "",
             "crezca": llena(FRASES[idioma]["palabras"]["caiga" if c1 < 0 else "crezca"], {"n": en_mira(c1, c0) + "%"})}
    cual = "los_dos" if c is not None and m is not None else "margen" if m is not None else "crecimiento" if c is not None else "ninguno"
    return dice(idioma, "al_reves", k["sentido"] + "_" + cual, datos)


def rinde_dice(k, tasa, idioma):
    x = k["rendimiento"]
    if x is None or (x["como_esta"] is None and x["mejor_operada"] is None):
        return None
    todo = x["mejor_operada"] if x["precio_maximo"] is None or (x["mejor_operada"] is not None and x["mejor_operada"] > x["precio_maximo"]) else x["precio_maximo"]      # si unirlas quita valor, lo mejor es no hacerlo
    datos = {"como_esta": pct(100 * o(x["como_esta"], 0), 1), "todo": pct(100 * o(todo, 0), 1), "tasa": pct(tasa, 1)}
    if x["como_esta"] is None:
        return dice(idioma, "rendimiento", "solo_todo", datos)
    return dice(idioma, "rendimiento", "igual" if todo is None or todo == x["como_esta"] else "los_dos", datos)


def explica_ventaja(caso, idioma):
    """Qué se supone que pasa cuando se acaba lo que la protege: cada ejemplo trae lo suyo."""
    x = {"cantidad": -0.10, "en": 3, "cada_ano": None, "precio": None} if caso.get("ejemplo") is None else EJEMPLOS[caso["ejemplo"]]["tecnico"]["protege"]
    c = x["cantidad"] if x["cada_ano"] is None else x["cada_ano"]
    datos = {"clientes": pct(-100 * c, 1), "anos": anos(x["en"], idioma), "precio": pct(-100 * o(x["precio"], 0), 1)}
    return dice(idioma, "explica", "ventaja_cada_ano" if x["cada_ano"] is not None else "ventaja_con_precio" if x["precio"] is not None else "ventaja", datos)


def cambio(x, idioma):
    """«$23 millones menos»."""
    return llena(FRASES[idioma]["palabras"]["mas" if x > 0 else "menos"], {"monto": dinero(abs(x), idioma)})


def textos(caso, r, idioma):
    """El resultado de valua(), ya redactado en «es» o en «en». Los montos van en millones o en miles, según su tamaño; las cifras cortas, en la unidad del caso.
    Si hay errores, solo trae esos. Lo que valua() no calculó (rapido) viene en None."""
    F, t = FRASES[idioma], {}
    if len(r["errores"]) > 0:
        L = []
        for e in r["errores"]:
            campo = e["datos"]["campo"]
            partes = campo.split(".")
            clave, lugar = campo, None
            if len(partes) == 3 and partes[0] == "mejoras":
                clave, lugar = "mejoras." + partes[2], partes[1]
            elif len(partes) == 4:
                clave, lugar = partes[1] + "." + partes[3], partes[2]
            nombre = o(F["campos"].get(clave), campo)
            if lugar is not None:
                nombre = llena(F["palabras"]["campo_de_lista"], {"campo": nombre, "n": lugar})
            x = e["datos"].get("limite")
            limite = "" if x is None else pct(x, 1) if campo.endswith("_pct") or campo.endswith(".pct") else cifra(x, 2) if campo.endswith("ano") or campo.endswith("anos") else signo(x, False) + "$" + cifra(x, 2)
            L.append({"clave": e["clave"], "campo": campo, "texto": dice(idioma, "errores", e["clave"], {"campo": nombre, "limite": limite})})
        return {"errores": L}
    caso = traduce(caso, idioma)
    q, v, k, para = UNIDADES[r["unidad"]], r["valores"], r["condiciones"], o(caso.get("para"), "comprar")

    def d(x):
        return dinero(x / q, idioma)
    t["errores"] = []
    t["respuesta"] = respuesta(caso, r, idioma)
    t["al_reves"] = None if k is None or "sentido" not in k else al_reves_dice(k, idioma)
    t["rendimiento"] = None if k is None or para != "comprar" or "rendimiento" not in k else rinde_dice(k, r["tasa"]["total_pct"], idioma)
    quien = en_medio(escrito(lee(caso, "comprador.quien")) or F["palabras"]["quien_compra"], idioma)

    # la escalera, de arriba abajo
    E = [{"clave": "como_esta", "nombre": F["escalera"]["como_esta"], "cifra": corto(v["como_esta"], False)}]
    for m in v["mejoras"]:
        s = m["suma"] if m["suma"] is not None else m.get("sumaria")
        E.append({"clave": "mejora", "lugar": m["lugar"], "activa": m["suma"] is not None, "nombre": nombra(caso, m["lugar"], idioma), "cifra": None if s is None else corto(s, True)})
    E.append({"clave": "mejor_operada", "nombre": F["escalera"]["mejor_operada"], "cifra": corto(v["mejor_operada"], False)})
    if v["gana"] > 0 or v["unir"] > 0 or v["pierde"] > 0:
        E.append({"clave": "unir", "nombre": llena(F["escalera"]["unir"], {"quien": quien}), "cifra": corto(v["sinergias"], True),
                  "partes": [{"clave": "gana", "nombre": F["escalera"]["gana"], "cifra": corto(v["gana"], True)}, {"clave": "unir", "nombre": F["escalera"]["cuesta_unir"], "cifra": corto(-v["unir"], True)}, {"clave": "pierde", "nombre": F["escalera"]["pierde"], "cifra": corto(-v["pierde"], True)}]})
    if para != "socio":
        E.append({"clave": "precio_maximo", "nombre": F["escalera"]["precio_maximo_unida" if v["sinergias"] < 0 else "precio_maximo"], "cifra": corto(v["precio_maximo"], False)})
    t["escalera"], t["nota"] = E, F["escalera"]["nota_sin_unir"] if para != "socio" and v["gana"] == 0 else None

    t["pruebas"], t["pruebas_sin_dato"] = None, None
    if r["pruebas"] is not None:
        t["pruebas"] = []
        N = o(caso.get("negocio"), {})
        for x in r["pruebas"]:
            datos = {"mayor": pct(o(N.get("cliente_mayor_pct"), 0), 1), "dueno": pct(o(N.get("se_va_con_el_dueno_pct"), 0), 1), "ano": cifra(o(N.get("protege_ano"), 5), 0)}
            sobre = "mejor_operada" if x["clave"] == "mejoras_a_la_mitad" else "precio_maximo" if x["clave"] == "ahorro_10" else "como_esta"
            clave = "se_va_el_cliente_mayor_con_dato" if x["clave"] == "se_va_el_cliente_mayor" and N.get("cliente_mayor_deja_pct") is not None else x["clave"]
            t["pruebas"].append({"clave": x["clave"], "pregunta": dice(idioma, "pruebas", x["clave"], datos), "cifra": corto(x["cambia"], True), "sobre": F["escalera"][sobre], "explica": explica_ventaja(caso, idioma) if x["clave"] == "ventaja" else dice(idioma, "explica", clave, datos)})

        t["pruebas_sin_dato"] = [{"clave": x, "pregunta": dice(idioma, "pruebas", x + "_sin_dato", {})} for x in r["pruebas_sin_dato"]]

    x = deuda_que_se_queda(caso, r)
    aparte = None if x is None else "con_deuda" if x > 0 else "con_caja"
    t["letrero"] = None if x is None else dice(idioma, "letrero", aparte, {"precio": corto(k["piden"], False)})      # lo que dice la línea del precio cuando no es el que se escribió
    t["con_deuda"] = None if x is None else dice(idioma, "respuesta", aparte, {"piden": d(k["piden"]), "deuda": d(abs(x))})
    t["recibe"] = None
    if r["recibe"] is not None:
        R = r["recibe"]
        t["recibe"] = {"titulo": F["recibe"]["titulo"], "renglones": [{"clave": x["clave"], "nombre": F["recibe"]["precio_" + aparte if x["clave"] == "precio" and aparte is not None else x["clave"]], "cifra": corto(x["monto"], False)} for x in R["renglones"]],
                       "total": {"nombre": F["recibe"]["total_antes" if R["antes_de_impuestos"] else "total"], "cifra": corto(R["total"], False)}, "falta": [F["recibe"]["falta_" + x] for x in R["falta"]] + [F["recibe"]["falta_siempre"]]}

    c = r["por_cien"]
    t["por_cien"] = {"titulo": F["por_cien"]["titulo"], "renglones": [{"clave": x, "nombre": F["por_cien"][x], "cifra": signo(c[x], False) + "$" + cifra(c[x], 1)} for x in ["costos", "impuestos", "maquinas", "detenido", "queda"]]}
    t["veces"] = []
    if r["veces_ebitda"] is not None:
        t["veces"].append(dice(idioma, "veces", "como_esta", {"veces": cifra(r["veces_ebitda"], 1)}))
    if r["veces_piden"] is not None:
        t["veces"].append(dice(idioma, "veces", "precio", {"veces": cifra(r["veces_piden"], 1)}))
    for m in r["multiplos"]:
        t["veces"].append(dice(idioma, "veces", "otra", {"que": escrito(m["que"]) or F["palabras"]["compra_sin_nombre"], "veces": cifra(m["veces"], 1), "valor": d(m["valor"])}))

    x = r["tasa"]
    datos = {"total": pct(x["total_pct"], 1), "armada": pct(x["armada_pct"], 1), "beta": cifra(x["beta"], 2), "peso": pct(x["peso_deuda_pct"], 1), "propio": pct(100 - x["peso_deuda_pct"], 1), "antes": pct(x["deuda_antes_pct"], 1), "exacta": pct(x["exacta_pct"], 1)}
    if x["con_dos_puntos_mas"] is not None:
        datos["mas"], datos["menos"] = d(x["con_dos_puntos_mas"]), d(x["con_dos_puntos_menos"])
    con_deuda = x["peso_deuda_pct"] > 0
    t["tasa"] = {"resumen": dice(idioma, "tasa", "propia" if x["propia"] else "resumen", datos), "rango": None if x["con_dos_puntos_mas"] is None else dice(idioma, "tasa", "rango", datos),
                 "renglones": [{"clave": k2, "nombre": llena(F["tasa"][k2], datos), "cifra": pct(x[k2 + "_pct"], 1)} for k2 in ["bono", "riesgo", "tamano", "socios"] + (["deuda"] if con_deuda else [])] + [{"clave": "total", "nombre": llena(F["tasa"]["total" if con_deuda else "total_sin_deuda"], datos), "cifra": pct(x["armada_pct"], 1)}]}

    t["supuestos"], t["avisos"] = None, None
    if r["supuestos"] is not None:
        t["supuestos"] = []
        for s in r["supuestos"]:
            y = s["valor"]
            if y is None:
                valor = ""
            elif s["clave"] in SE_ENSENA:
                valor = pct(100 * y if s["clave"] == "crece_despues_pct" else y, 1)
            elif s["clave"] == "tasa_pct":
                valor = pct(100 * y, 1)
            elif s["clave"] in ["margen_igual", "cliente_mayor_deja"]:
                valor = signo(y, False) + "$" + cifra(100 * y, 1)
            elif s["clave"] == "crecer_pide_maquinas":
                valor = "$" + cifra(y, 1)
            elif s["clave"] == "perdidas_fiscales_anos":
                valor = anos(y, idioma)
            else:
                valor = d(y)
            t["supuestos"].append({"clave": s["clave"], "tipo": s["tipo"], "texto": dice(idioma, "supuestos", s["clave"], {"valor": valor}), "cambia": None if s["cambia"] is None else dice(idioma, "cambia", s["con"], {"cambio": cambio(s["cambia"][0] / q, idioma)})})
        t["avisos"] = []
        for a in r["avisos"]:
            datos, y = {}, a["datos"]
            for z in y:
                w = y[z]
                if w is None:
                    datos[z] = ""
                elif z in ["crece", "tasa", "bono", "mercado", "pedido", "pct"]:
                    datos[z] = pct(w, 1)
                elif z in ["de", "a"]:
                    datos[z] = signo(w, False) + "$" + cifra(w, 1)
                elif z == "ano":
                    datos[z] = cifra(w, 0)
                elif z == "pesa":
                    datos[z] = F["pesa"][w]
                elif z == "nombre":
                    datos[z] = nombra(caso, y["lugar"], idioma)
                elif z not in ["lugar", "rubro"]:
                    datos[z] = d(w)
            clave = a["clave"]
            if clave == "crece_mas_que_la_tasa" and y["pct"] is None:
                clave = "crece_mas_que_la_tasa_sin_valor"
            if clave == "dinero_de_otros" and y["rubro"] == "otros":
                clave = "dinero_de_otros_rubros"
            t["avisos"].append({"clave": a["clave"], "donde": a["donde"], "texto": dice(idioma, "avisos", clave, datos)})
    s = r["socio"]
    t["socio"] = None
    if s is not None:
        t["socio"] = [{"clave": "acciones_hoy", "nombre": F["socio"]["acciones_hoy"], "cifra": corto(s["acciones_hoy"], False)}]
        if s["dinero"] is not None:
            t["socio"].append({"clave": "dinero", "nombre": F["socio"]["dinero_" + s["entra_a"]], "cifra": corto(s["dinero"], False)})
            t["socio"].append({"clave": "pct", "nombre": F["socio"]["pct"], "cifra": pct(s["pct"], 1)})
            if s["pct_como_esta"] is not None:
                t["socio"].append({"clave": "pct_como_esta", "nombre": F["socio"]["pct_como_esta"], "cifra": pct(s["pct_como_esta"], 1)})
    return t


# ---------- los ejemplos

def ejemplo(clave, idioma):
    """El caso.json completo de una de las cinco empresas inventadas, con sus nombres en ese idioma."""
    x, t = copia(EJEMPLOS[clave]["caso"]), FRASES[idioma]["ejemplos"][clave]
    x["empresa"]["nombre"], x["empresa"]["que_hace"] = t["nombre"], t["que_hace"]
    x["negocio"]["por_que_se_quedan"], x["negocio"]["protege"] = t["por_que_se_quedan"], t["protege"]
    x["comprador"]["quien"] = t["quien"]
    for i, m in enumerate(x["mejoras"]):
        m["que"] = t["mejoras"][i]
    return x


def traduce(caso, idioma):
    """El mismo caso con los nombres que puso la app (los del ejemplo y los de las mejoras propuestas) en ese idioma. Lo que escribió la persona se queda como está."""
    x, de, a = copia(caso), FRASES["en" if idioma == "es" else "es"], FRASES[idioma]
    pares = [[de["propuestas"][k], a["propuestas"][k]] for k in de["propuestas"]]
    if x.get("ejemplo") is not None:
        p, q = de["ejemplos"][x["ejemplo"]], a["ejemplos"][x["ejemplo"]]
        for i, t in enumerate(p["mejoras"]):
            pares.append([t, q["mejoras"][i]])
        for bloque, k in [["empresa", "nombre"], ["empresa", "que_hace"], ["negocio", "por_que_se_quedan"], ["negocio", "protege"], ["comprador", "quien"]]:
            if lee(x, bloque + "." + k) == p[k]:
                x[bloque][k] = q[k]
    for y in o(x.get("mejoras"), []):
        for t, u in pares:
            if y.get("que") == t:
                y["que"] = u
                break
    return x


def abre_json(ruta):
    """Abre un JSON aunque PowerShell o el Bloc de notas de Windows lo hayan guardado con otra codificación."""
    with open(ruta, "rb") as f:
        b = f.read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return json.loads(b.decode("utf-16"))
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("cp1252")
    return json.loads(t)


def escribe_en_utf8():
    """En Windows la salida no es UTF-8: el signo «−» detiene el programa y los acentos salen mal."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")


def principal(args):
    idioma = "en" if "--en" in args else "es"
    resto = [x for x in args if x != "--en"]
    if len(resto) == 2 and resto[0] == "--ejemplo" and resto[1] in EJEMPLOS:
        print(json.dumps(ejemplo(resto[1], idioma), ensure_ascii=False, indent=1))
        return 0
    if len(resto) != 1 or resto[0].startswith("--"):
        print(__doc__)
        return 2
    try:
        caso = abre_json(resto[0])
    except (OSError, ValueError) as e:
        print(("Could not read " if idioma == "en" else "No se pudo leer ") + resto[0] + ": " + str(e), file=sys.stderr)
        return 2
    r = valua(caso, None)
    print(json.dumps({"textos": textos(caso, r, idioma), "resultado": r}, ensure_ascii=False, indent=1))
    return 1 if len(r["errores"]) > 0 else 0


if __name__ == "__main__":
    escribe_en_utf8()
    sys.exit(principal(sys.argv[1:]))
