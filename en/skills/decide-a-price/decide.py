# -*- coding: utf-8 -*-
"""Decide un precio en ocho pasos: tú haces algo, el cliente y el competidor responden lo que más les conviene, y se compara lo que te queda.
Sets a price in eight steps: you make a move, the customer and the competitor pick the response that pays them most, and you compare what each option leaves you.

  python3 decidir.py nuevo descuento|costo|rival|otro caso.json      crea el caso vacío
  python3 decidir.py medir ventas.csv [--columnas "Título=dato"]     cuánto provocó el precio en promociones pasadas
  python3 decidir.py medir ventas.csv --desde 2025-03-01 [--donde "Cliente=A|B"]     quién se fue después de un cambio que se quedó
  python3 decidir.py revisar caso.json                               lo que falta y lo que no cuadra
  python3 decidir.py caso.json                                       la cuenta completa y nota.html
  python3 decidir.py caso.json --si costo=63 grupos.1.se_irian=0.6   qué pasa si un dato cambia
  python3 decidir.py caso.json --tabla ofreces=4:7:0.5               la decisión con cada valor

  python3 decide.py new discount|cost|rival|other case.json
  python3 decide.py measure sales.csv [--columns "Header=field"] | --since 2025-03-01 [--where "Customer=A|B"]
  python3 decide.py check case.json
  python3 decide.py case.json [--if unit_cost=63] [--table offer=4:7:0.5]

Python 3.8 o más, sin librerías. / Python 3.8 or later, no libraries. decidir.py y decide.py son el mismo archivo: el nombre decide el idioma."""
import ast, csv, datetime, html, io, json, math, pathlib, re, statistics, sys, unicodedata

ES = pathlib.Path(__file__).stem.startswith("decidir")
t = lambda es, en: es if ES else en
YO = pathlib.Path(__file__).name


class Alto(Exception):
    """Lo que la persona o el asistente tienen que corregir. Sale como mensaje, sin rastro de código."""


# ------------------------------------------------------------------ los nombres de los datos, en los dos idiomas
CLAVES = dict(
    situacion="situation", empresa="company", producto="product", unidad="unit", cliente="customer", competidor="competitor", periodo="period", moneda="currency", fecha="date",
    lugar="place", plan_nombre="plan_name", titulo="title", pago_pedido="how_they_want_it", lo_que_subio="what_went_up", datos="data", valor="value", de="from", supuesto="assumed", nombre="name", monto="amount",
    lista="list_price", descuentos="discounts", precio_neto="net_price", costo="unit_cost", volumen="volume",
    precio_publico="shelf_price", iva="vat", pide="asked", precio_prometido="promised_price", ofreces="offer", precio_condicion="offer_price", elasticidad="elasticity",
    alza="sales_lift", alza_con_precio="lift_price", traslado="pass_through", del_competidor="from_competitor", propias="from_own_sales", compraria="would_buy", margen_prometido="promised_margin",
    sube_costo="cost_increase", sube_precio="price_increase", margen_competidor="competitor_margin", grupos="groups", se_irian="would_leave", fechas="dates", vende="sells", cabe="can_take",
    espera="wait_months", cliente_clave="key_customer", cambiar="switching_costs",
    lugares="places", enfrente="facing", precio_rival="competitor_price", precio_rival_baja="competitor_low_price", plan="plan_price", clientes="customers", se_van="leave", toman_plan="take_plan",
    fijo_rival="competitor_fixed_cost", costo_rival="competitor_unit_cost", nuevos="new_customers", nuevos_baja="new_customers_if_lower", nuevos_igualas="new_if_you_match", tope_igualas="match_gap",
    nuevos_plan="new_if_plan", tope_plan="plan_gap", le_quitas="taken_from_competitor", otro_precio="other_price", meses="months",
    opciones="options", tu="you", respuestas="answers", el="they", gana_el="they_gain", ganas_tu="you_gain", acepta="accepts",
    contradicciones="conflicts", texto="text", fuente="source", faltan="missing", dato="item", a_quien="who_has_it", decide_que="why", prueba="test", explica="explain", oferta_texto="offer_text", donde="where", dura="length", aviso="notice", decide="decided_by", detener="stop_if")
ESPANOL = {b: a for a, b in CLAVES.items()}
SITUACIONES = dict(descuento="discount", costo="cost", rival="rival", otro="other")
clave = lambda k: k if ES else ".".join(CLAVES.get(p, p) for p in k.split("."))
al_espanol = lambda k: ".".join(ESPANOL.get(p, p) for p in k.split("."))

NOMBRE = dict(
    lista=("precio de lista", "list price"), precio_neto=("precio neto (ya con descuentos)", "net price (after discounts)"), costo=("costo de una venta más", "cost of one more sale"),
    volumen=("lo que vendes en el periodo", "what you sell in the period"), precio_publico=("precio en la tienda", "shelf price"), iva=("IVA del precio en la tienda", "tax in the shelf price"),
    pide=("lo que te piden por pieza", "what they ask for per unit"), precio_prometido=("precio que prometen", "price they promise"), ofreces=("tu oferta por pieza", "your offer per unit"), precio_condicion=("precio que pides a cambio", "price you ask for in return"),
    elasticidad=("porcentaje que sube la venta si el precio baja 1%", "percentage sales rise when the price drops 1%"), alza=("alza de la venta por el puro precio", "sales lift from price alone"), alza_con_precio=("precio con el que se midió esa alza", "price at which that lift was measured"),
    traslado=("cuánto baja el precio por cada $1 en factura", "shelf price drop per $1 off invoice"), del_competidor=("parte de la venta extra que sale del competidor", "share of extra sales taken from the competitor"),
    propias=("parte de la venta extra que sale de tus otras ventas", "share of extra sales taken from your other sales"), compraria=("lo que te compraría en total con el descuento", "what they would buy in total with the discount"),
    margen_prometido=("margen que le promete el convenio", "margin the agreement promises"), sube_costo=("lo que subió el costo", "the cost increase"), sube_precio=("lo que subes el precio", "your price increase"),
    margen_competidor=("lo que gana el competidor por pieza", "what the competitor makes per unit"), se_irian=("parte que se iría", "share that would leave"), vende=("lo que vende el competidor", "what the competitor sells"), cabe=("lo que le cabe al competidor", "what the competitor can take on"),
    espera=("meses de espera", "months of waiting"), lugares=("tus lugares en total", "your total locations"), enfrente=("lugares con el competidor enfrente", "locations facing the competitor"), precio_rival=("precio del competidor", "competitor's price"),
    precio_rival_baja=("hasta dónde bajaría el competidor", "how low the competitor would go"), plan=("precio de la versión básica", "price of the basic version"), clientes=("clientes por lugar", "customers per location"), se_van=("parte que se iría", "share that would leave"),
    toman_plan=("parte que tomaría la versión básica", "share that would take the basic version"), fijo_rival=("costo fijo del competidor por lugar al mes", "competitor's monthly fixed cost per location"), costo_rival=("costo del competidor por cliente", "competitor's cost per customer"),
    nuevos=("clientes nuevos que atrae el competidor", "new customers the competitor attracts"), nuevos_baja=("clientes nuevos que atrae si baja más", "new customers it attracts if it goes lower"), nuevos_igualas=("nuevos que te escogerían si igualas", "new customers who would choose you if you match"),
    tope_igualas=("diferencia con la que ya nadie nuevo te escoge si igualas", "gap at which no new customer chooses you if you match"), nuevos_plan=("nuevos que tomarían tu versión básica al mismo precio", "new customers who would take your basic version at the same price"),
    tope_plan=("diferencia con la que ya nadie nuevo toma la versión básica", "gap at which no new customer takes the basic version"), le_quitas=("parte de tus nuevos que le quitas al competidor", "share of your new customers taken from the competitor"),
    otro_precio=("otro precio tuyo", "another price of yours"), meses=("meses que cuenta el periodo", "months in the period"), monto=("monto", "amount"),
    grupos=("grupos de clientes", "customer groups"), fechas=("fechas para subir el precio", "dates for the price increase"))

# Puntos de partida cuando nadie ha medido. Siempre salen como supuesto.
AUSENTES = dict(
    descuento=dict(iva=(0.0, None), propias=(0.0, ("Nadie ha revisado si la venta extra salió de tus otros clientes", "Nobody has checked whether the extra sales came from your other customers")),
                   elasticidad=(2.6, ("Promedio de 1,851 mediciones publicadas de muchos productos; no es de tu mercado", "Average of 1,851 published estimates across many products, not from your market")),
                   traslado=(0.67, ("Mediana de comercios de Estados Unidos; nadie lo ha medido con este cliente", "Median for US retailers, not yet measured with this customer")),
                   del_competidor=(0.30, ("Criterio prudente; nadie lo ha medido", "Cautious judgment, not yet measured"))),
    costo={}, rival=dict(meses=(12.0, None)), otro={})
FALTA = dict(descuento=("precio_publico", "costo", "volumen", "pide", "precio_prometido"), costo=("costo", "sube_costo", "sube_precio", "volumen"), rival=("costo", "lugares", "enfrente", "precio_rival", "fijo_rival"), otro=())
PALANCAS = {"ofreces", "precio_condicion", "precio_publico", "alza_con_precio", "margen_prometido", "sube_precio", "plan", "otro_precio", "pide", "precio_prometido", "iva", "meses", "lugares", "enfrente", "espera"}      # lo que se decide o se cuenta con los dedos: no se mueve 20%
PARTES = {"alza", "margen_prometido", "traslado", "del_competidor", "propias", "se_irian", "se_van", "toman_plan", "le_quitas"}


# ------------------------------------------------------------------ leer el caso
def cuenta(x, nombres=None):
    """Un número, o una cuenta escrita como texto: "9*4", "(12-9)*4", "5.85/9", "31%". En la situación «otro» también usa los datos por su nombre."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", str(x).replace("$", "").replace("−", "-").strip()))
    if not s:
        return None

    def v(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = v(n.left), v(n.right)
            return a + b if isinstance(n.op, ast.Add) else a - b if isinstance(n.op, ast.Sub) else a * b if isinstance(n.op, ast.Mult) else a / b
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -v(n.operand) if isinstance(n.op, ast.USub) else v(n.operand)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("min", "max") and not n.keywords:
            return (min if n.func.id == "min" else max)(v(a) for a in n.args)
        if isinstance(n, ast.Name) and nombres and n.id in nombres:
            return nombres[n.id]
        raise ValueError
    try:
        return v(ast.parse(s, mode="eval").body)
    except ZeroDivisionError:
        raise Alto(t(f"La cuenta «{x}» divide entre cero.", f"The calculation “{x}” divides by zero."))
    except (ValueError, SyntaxError):
        raise Alto(t(f"No entiendo «{x}». Escribe un número o una cuenta con + − * /, sin palabras.", f"I can't read “{x}”. Write a number or a calculation with + − * /, without words.")
                   + (t(f" Los datos que se pueden usar son: {', '.join(nombres)}.", f" The data you can use: {', '.join(nombres)}.") if nombres else ""))


def traduce(x, libres=()):
    """Las claves en inglés pasan a español, que es como trabaja el guion."""
    if isinstance(x, dict):
        return {(k if k in libres else ESPANOL.get(k, k)): traduce(v, libres) for k, v in x.items()}
    return [traduce(v, libres) for v in x] if isinstance(x, list) else x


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


def abre(ruta):
    global ES
    try:
        c = _lee_json(ruta)
    except FileNotFoundError:
        raise Alto(t(f"No existe {ruta}. Créalo con: python3 {YO} nuevo descuento {ruta}", f"{ruta} does not exist. Create it with: python3 {YO} new discount {ruta}"))
    except ValueError as e:
        raise Alto(t(f"{ruta} no es un JSON válido: {e}", f"{ruta} is not valid JSON: {e}"))
    if "situation" in c or "situacion" in c:
        ES = "situacion" in c
    s = str(c.get("situacion", c.get("situation", ""))).strip().lower()
    s = {b: a for a, b in SITUACIONES.items()}.get(s, s)
    if s not in SITUACIONES:
        raise Alto(t("Escribe en `situacion` una de estas: descuento, costo, rival, otro.", "Set `situation` to one of these: discount, cost, rival, other."))
    libres = tuple((c.get("datos") or c.get("data") or {})) if s == "otro" else ()
    c = traduce(c, libres)
    c["situacion"] = s
    return c


def uno(d):
    """Un dato puede venir solo o con su origen. Regresa (valor escrito, clase, texto): clase es leido, supuesto o nada."""
    if isinstance(d, dict):
        if d.get("supuesto"):
            return d.get("valor"), "supuesto", str(d["supuesto"])
        return (d.get("valor"), "leido", str(d["de"])) if d.get("de") else (d.get("valor"), "nada", "")
    return d, "nada", ""


class Caso:
    """Los números en V, por su lugar («costo», «grupos.1.se_irian»), y su origen en O: (clase, texto, cómo se escribió)."""

    def __init__(s, c):
        s.c, s.que, s.V, s.O, s.n = c, c["situacion"], {}, {}, {}
        for k, d in (c.get("datos") or {}).items():
            if isinstance(d, list):
                s.renglones(k, d)
            else:
                s.pone(k, d)
        for k in ("grupos", "fechas"):
            s.renglones(k, c.get(k) or [])
        k = c.get("cliente_clave") or {}
        s.pone("cliente_clave.volumen", k.get("volumen"), k)
        s.renglones("cliente_clave.cambiar", k.get("cambiar") or [], k)
        s.falta = [q for q in FALTA[s.que] if q not in s.V] + ([] if s.que == "otro" or "precio_neto" in s.V or "lista" in s.V else ["precio_neto"])
        if s.que == "costo":
            s.falta += [q for q in ("grupos", "fechas") if not s.n.get(q)]
        if s.que == "rival" and not s.n.get("grupos"):
            s.falta.append("grupos")
        for q, (v, por) in AUSENTES[s.que].items():
            if q not in s.V and not (q == "elasticidad" and "alza" in s.V):
                s.V[q] = v
                s.O[q] = ("supuesto", t(*por), None) if por else ("fijo", "", None)
        if not s.falta:
            s.completa()

    def pone(s, k, d, grupo=None):
        x, clase, texto = uno(d)
        v = cuenta(x)
        if v is None:
            return
        if clase == "nada" and grupo:
            _, clase, texto = uno(dict(valor=0, de=grupo.get("de"), supuesto=grupo.get("supuesto")))
        s.V[k], s.O[k] = v, (clase, texto, x if isinstance(x, str) and re.search(r"[-+*/]", x.strip().lstrip("-")) else None)

    def renglones(s, k, filas, arriba=None):
        filas = [f for f in filas if any(uno(v)[0] not in (None, "") for q, v in f.items() if q not in ("nombre", "de", "supuesto"))]
        s.n[k] = [str(f.get("nombre") or i + 1) for i, f in enumerate(filas)]
        for i, f in enumerate(filas, 1):
            origen = f if f.get("de") or f.get("supuesto") else (arriba or f)
            for q, d in f.items():
                if q not in ("nombre", "de", "supuesto"):
                    s.pone(f"{k}.{i}.{q}", d, origen)

    def por_defecto(s, k, v, es, en):
        if k not in s.V:
            s.V[k], s.O[k] = v, ("supuesto", t(es, en), None)

    def completa(s):
        v = s.V
        if s.que == "descuento":
            v.setdefault("precio_condicion", v["precio_prometido"])
            if "alza" in v:
                v.setdefault("alza_con_precio", v["precio_condicion"])
            s.propuso = "ofreces" not in v
            if s.propuso:
                v["ofreces"] = 0.0
                try:
                    a = descuento(v, s)["limite"]
                    v["ofreces"] = propone(a["menos"], a["mas"])
                except (ZeroDivisionError, OverflowError, TypeError):                               # un dato imposible: `revisa` dice cuál es
                    v["ofreces"] = v["pide"] / 2
        if s.que == "costo":
            for i in range(1, len(s.n["grupos"]) + 1):
                s.exige(f"grupos.{i}", ("volumen", "se_irian"))
            for i in range(1, len(s.n["fechas"]) + 1):
                s.exige(f"fechas.{i}", ("vende", "cabe"))
                v.setdefault(f"fechas.{i}.espera", 0.0)
        if s.que == "rival":
            for i in range(1, len(s.n["grupos"]) + 1):
                s.exige(f"grupos.{i}", ("clientes", "se_van") + (("toman_plan",) if "plan" in v else ()))
            if s.falta:
                return
            v["_brecha"], v["_plan"] = neto(v) - v["precio_rival"], v.get("plan")
            R = v["precio_rival"]
            s.por_defecto("costo_rival", v["costo"], "Igual que el tuyo", "Same as yours")
            s.por_defecto("precio_rival_baja", R * 0.75, "Una cuarta parte menos que su precio de hoy", "A quarter below its price today")
            if R > v["costo_rival"]:
                s.por_defecto("nuevos", 1.15 * v["fijo_rival"] / (R - v["costo_rival"]), "Los que necesita para pagar su costo fijo, con 15% de holgura", "What it needs to cover its fixed cost, plus 15%")
            else:
                s.por_defecto("nuevos", 0.0, "Su precio no cubre su costo", "Its price does not cover its cost")
            s.por_defecto("nuevos_baja", v["nuevos"] * 1.17, "17% más, porque un precio más bajo atrae a más gente", "17% more, because a lower price attracts more people")
            s.por_defecto("nuevos_igualas", v["nuevos"] * 0.6, "Seis de cada diez, si al mismo precio tú das más", "Six in ten, if you give more at the same price")
            s.por_defecto("tope_igualas", R * 0.5, "La mitad del precio del competidor", "Half the competitor's price")
            s.por_defecto("nuevos_plan", v["nuevos"] * 0.3, "Tres de cada diez", "Three in ten")
            s.por_defecto("tope_plan", R * 0.375, "Tres octavas partes del precio del competidor", "Three eighths of the competitor's price")
            s.por_defecto("le_quitas", 0.67, "Dos de cada tres", "Two in three")

    def exige(s, donde, campos):
        s.falta += [f"{donde}.{q}" for q in campos if f"{donde}.{q}" not in s.V]

    def txt(s, k, es, en):
        return str(s.c.get(k) or t(es, en))


def neto(v):
    """Lo que de verdad cobras: el precio neto, o el de lista menos cada descuento."""
    return v["precio_neto"] if "precio_neto" in v else v["lista"] - sum(x for k, x in v.items() if re.fullmatch(r"descuentos\.\d+\.monto", k))


def filas(v, k, campo):
    out, i = [], 1
    while f"{k}.{i}.{campo}" in v:
        out.append(v[f"{k}.{i}.{campo}"])
        i += 1
    return out


def bonito(x):
    """El paso redondo más grande que cabe en x: 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5…"""
    if x <= 0:
        return 0.01
    d = 10.0 ** math.floor(math.log10(x))
    return max(m * d for m in (1, 2.5, 5) if m * d <= x * (1 + 1e-9))


def propone(menos, mas):
    """La oferta: un número redondo a la mitad entre el precio de reserva del otro y tu límite. Ahí ganan parecido los dos y la decisión aguanta más errores."""
    if mas <= max(menos, 0):
        return max(menos, 0.0)
    p = bonito((mas - max(menos, 0)) / 4)
    return round(round((mas + max(menos, 0)) / 2 / p) * p, 4)


def escoge(R):
    """El otro escoge la respuesta que más le deja. R: [(qué hace, gana él, ganas tú), …]"""
    return max(range(len(R)), key=lambda i: R[i][1])


def cruce(f, a, b, n=60):
    """El punto entre a y b donde f deja de ser cierta."""
    for _ in range(n):
        m = (a + b) / 2
        a, b = (m, b) if f(m) else (a, m)
    return (a + b) / 2


# ------------------------------------------------------------------ 1. un cliente grande pide un descuento
def curva(p, p0, e, tr):
    """Venta con el precio en p, contra la de hoy. Sale de dos mediciones: cuánto sube la venta (e) y cuánto baja el precio la cadena por cada peso que recibe (tr).
    Es la forma con la que ese traslado no depende del monto (Bulow y Pfleiderer, 1983)."""
    f = tr / (1 - tr)
    tope = p0 * (1 + f / e)
    return (max(tope - p, 0) / (tope - p0)) ** f


def elasticidad_de(alza, p, p0, tr):
    """La elasticidad con la que bajar de p0 a p sube la venta `alza`."""
    f = lambda e: curva(p, p0, e, tr) - 1 < alza
    return cruce(f, 0.05, 20.0) if f(0.05) and not f(20.0) else (0.05 if not f(0.05) else 20.0)


def descuento(v, K=None):
    i = 1 + v["iva"]
    P0, P1, Pc = v["precio_publico"] / i, v["precio_prometido"] / i, v["precio_condicion"] / i
    N, q, tr, dc, pr = neto(v), v["volumen"], v["traslado"], v["del_competidor"], v["propias"]
    m, a, d = N - v["costo"], v["pide"], v["ofreces"]
    e = v["elasticidad"] if "elasticidad" in v else elasticidad_de(v["alza"], v["alza_con_precio"] / i, P0, tr)
    Q = lambda p: curva(p, P0, e, tr)
    piezas = lambda p, baja: q * (Q(p) - dc * (Q(P0 - baja) - 1))                                   # el competidor tiene la misma curva: de cada pieza extra que gana, la parte dc te la quita
    tu = lambda ap, p, baja=0.0: (m - ap) * piezas(p, baja) - m * (q + q * pr * max(Q(p) - 1, 0))    # contra no hacer nada
    g = P0 / e                                                                                      # lo que le deja a la cadena una venta más, con lo demás que compra ese cliente: se deduce de que su precio de hoy le conviene
    su = lambda ap, p, baja=0.0: (g + p - P0 + ap) * piezas(p, baja) - g * q                         # baja: lo que baja también el competidor
    solo = lambda ap, p: ((p - N + ap) * Q(p) - (P0 - N)) * q                                       # la cuenta del comprador, solo con este producto
    baja = P0 - tr * a
    por_venta = bool(K) and str(K.c.get("pago_pedido", "")).lower() in ("venta", "sale", "sales")
    def tras(ap, p, factura):
        """Lo que pasa después de que la cadena pone el precio p: [respuestas del competidor], cuál escoge, y lo que ganan la cadena y tú ya con ella."""
        if p >= P0:
            return [("nada", 0.0, 0.0)], 0, 0.0, 0.0
        b = P0 - p
        guarda = lambda baja: ap * max(v["compraria"] - piezas(p, baja), 0) if factura and v.get("compraria") else 0.0      # si cobra sobre lo que compra, el descuento también se va en lo que guarda en su bodega
        R = [("nada", tu(0, P0, b), tu(ap, p) - guarda(0)), ("iguala", tu(ap, p, b) - guarda(b), tu(ap, p, b) - guarda(b))]
        j = escoge(R)
        return R, j, su(ap, p, b * j) + guarda(b * j), R[j][2]
    # te piden: si el dinero va en la factura, la cadena pone el precio que más le deja de los dos
    T = [("no_baja", P0 if por_venta else baja), ("cumple", P1)]
    X = [tras(a, p, not por_venta) for _, p in T]
    acepta = [(q_, x[2], x[3]) for (q_, _), x in zip(T, X)]
    va = escoge(acepta)
    pa, r1 = T[va][1], X[va][0]
    # ofreces: solo cobra lo que vende a ese precio
    r2, _, x, y = tras(d, Pc, False)
    oferta = [("no_baja", 0.0, 0.0), ("cumple", x, y)]
    vo = int(x > 1e-9 * abs(g * q))                                                                 # si le deja lo mismo que hoy, no hay trato
    # dices que no: el competidor toma la promoción si con ella gana
    r3 = [("nada", 0.0, 0.0), ("toma", tu(d, Pc), tu(0, P0, P0 - Pc))]
    ops = [dict(clave="acepta", cliente=acepta, va_cliente=va, rival=r1, va_rival=escoge(r1), precio=pa * i, vale=r1[escoge(r1)][2], sirve=True),
           dict(clave="ofrece", cliente=oferta, va_cliente=vo, rival=r2, va_rival=escoge(r2), precio=Pc * i, vale=r2[escoge(r2)][2] if vo else 0.0, sirve=bool(vo) and d > 0),
           dict(clave="no", cliente=[], va_cliente=None, rival=r3, va_rival=escoge(r3), precio=P0 * i, vale=r3[escoge(r3)][2], sirve=True)]
    qe, qi = Q(Pc), piezas(Pc, P0 - Pc) / q
    base = 1 + pr * (qe - 1)
    menos, mas = (g / qi - (g + Pc - P0), m * (1 - base / qi)) if qi > 0 else (math.inf, -math.inf)   # lo menos que acepta la cadena y tu límite suponen lo mismo: que el competidor iguala
    deja = g + Pc - P0 + d                                                                          # lo que le deja a la cadena cada pieza vendida con tu oferta
    neta = m * (1 - pr) - d
    p5 = P0 - tr * d
    return dict(opciones=ops, queda=m, neto=N, e=e, alza=Q(Pc) - 1, alza_iguala=qi - 1, canasta=g - (P0 - N), precio_hoy=P0 * i, precio_baja=baja * i, limite=dict(menos=menos, mas=mas, oferta=d), sin_respuesta=dict(acepta=[(q_, su(a, p), tu(a, p)) for q_, p in T], ofrece=(su(d, Pc), tu(d, Pc))), con_respuesta=(su(d, Pc, P0 - Pc), tu(d, Pc, P0 - Pc)), corte_cliente=g / deja - 1 if deja > 0 else math.inf,
                en_factura=dict(precio=p5 * i, tu=tu(d, p5), su=su(d, p5)), corte=d / neta if neta > 0 else math.inf, hoy=m * q, gasto=d * (piezas(Pc, P0 - Pc) if escoge(r2) else q * qe), solo=solo(d, Pc), solo_pide=solo(a, baja),
                silla=[(p * i, su(a, p)) for p in (P0, (P0 + P1) / 2, P1)], falta_margen=max(v["margen_prometido"] * Pc - (Pc - N + d), 0) * piezas(Pc, P0 - Pc if escoge(r2) else 0) if "margen_prometido" in v else 0.0, margen=dict(hoy=(P0 - N) / P0, pide=(P1 - N + a) / P1, ofrece=(Pc - N + d) / Pc), piezas=q * qe)


# ------------------------------------------------------------------ 2. subió tu costo y tienes que subir el precio
def costo(v, K=None):
    N, q = neto(v), v["volumen"]
    antes, m, s = N - v["costo"], N - v["costo"] - v["sube_costo"], v["sube_precio"]
    mr = v.get("margen_competidor", m)
    G = list(zip(filas(v, "grupos", "volumen"), filas(v, "grupos", "se_irian")))
    irian = sum(x * min(y, 1) for x, y in G)
    F = list(zip(filas(v, "fechas", "vende"), filas(v, "fechas", "cabe"), filas(v, "fechas", "espera")))
    fin = max((x[2] for x in F), default=0)
    ops = []
    for i, (vende, cabe, espera) in enumerate(F, 1):
        van = min(irian, max(cabe, 0))
        R = [("te_quita", van * mr, (q - van) * (m + s) - q * m), ("sube", vende * s, q * s)]
        x = R[escoge(R)][2]
        ops.append(dict(clave=f"fecha{i}", i=i, rival=R, va_rival=escoge(R), vale=x, sirve=True, van=van, cabe=cabe, vende=vende, espera=espera, junto=x * (12 + fin - espera) / 12, cuesta_esperar=v["sube_costo"] * q * espera / 12))
    ops.append(dict(clave="no", rival=[], va_rival=None, vale=0.0, junto=0.0, sirve=True))
    partes = filas(v, "cliente_clave.cambiar", "monto")
    k = dict(volumen=v["cliente_clave.volumen"], paga=v["cliente_clave.volumen"] * s, cambia=sum(partes)) if partes and v.get("cliente_clave.volumen") else None
    corte = 1 - m / (m + s) if m + s > 0 else 0.0
    return dict(opciones=ops, queda=m, queda_antes=antes, neto=N, irian=irian, irian_pct=irian / q, hoy=q * m, cuesta=v["sube_costo"] * q, corte=corte, clave=k, solo_a=[i for i, (x, y) in enumerate(G) if y < corte],
                limite=dict(menos=v["sube_costo"], mas=k["cambia"] / k["volumen"] if k else None, oferta=s))


# ------------------------------------------------------------------ 3. te abren un competidor más barato
def rival(v, K=None, lados=True):
    P, c, R, B, cr, plan0 = neto(v), v["costo"], v["precio_rival"], v["precio_rival_baja"], v["costo_rival"], v.get("plan")
    todo, brecha = v["meses"] * v["enfrente"], v["_brecha"]
    S, van, tom = filas(v, "grupos", "clientes"), filas(v, "grupos", "se_van"), filas(v, "grupos", "toman_plan") or [0.0] * len(filas(v, "grupos", "clientes"))
    por = [x / brecha if brecha > 0 else 0.0 for x in van]                                          # parte que se va por cada peso de diferencia
    porp = [x / (P - v["_plan"]) if v["_plan"] and P > v["_plan"] else 0.0 for x in tom]              # parte que toma el plan por cada peso que cuesta menos
    socios = sum(S)

    def lugar(tu, plan, riv):
        """Un lugar al mes: cuánto cambia lo tuyo contra hoy y cuánto gana el del competidor."""
        se_van = toman = 0.0
        partes = []                                                                                 # de cada grupo, qué parte se va
        for s, k, h in zip(S, por, porp):
            to = s * min(h * (P - plan), .95) if plan else 0.0
            dif = plan - R if plan else tu - riv                                                    # quien ya tomó el plan por un año no se va aunque el otro baje más
            x = s * min(max(dif, 0) * k, .95)
            if plan and riv < R:                                                                    # los que siguen pagando completo sí ven la rebaja
                x += max(s - to - x, 0) * min((R - riv) * k, 1)
            if plan and riv >= R:                                                                   # el que se iba y por el plan ya no se va, toma el plan
                to = max(to, s * min((tu - riv) * k, .95) - x)
            se_van += x
            partes.append(round(x / s, 9) if s else 0.0)
            toman += min(to, s - x)
        quedan = socios - se_van - toman
        if plan:
            mios, pago = v["nuevos_plan"] * max(1 - (plan - riv) / v["tope_plan"], 0), plan
        elif tu <= R:
            mios, pago = v["nuevos_igualas"] * max(1 - (tu - riv) / v["tope_igualas"], 0), tu
        else:
            mios, pago = 0.0, tu
        suyos = (v["nuevos"] if riv == R else v["nuevos_baja"]) - mios * (1.0 if tu <= R else v["le_quitas"])
        mio = quedan * (tu - c) + toman * ((plan or 0) - c) + mios * (pago - c) - socios * (P - c)
        tiene = se_van + max(suyos, 0)
        return dict(mio=mio, suyo=tiene * (riv - cr) - v["fijo_rival"], tiene=tiene, se_van=se_van, partes=partes, toman=toman, nuevos=mios)

    def op(k, tu, plan):
        b, q = lugar(tu, plan, B), lugar(tu, plan, R)
        L = [("baja", b["suyo"] * todo, b["mio"] * todo), ("se_queda", q["suyo"] * todo, q["mio"] * todo)]
        j = escoge(L)
        g = (b, q)[j]                                                                               # quién se va y quién llega con la respuesta que el competidor escoge, la misma del margen
        return dict(clave=k, rival=L, va_rival=j, vale=L[j][2], sirve=True, se_van=g["se_van"], partes=g["partes"], toman=g["toman"], nuevos=g["nuevos"], nuevos_igual=q["nuevos"], tiene=g["tiene"], precio=plan or tu)
    ops = ([op("plan", P, plan0)] if plan0 else []) + [op("igualas", R, None)] + ([op("otro", v["otro_precio"], None)] if v.get("otro_precio") else []) + [op("no", P, None)]
    no, ig, resto = ops[-1], [o for o in ops if o["clave"] == "igualas"][0], v["lugares"] - v["enfrente"]
    pr = (B, R)[no["va_rival"]]                                                                     # el precio en el que se queda el competidor si no haces nada
    r = dict(opciones=ops, queda=P - c, neto=P, socios=socios, irian=no["se_van"], partes=no["partes"], hoy=(P - c) * socios * todo, necesita=v["fijo_rival"] / (pr - cr) if pr > cr else math.inf, tiene=no["tiene"],
             corte=-no["vale"] / v["enfrente"] / v["meses"], igualar_todos=ig["vale"] - resto * socios * (P - R) * v["meses"], limite=dict(menos=None, mas=None, oferta=plan0))
    if plan0 and lados:
        q = ops[0]
        r["en_todos"] = q["vale"] + resto * v["meses"] * (q["nuevos_igual"] * (plan0 - c) - sum(s * min(h * (P - plan0), 1) for s, h in zip(S, porp)) * (P - plan0))
        paso, x = 10.0 ** math.floor(math.log10(max(P - R, 1e-6) / 100 + 1e-12)), plan0                # baja el precio del plan hasta que al competidor ya le conviene responder
        aguanta = lambda z: op("plan", P, z)["va_rival"] == 1
        if aguanta(plan0):
            while x - paso > max(c, R * .8) and aguanta(round(x - paso, 6)):
                x = round(x - paso, 6)
            r["limite"]["menos"] = x if x - paso > max(c, R * .8) else None
    return r


# ------------------------------------------------------------------ 4. cualquier otro caso: tú escribes las cuentas y el guion juega
def otro(v, K):
    ops = []
    for i, o in enumerate(K.c.get("opciones") or [], 1):
        R = [(str(r.get("el") or j), cuenta(r.get("gana_el"), v) or 0.0, cuenta(r.get("ganas_tu"), v) or 0.0) for j, r in enumerate(o.get("respuestas") or [], 1)]
        if not R:
            R = [("", 0.0, cuenta(o.get("ganas_tu"), v) or 0.0)]
        ops.append(dict(clave=f"opcion{i}", nombre=str(o.get("tu") or i), rival=R, va_rival=escoge(R), vale=R[escoge(R)][2], sirve=True))
    return dict(opciones=ops, limite=dict(menos=None, mas=None, oferta=None))


MODELOS = dict(descuento=descuento, costo=costo, rival=rival, otro=otro)


def mejor(R):
    """La opción que más te deja, ya con la respuesta de los otros. En el alza de precio cuenta los meses de espera: esperar solo conviene si lo que ganas después lo paga."""
    O = [o for o in R["opciones"] if o["sirve"]]
    return max(O, key=lambda o: (round(o.get("junto", o["vale"]), 6), -o.get("espera", 0)))


def corre(K, V=None, lados=True):
    v = V or K.V
    return rival(v, K, lados) if K.que == "rival" else MODELOS[K.que](v, K)


# ------------------------------------------------------------------ mover los supuestos
def topa(k, x, V):
    """Un dato movido no se sale de lo posible: nadie pierde más de 100% y el competidor no «baja» a un precio más alto."""
    q = k.split(".")[-1]
    if F["otro"]:
        return min(x, 1.0) if 0 < V[k] < 1 else x
    if q == "precio_rival_baja":
        return min(x, .99 * V["precio_rival"])
    return min(x, .97 if q == "traslado" else 1.0) if q in PARTES else max(x, 1.02) if q == "elasticidad" else x


def con_aumento(K, V, fijos=()):
    """Si se prueba otro aumento, los que se irían cambian en la misma proporción: se midieron con el del caso."""
    if K.que == "costo" and V["sube_precio"] != K.V["sube_precio"]:
        for k in K.V:
            if k.endswith(".se_irian") and k not in fijos:
                V[k] = min(K.V[k] * V["sube_precio"] / K.V["sube_precio"], 1.0)
    return V


def se_pasa(K, R, V):
    """Aviso cuando el aumento rebasa lo que le cuesta irse al cliente más grande. La cuenta no lo descuenta sola."""
    L = R["limite"]["mas"]
    if K.que != "costo" or not L or V["sube_precio"] <= L:
        return ""
    n = (K.c.get("cliente_clave") or {}).get("nombre") or t("tu cliente más grande", "your largest customer")
    riv = quien(K)["riv"]
    return t(f"si {riv} cobra hoy lo mismo que tú y no sube, a {n} le sale más barato irse, y esa venta no está restada".replace("a el ", "al "), f"if {riv} charges the same as you today and does not raise prices, {n} is better off leaving, and those sales are not subtracted")


def rutas(K):
    """Qué se mueve: cada dato, y además todos los grupos juntos cuando son del mismo supuesto."""
    out = [([k], K.O[k][0]) for k in K.V if k in K.O and K.O[k][0] != "fijo" and k.split(".")[-1] not in PALANCAS and K.V[k]]
    for q in ("se_irian", "se_van", "toman_plan"):
        T = [k for k in K.V if re.fullmatch(r"grupos\.\d+\." + q, k)]
        if len(T) > 1:
            out.append((T, "supuesto" if any(K.O[k][0] != "leido" for k in T) else "leido"))
    return out


def ventaja(K, V, clave_):
    """Cuánto le saca la opción escogida a la mejor de las demás."""
    O = {o["clave"]: o.get("junto", o["vale"]) if o["sirve"] else -math.inf for o in corre(K, V, False)["opciones"]}
    x = O.pop(clave_)
    return x - max(O.values()) if O else x


def mueve(K, base):
    out = []
    for ks, clase in rutas(K):
        con = lambda f: dict(K.V, **{k: topa(k, K.V[k] * f, K.V) for k in ks})
        gana = lambda f: mejor(corre(K, con(f), False))["clave"] == base["clave"]
        vale = lambda f: next(o for o in corre(K, con(f), False)["opciones"] if o["clave"] == base["clave"])["vale"]
        f1, f2 = gana(.8), gana(1.2)
        voltea = []
        for lado, tope in ((1, 3.0), (-1, .1)):
            f = 1.0
            while (f < tope if lado > 0 else f > tope):
                g = f + .1 * lado if lado > 0 else f - .05
                if not gana(g):
                    voltea.append(cruce(gana, f, g))
                    break
                f = g
        voltea = min(voltea, key=lambda f: round(abs(math.log(f)), 6)) if voltea else None
        quien = None if voltea is None else mejor(corre(K, con(voltea * (1.002 if voltea > 1 else .998)), False))["clave"]
        resp = lambda f: next((o["va_rival"], o.get("va_cliente")) for o in corre(K, con(f), False)["opciones"] if o["clave"] == base["clave"])
        rechaza = quien is not None and not next(o for o in corre(K, con(voltea * (1.002 if voltea > 1 else .998)), False)["opciones"] if o["clave"] == base["clave"])["sirve"]
        otra = next((f for f in (.8, 1.2) if resp(f) != (base["va_rival"], base.get("va_cliente"))), None)
        cero = None                                                                                 # hasta dónde se mueve el dato sin que la opción escogida deje menos que hoy
        if base["vale"] > 0:
            cero = cruce(lambda f: vale(f) > 0, 1.0, .8 if vale(.8) <= 0 else 1.2) if vale(.8) <= 0 or vale(1.2) <= 0 else None
        out.append(dict(ks=ks, clase=clase, menos=(vale(.8), f1), mas=(vale(1.2), f2), voltea=voltea, quien=quien, rechaza=rechaza, cero=cero, otra=otra, cambia=not (f1 and f2),
                        peor=.8 if ventaja(K, con(.8), base["clave"]) < ventaja(K, con(1.2), base["clave"]) - 1e-9 * abs(base["vale"]) else 1.2))
    solos = [m for m in out if m["clase"] != "leido"]
    juntos = {k: topa(k, K.V[k] * m["peor"], K.V) for m in solos for k in m["ks"]}
    R = corre(K, dict(K.V, **juntos), False)
    return dict(filas=out, juntos=dict(vale=next(o for o in R["opciones"] if o["clave"] == base["clave"])["vale"], gana=mejor(R)["clave"] == base["clave"], quien=mejor(R)["clave"]) if juntos else None)


# ------------------------------------------------------------------ escribir cifras y nombres
MONEDAS = dict(EUR="€", GBP="£", PEN="S/ ", BRL="R$ ")
F = dict(signo="$", base="", otro=False)
menos_ = lambda x, s: ("−" if x < 0 else "") + s
May = lambda s: s[:1].upper() + s[1:]
minus = lambda s: s if s[1:2].isupper() else s[:1].lower() + s[1:]
al = lambda s: re.sub(r"^a el ", "al ", "a " + s) if ES else s
del_ = lambda s: re.sub(r"^de el ", "del ", "de " + s) if ES else s


def precio(x):
    a = round(abs(x) + 1e-9, 2)
    return menos_(x if a else 0, F["signo"] + (f"{a:,.0f}" if a == round(a) else f"{a:,.2f}"))


def cerca(x):
    """Un precio que sale de la cuenta, no de un documento: sin centavos que nadie puede prometer."""
    return precio(round(x) if abs(x) >= 20 else round(x, 1))


def tope(x, lado):
    """Un límite se redondea hacia el lado seguro: el mínimo hacia arriba (lado 1) y el máximo hacia abajo (lado −1)."""
    k = 1 if abs(x) >= 100 else 100
    return precio((math.ceil(x * k - 1e-7) if lado > 0 else math.floor(x * k + 1e-7)) / k)


sube_, baja_ = lambda x: f"{math.ceil(100 * x - 1e-7)}%", lambda x: f"{math.floor(100 * x + 1e-7)}%"      # el resultado que detiene la prueba, también hacia el lado seguro


def redondo(x):
    a = abs(x)
    if a >= 1e6:
        return round(a / 1e6, 0 if a >= 9.995e7 else 1) * 1e6
    return round(a, -3) if a >= 1e4 else round(a, -1) if a >= 1e3 else round(a)


def dinero(x):
    """«$12 millones», «$3.5 millones», «$380 mil», «$4,200»."""
    a = redondo(x)
    if a >= 1e6:
        s = f"{a / 1e6:,.1f}"
        return menos_(x, F["signo"] + (s[:-2] if s.endswith(".0") else s) + (t(" millón", " million") if a == 1e6 else t(" millones", " million")))
    if a >= 1e4 and ES:
        return menos_(x, f"{F['signo']}{a / 1e3:,.0f} mil")
    return menos_(x if a else 0, F["signo"] + f"{a:,.0f}")


def cuantos(x, uno=None, varios=None):
    a = round(x / 1e6, 1 if x < 1e8 else 0) * 1e6 if x >= 1e6 else round(x, -3 if x >= 1e5 else 0)
    n = f"{a / 1e6:,.1f}".replace(".0", "") + t(" millones", " million") if a >= 1e6 else f"{a:,.0f}"
    if a == 1e6:
        n = t("1 millón", "1 million")
    return n if uno is None else f"{n} {t('de ', '') if a >= 1e6 else ''}{uno if a == 1 else varios}"


def pct(x):
    a = 100 * x
    return f"{a:.0f}%" if abs(a) >= 10 or abs(a - round(a)) < .05 else f"{a:.1f}%"


def plural(u):
    if ES:
        u = u.strip()
        if re.search(r"[áéíóú][ns]$", u):
            return u[:-2] + u[-2].translate(str.maketrans("áéíóú", "aeiou")) + u[-1] + "es"
        return u if u.endswith("s") else u + ("s" if re.search(r"[aeiouáéó]$", u) else "es")
    return u if u.endswith("s") and not u.endswith("ss") else u[:-1] + "ies" if re.search(r"[^aeiou]y$", u) else u + ("es" if re.search(r"(s|x|ch|sh|z)$", u) else "s")


fem = lambda u: bool(re.search(r"(a|dad|ción|sión)$", u))
gana = lambda x: t(f"gana {dinero(x)}", f"earns {dinero(x)}") if redondo(x) and x > 0 else t(f"pierde {dinero(-x)}", f"loses {dinero(-x)}") if redondo(x) else t("queda igual", "breaks even")
ganas = lambda x, al="": t(f"ganas {dinero(x)} más{al} {F['base']}", f"you earn {dinero(x)} more{al} {F['base']}") if redondo(x) and x > 0 else t(f"pierdes {dinero(-x)}{al}", f"you lose {dinero(-x)}{al}") if redondo(x) else t(f"quedas igual {F['base']}", f"you earn no more {F['base']}")
junta = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + t(" y ", ", and " if len(xs) > 2 else " and ") + xs[-1]


def al_periodo(K):
    p = K.txt("periodo", "trimestre" if K.que == "descuento" else "año", "quarter" if K.que == "descuento" else "year")
    return (("por " if p.endswith("a") else "al ") + p) if ES else "a " + p


def en_fecha(s):
    return minus(s) if re.match(r"(ahora|hoy|ya|desde|cuando|después|en|when|once|after|now|today|right|from|in|on|next)\b", s, re.I) else t("en ", "in ") + s


def quien(K):
    """Los nombres con los que se escribe: tu pieza, tu cliente y tu competidor."""
    u = K.txt("unidad", *{"rival": ("cliente", "customer")}.get(K.que, ("pieza", "unit")))
    lugar = K.txt("lugar", "lugar", "location")
    F["signo"] = MONEDAS.get(str(K.c.get("moneda") or "").upper(), "$")
    F["otro"] = K.que == "otro"                                                                     # ahí los datos llevan el nombre que quiera quien los escribe
    F["base"] = t("que si no subes", "than if you hold prices steady") if K.que == "costo" else t("que hoy", "than today")
    return dict(u=u, us=plural(u), cli=K.txt("cliente", "tu cliente", "your customer"), riv=K.txt("competidor", "tu competidor", "your competitor"), lug=lugar, lugs=plural(lugar), plan=K.txt("plan_nombre", "una versión básica", "a basic version"), a="a" if fem(u) else "o")


def valor(K, k, x):
    q = k.split(".")[-1]
    if K.que == "otro":
        return pct(x) if 0 < x < 1 else f"{x:,.0f}" if x == round(x) or abs(x) >= 1000 else f"{x:.3g}"
    if q == "traslado":
        return precio(x)
    if q in PARTES:
        return pct(x)
    if q == "iva":
        return pct(x)
    if q == "elasticidad":
        return f"{x:.2g}%"
    if q in ("volumen", "compraria", "vende", "cabe", "clientes", "nuevos", "nuevos_baja", "nuevos_igualas", "nuevos_plan", "lugares", "enfrente", "espera", "meses"):
        return cuantos(x) if x >= 1e4 or x == round(x) else f"{x:,.1f}"
    return dinero(x) if x >= 1e4 else precio(x)


def nombre(K, ks):
    """El nombre de un dato para quien lee la nota."""
    k = ks[0]
    p = k.split(".")
    if K.que == "otro":
        d = (K.c.get("datos") or {}).get(k)
        return str(d["nombre"]) if isinstance(d, dict) and d.get("nombre") else k.replace("_", " ")
    n = t(*NOMBRE.get(p[-1], (p[-1].replace("_", " "),) * 2))
    if len(ks) > 1:
        return n + t(", en todos los grupos", ", in every group")
    if p[0] in K.n and len(p) > 2:
        g = K.n[p[0]][int(p[1]) - 1]
        return f"{n}, {en_fecha(g)}" if p[0] == "fechas" else f"{minus(g)}" if p[0] == "descuentos" else f"{n}, {g}"
    if k.startswith("cliente_clave.cambiar"):
        return t("cambiar de proveedor, ", "switching supplier, ") + minus(K.n["cliente_clave.cambiar"][int(p[2]) - 1])
    return n + (f", {(K.c.get('cliente_clave') or {}).get('nombre') or t('cliente clave', 'key customer')}" if k == "cliente_clave.volumen" else "")


def op_nombre(K, R, clave_):
    """Cada opción como frase que también se lee después de «si»."""
    v, N = K.V, quien(K)
    o = next(x for x in R["opciones"] if x["clave"] == clave_)
    if K.que == "otro":
        return o["nombre"]
    if K.que == "descuento":
        venta = str(K.c.get("pago_pedido", "")).lower() in ("venta", "sale", "sales")
        vend = t(f"por {N['u']} vendid{N['a']}", f"per {N['u']} sold")
        return dict(acepta=t(f"Pagas los {precio(v['pide'])} {vend} a {precio(v['precio_prometido'])}", f"Pay the {precio(v['pide'])} {vend} at {precio(v['precio_prometido'])}") if venta else t(f"Das los {precio(v['pide'])} en factura", f"Give the {precio(v['pide'])} off invoice"),
                    ofrece=t(f"Pagas {precio(v['ofreces'])} {vend} a {precio(v['precio_condicion'])}", f"Pay {precio(v['ofreces'])} {vend} at {precio(v['precio_condicion'])}"), no=t("Dices que no", "Say no"))[clave_]
    if K.que == "costo":
        return t("No subes", "Hold your price steady") if clave_ == "no" else t(f"Subes {precio(v['sube_precio'])} ", f"Raise your price {precio(v['sube_precio'])} ") + en_fecha(K.n["fechas"][o["i"] - 1])
    return dict(plan=t(f"Vendes {N['plan']} a {precio(v.get('plan') or 0)}", f"Sell {N['plan']} at {precio(v.get('plan') or 0)}"), igualas=t(f"Igualas los {precio(v['precio_rival'])}", f"Match the {precio(v['precio_rival'])}"),
                otro=t(f"Bajas a {precio(v.get('otro_precio') or 0)}", f"Drop to {precio(v.get('otro_precio') or 0)}"), no=t("No haces nada", "Do nothing"))[clave_]


si_ = lambda s: t("si ", "if you ") + minus(s)


def responden(K, R, o):
    """Lo que contestan los otros a esa opción, como se lee en la tabla."""
    v, N, x = K.V, quien(K), o["va_rival"]
    r = o["rival"][x][0] if o["rival"] else None
    if K.que == "otro":
        return r or ""
    if K.que == "descuento":
        riv = May(N["riv"]) + dict(nada=t(" no hace nada", " does nothing"), iguala=t(" iguala el precio", " matches the price"), toma=t(" toma la promoción", " takes the promotion"))[r]
        if o["clave"] == "no":
            return riv
        cumple = o["cliente"][o["va_cliente"]][0] == "cumple"
        if not o["sirve"]:
            return May(N["cli"]) + t(" no acepta la oferta", " turns down the offer")
        return May(N["cli"]) + (t(f" baja el precio a {precio(o['precio'])}", f" cuts the price to {precio(o['precio'])}") if cumple else t(f" deja el precio cerca de {cerca(o['precio'])}", f" leaves the price near {cerca(o['precio'])}")) + ". " + riv
    if K.que == "costo":
        return t("Te quedas con el costo", "You absorb the cost") if r is None else May(N["riv"]) + dict(te_quita=t(" te quita clientes", " takes your customers"), sube=t(" también sube su precio", " raises prices too"))[r] + (t(f". Esperar cuesta {dinero(o['cuesta_esperar'])}", f". Waiting costs {dinero(o['cuesta_esperar'])}") if o["espera"] else "")
    return May(N["riv"]) + dict(baja=t(f" baja a {precio(v['precio_rival_baja'])}", f" drops to {precio(v['precio_rival_baja'])}"), se_queda=t(f" se queda en {precio(v['precio_rival'])}", f" stays at {precio(v['precio_rival'])}"))[r]


def cascada(K, R, final):
    """«$108 de lista − $4 por volumen − … = $39 por bolsa»."""
    v, N = K.V, quien(K)
    if "lista" in v and "precio_neto" not in v:
        de = lambda n: minus(n) if re.match(r"(por|de|for) ", n, re.I) or not ES else "de " + minus(n)
        s = precio(v["lista"]) + t(" de lista", " list price") + "".join(f" − {precio(x)} {de(n)}" for n, x in zip(K.n.get("descuentos", []), filas(v, "descuentos", "monto")))
    else:
        s = precio(neto(v)) + t(" que cobras", " you collect")
    s += f" − {precio(v['costo'])}{t(' de costo', ' cost')}"
    if K.que == "descuento":
        return t(f"De los {precio(v['precio_publico'])} que paga el consumidor te quedan {precio(final)}: ", f"Of the {precio(v['precio_publico'])} the shopper pays, you keep {precio(final)}: ") + s
    return f"{s} = {precio(final)} {t('por', 'per')} {N['u']}"


# ------------------------------------------------------------------ la nota: qué dice en cada situación
def mejor_de(quien_, primera=False):
    """El título de cada mejor respuesta. La primera de la nota la explica."""
    return t(f"Mejor respuesta {del_(quien_)}" + (", lo que más le conviene" if primera else ""), f"{May(quien_)}'s best response" + (", the move that leaves it best off" if primera else ""))


def dice_descuento(K, R, B):
    v, N, L = K.V, quien(K), R["limite"]
    ac, of, no = R["opciones"]
    d, Pc, P1, venta = v["ofreces"], v["precio_condicion"], v["precio_prometido"], str(K.c.get("pago_pedido", "")).lower() in ("venta", "sale", "sales")
    vend = t(f"por {N['u']} vendid{N['a']} a ", f"per {N['u']} sold at ")
    pedido, vend = vend + precio(P1), vend + precio(Pc)
    titulo = dict(ofrece=t(f"Paga {precio(d)} por cada {N['u']} vendid{N['a']} a {precio(Pc)}", f"Pay {precio(d)} for each {N['u']} sold at {precio(Pc)}") + ("" if venta else t(f", y no des los {precio(v['pide'])} en factura", f", and do not give the {precio(v['pide'])} off invoice")),
                  no=t("Di que no: con estas cifras, cualquier forma de pagar el descuento te deja menos", "Say no: on these figures, every way of paying the discount leaves you with less"),
                  acepta=t(f"Acepta los {precio(v['pide'])} {pedido if venta else 'en factura'}: es la opción que mejor resultado te deja de las tres", f"Accept the {precio(v['pide'])} {pedido if venta else 'off invoice'}: of the three options, it leaves you best off"))[B["clave"]]
    P = [(t("Margen de contribución, lo que te deja cada venta", "Contribution margin, what each sale leaves you"), cascada(K, R, R["queda"]) + "."),
         (t("Elasticidad, el porcentaje que cambia la venta si el precio cambia 1%", "Elasticity, the percentage volume shifts when the price changes 1%"), t(f"Es cercana a {R['e']:.1f}. Si el precio baja de {precio(v['precio_publico'])} a {precio(Pc)}, la venta sube {pct(R['alza'])} por el puro precio. Si {N['riv']} también baja, sube {pct(R['alza_iguala'])}.",
                                                                              f"It is close to {R['e']:.1f}. If the price drops from {precio(v['precio_publico'])} to {precio(Pc)}, sales rise {pct(R['alza'])} from price alone. If {N['riv']} drops its price too, they rise {pct(R['alza_iguala'])}."))]
    c = ac["cliente"]
    if venta:
        s = t(f"Con {precio(v['pide'])} {pedido}, {N['cli']} {gana(c[1][1])}.", f"With {precio(v['pide'])} {pedido}, {N['cli']} {gana(c[1][1])}.")
    elif c[ac["va_cliente"]][0] == "no_baja" and R["precio_baja"] > P1:
        s = t(f"Con {precio(v['pide'])} en factura, {al(N['cli'])} le conviene dejar el precio cerca de {cerca(R['precio_baja'])} y no en {precio(P1)}: {gana(c[0][1])}{t(' más que hoy', ' more than today') if redondo(c[0][1]) and c[0][1] > 0 else ''} en vez de {dinero(c[1][1])}.",
              f"With {precio(v['pide'])} off invoice, {N['cli']} is better off leaving the price near {cerca(R['precio_baja'])} instead of {precio(P1)}: it {gana(c[0][1])}{t(' más que hoy', ' more than today') if redondo(c[0][1]) and c[0][1] > 0 else ''} instead of {dinero(c[1][1])}.")
    else:
        s = t(f"Con {precio(v['pide'])} en factura, {al(N['cli'])} sí le conviene bajar el precio a {cerca(ac['precio'])}.", f"With {precio(v['pide'])} off invoice, {N['cli']} is better off cutting the price to {cerca(ac['precio'])}.")
    x, y = of["cliente"][1][1], R["sin_respuesta"]["ofrece"]
    s += t(f" Con {precio(d)} {vend} {gana(x)}", f" With {precio(d)} {vend} it {gana(x)}") + (t(f", aunque {N['riv']} te iguale", f", even if {N['riv']} matches you") if of["va_rival"] else "")
    s += t(", y solo cobra si baja el precio.", ", and it only gets paid if it cuts the price.") if of["va_cliente"] else t(", así que no lo va a aceptar.", ", so it will turn it down.")
    P.append((mejor_de(N["cli"], True), s))
    q, i = of["rival"]
    P.append((mejor_de(N["riv"]),
              t(f"Si el precio baja a {precio(Pc)} y {N['riv']} no hace nada, {gana(q[1])}. Si iguala tu promoción, {gana(i[1])}. ", f"If the price drops to {precio(Pc)} and {N['riv']} does nothing, it {gana(q[1])}. If it matches your promotion, it {gana(i[1])}. ")
              + (t(f"Cuenta con que te iguale; si no lo hiciera, tú ganarías {dinero(y[1])}.", f"Expect it to match you; if it did not, you would gain {dinero(y[1])}.") if of["va_rival"] and y[1] > 0 and redondo(y[1]) else t("Cuenta con que te iguale.", "Expect it to match you.") if of["va_rival"] else t("Lo más probable es que no haga nada.", "It will most likely do nothing."))
              + (t(f" Si dices que no, puede tomar la promoción, y eso te cuesta {dinero(-no['vale'])}.", f" If you say no, it can take the promotion and cost you {dinero(-no['vale'])}.") if no["vale"] < 0 else "")))
    hay = L["mas"] > max(L["menos"], 0)
    hay_piso = L["menos"] > 0
    lim = (t(f"El precio de reserva {del_(N['cli'])} es su límite: {tope(L['menos'], 1)} {vend}. Con menos, prefiere quedarse sin acuerdo. Ese límite ya cuenta lo demás que cada consumidor compra en la tienda. ", f"The reservation price for {N['cli']} is its limit: {tope(L['menos'], 1)} {vend}. Below that, it would rather have no deal. That limit already counts the other things each shopper buys. ") if hay_piso else "") + t(f"Tu límite es {tope(L['mas'], -1)}{'' if hay_piso else ' ' + vend}: con más, ganas menos que hoy. {'Los dos suponen' if hay_piso else 'Supone'} que {N['riv']} te iguala.", f"Your limit is {tope(L['mas'], -1)}{'' if hay_piso else ' ' + vend}: above that, you earn less than today. {'Both assume' if hay_piso else 'It assumes'} {N['riv']} matches you.")
    if not hay:
        lim = t(f"No hay un monto que les convenga a los dos: {N['cli']} necesita al menos {precio(max(L['menos'], 0))} {vend} y tú puedes dar hasta {precio(max(L['mas'], 0))}.", f"No amount works for both: {N['cli']} needs at least {precio(max(L['menos'], 0))} {vend} and you can give up to {precio(max(L['mas'], 0))}.")
    if B["clave"] == "ofrece":
        of_ = t(f"Ofrece {precio(d)} por cada {N['u']} que se venda a {precio(Pc)} o menos, y págalos con nota de crédito después de ver la venta. ", f"Offer {precio(d)} for each {N['u']} sold at {precio(Pc)} or less, and pay it by credit memo after you see the sales. ") + lim
        if not venta:
            of_ += t(f" Si das los mismos {precio(d)} en factura, {ganas(R['en_factura']['tu'])}.", f" If you give the same {precio(d)} off invoice, {ganas(R['en_factura']['tu'])}.")
        g = R["margen"]
        if g["ofrece"] < g["hoy"]:
            of_ += t(f" El margen {del_(N['cli'])} en este producto baja de {pct(g['hoy'])} a {pct(g['ofrece'])}: enséñales la cuenta en dinero al comprador y a su jefe.", f" The margin {N['cli']} earns on this product drops from {pct(g['hoy'])} to {pct(g['ofrece'])}, so show the buyer and their boss the total profit, not just the percentage.")
        if redondo(R["falta_margen"]):
            of_ += t(f" El convenio promete {pct(v['margen_prometido'])} de margen {al(N['cli'])}: si esa cláusula se queda, te puede cobrar otros {dinero(R['falta_margen'])}.", f" The agreement promises {N['cli']} a {pct(v['margen_prometido'])} margin: if that clause stays, it can bill you another {dinero(R['falta_margen'])}.")
    elif B["clave"] == "no":
        of_ = lim if not hay else t("Contesta que no y deja la puerta abierta. ", "Say no and leave the door open. ") + lim
    else:
        of_ = t("Acepta con fecha de término y con el precio en la tienda por escrito. ", "Accept with an end date and the shelf price in writing. ") + lim
    x = max(R["corte"], R["corte_cliente"])
    deten = t(f"la venta sube menos de {sube_(x)}, porque con menos {'pierdes tú' if x == R['corte'] else 'pierde ' + N['cli']}", f"sales rise less than {sube_(x)}, because below that {'you lose money' if x == R['corte'] else N['cli'] + ' loses money'}") if x < 5 else t("la venta no sube", "sales do not rise")
    return dict(titulo=titulo, pasos=P, oferta=of_, deten=deten if B["clave"] == "ofrece" else None)


def dice_costo(K, R, B):
    v, N, L, s = K.V, quien(K), R["limite"], K.V["sube_precio"]
    Fe, G = K.n["fechas"], K.n["grupos"]
    sub = K.txt("lo_que_subio", "el costo nuevo", "the new cost")
    fe = None if B["clave"] == "no" else en_fecha(Fe[B["i"] - 1])
    titulo = t("No subas el precio todavía: perderías más con los clientes que se van", "Hold your price steady for now: you would lose more on the customers who leave") if fe is None else t(f"Sube {precio(s)} por {N['u']} {fe}", f"Raise your price {precio(s)} per {N['u']} {fe}")
    e_ = R["irian_pct"] / (s / R["neto"])
    P = [(t("Margen de contribución, lo que te deja cada venta", "Contribution margin, what each sale leaves you"), cascada(K, R, R["queda_antes"]) + t(f". Con {sub} te quedan {precio(R['queda'])}.", f". With {sub} you are left with {precio(R['queda'])}.")),
         (t("Elasticidad, el porcentaje que cambia la venta si el precio cambia 1%", "Elasticity, the percentage volume shifts when the price changes 1%"), t(f"Si subes {precio(s)} y {N['riv']} no sube, se irían clientes que compran {cuantos(R['irian'], N['u'], N['us'])}, {pct(R['irian_pct'])} de tu venta: ", f"If you raise your price {precio(s)} and {N['riv']} holds steady, customers buying {cuantos(R['irian'], N['u'], N['us'])} would leave, {pct(R['irian_pct'])} of your sales: ")
          + junta([f"{g} {pct(x)}" for g, x in zip(G, filas(v, "grupos", "se_irian"))]) + t(f". Es una elasticidad de {e_:.1f}, si {N['riv']} puede surtirles.", f". That is an elasticity of {e_:.1f}, if {N['riv']} can supply them."))]
    x = []
    for o in R["opciones"][:-1]:
        q, h = o["rival"]
        x.append(May(en_fecha(Fe[o["i"] - 1])) + t(f" puede surtir {cuantos(o['cabe'], N['u'], N['us'])} más: {gana(q[1])} si te quita clientes y {dinero(h[1])} si también sube", f" it can take on another {cuantos(o['cabe'], N['u'], N['us'])}: it {gana(q[1])} if it takes your customers and {dinero(h[1])} if it raises prices too")
                 + (t(", así que sube contigo.", ", so it raises them with you.") if o["va_rival"] else
                    t(f", así que te los quita. Pierdes {dinero(o['van'] * R['queda'])} de los que se van y cobras {dinero((v['volumen'] - o['van']) * s)} más, solo a los que se quedan.", f", so it takes them. You lose {dinero(o['van'] * R['queda'])} from the ones who leave and collect {dinero((v['volumen'] - o['van']) * s)} more, only from the ones who stay.")))
    P.append((mejor_de(N["riv"]), " ".join(x)))
    k = R["clave"]
    kn = (K.c.get("cliente_clave") or {}).get("nombre") or t("tu cliente más grande", "your largest customer")
    if k:
        P.insert(2, (mejor_de(kn, True), t(f"{May(kn)} compra {cuantos(k['volumen'], N['u'], N['us'])}. Si {N['riv']} no sube, quedarse le cuesta {dinero(k['paga'])} más y cambiar de proveedor, {dinero(k['cambia'])}: ", f"{May(kn)} buys {cuantos(k['volumen'], N['u'], N['us'])}. If {N['riv']} does not raise prices, staying costs it {dinero(k['paga'])} more, and switching suppliers {dinero(k['cambia'])}: ")
                     + (t("le conviene quedarse.", "it is better off staying.") if k["paga"] < k["cambia"] else t("le conviene irse.", "it is better off leaving."))))
    lim = t(f"Tu límite es {tope(L['menos'], 1)}: con menos, no cubres lo que subió tu costo.", f"Your limit is {tope(L['menos'], 1)}: below that, you do not cover the higher cost.") + (t(f" El precio de reserva {del_(kn)} es su límite: {tope(L['mas'], -1)} arriba de lo que cobra {N['riv']}. Con más diferencia, le conviene cambiarse.", f" The reservation price for {kn} is its limit: {tope(L['mas'], -1)} above what {N['riv']} charges. With a bigger gap, it is better off switching.") if L["mas"] else "")
    if fe is None:
        solo = [G[i] for i in R["solo_a"]]
        of_ = lim + (t(f" Sí te conviene subirles a {junta(solo)}, donde se iría menos de {pct(R['corte'])} de la venta.", f" It does pay to raise the price for {junta(solo)}, where less than {pct(R['corte'])} of sales would leave.") if solo else "")
    else:
        of_ = t(f"Sube {precio(s)} {fe}, con el precio fijo hasta la fecha que escribas. ", f"Raise your price {precio(s)} {fe}, and keep it there until a date you put in writing. ") + lim
        x = B["vale"] - R["cuesta"]
        of_ += t(f" De los {dinero(B['vale'])}, {dinero(R['cuesta'])} pagan lo que subió el costo y {dinero(x)} son ganancia.", f" Of the {dinero(B['vale'])}, {dinero(R['cuesta'])} covers the higher cost and {dinero(x)} is net gain.") if x > 0 and redondo(x) else t(f" No alcanza a cubrir los {dinero(R['cuesta'])} que subió tu costo.", f" It does not cover the {dinero(R['cuesta'])} your cost went up.") if redondo(x) else ""
        if B["va_rival"]:
            of_ += t(f" Si {N['riv']} no sube, {ganas(B['rival'][0][2])}.", f" If {N['riv']} does not raise prices, {ganas(B['rival'][0][2])}.")
        T = R["opciones"][:-1]
        if len(T) > 1 and max(o["espera"] for o in T):                                              # las dos fechas, en los mismos meses
            W = f"{12 + max(o['espera'] for o in T):g}"
            if B["espera"]:
                of_ += t(f" Esperar te cuesta {dinero(B['cuesta_esperar'])}, el costo nuevo que pagas sin cobrarlo. Aun así, en", f" Waiting costs you {dinero(B['cuesta_esperar'])}, the new cost you pay without charging for it. Even so, over")
            else:
                of_ += t(" En", " Over")
            of_ += t(f" los mismos {W} meses, ", f" the same {W} months, ") + junta([(t("subir ", "raising prices ") if i == 0 else "") + en_fecha(Fe[o["i"] - 1]) + t(f" deja {dinero(o['junto'])}" if redondo(o['junto']) and o['junto'] > 0 else f" te hace perder {dinero(-o['junto'])}" if redondo(o['junto']) else " te deja igual", f" adds {dinero(o['junto'])}" if redondo(o['junto']) and o['junto'] > 0 else f" loses you {dinero(-o['junto'])}" if redondo(o['junto']) else " breaks even") for i, o in enumerate(T)]) + "."
        elif B["espera"]:
            of_ += t(f" Esperar te cuesta {dinero(B['cuesta_esperar'])}, porque pagas el costo nuevo sin cobrarlo.", f" Waiting costs you {dinero(B['cuesta_esperar'])}, because you pay the new cost without charging for it.")
    return dict(titulo=titulo, pasos=P, oferta=of_, deten=t(f"se va más de {baja_(R['corte'])} de lo que te compran esos clientes", f"you lose more than {baja_(R['corte'])} of what those customers buy") if fe else None)


def se_llena(K, R):
    """Si el competidor te quita clientes hoy y más adelante su planta se llena, la cuenta supone que el competidor no lo sabe. Hay que decirlo."""
    if K.que != "costo":
        return ""
    T, Fe, riv = R["opciones"][:-1], K.n["fechas"], quien(K)["riv"]
    for a in T:
        b = next((o for o in T if o["espera"] > a["espera"] and o["cabe"] < a["van"]), None)
        if b and not a["va_rival"]:
            x, y = en_fecha(Fe[a["i"] - 1]), en_fecha(Fe[b["i"] - 1])
            return t(f"La cuenta supone que {riv} no sabe que {y} va a estar llena. Si ya lo sabe, {x} no le conviene quitarte clientes, porque va a necesitar ese espacio, y subir {x} te dejaría {dinero(a['rival'][1][2])}. Pregúntales a tus clientes qué plazos de entrega les da.",
                     f"The calculation assumes {riv} does not know it will be full {y}. If it already knows, taking your customers {x} does not pay, because it will need that room, and raising prices {x} would leave you {dinero(a['rival'][1][2])}. Ask your customers what delivery times it gives them.")
    return ""


def dice_rival(K, R, B):
    v, N, L = K.V, quien(K), R["limite"]
    n, riv, lugs = cuantos(v["enfrente"]), N["riv"], N["lugs"]
    donde = t(f"solo en {'el' if n == '1' and not fem(N['lug']) else 'la' if n == '1' else 'las ' + n if fem(N['lug']) else 'los ' + n} {N['lug'] if n == '1' else lugs} con competidor enfrente", f"only in the {N['lug'] if n == '1' else n + ' ' + lugs} facing a competitor")
    titulo = dict(plan=t(f"Vende {N['plan']} a {precio(v.get('plan') or 0)}, {donde}", f"Sell {N['plan']} at {precio(v.get('plan') or 0)}, {donde}"), igualas=t(f"Iguala los {precio(v['precio_rival'])}, {donde}", f"Match the {precio(v['precio_rival'])}, {donde}"),
                  otro=t(f"Baja a {precio(v.get('otro_precio') or 0)}, {donde}", f"Drop to {precio(v.get('otro_precio') or 0)}, {donde}"), no=t("No muevas tu precio: responder te cuesta más que los clientes que se van", "Leave your price alone: responding costs you more than the customers who leave"))[B["clave"]]
    gente = lambda x: cuantos(x, N["u"], N["us"])
    va = lambda x, uno, varios: uno if cuantos(x) == "1" else varios                                # con una sola persona el verbo va en singular
    P = [(t("Margen de contribución, lo que te deja cada venta", "Contribution margin, what each sale leaves you"), cascada(K, R, R["queda"]) + t(" al mes.", " a month.")),
         (t("Elasticidad, el porcentaje de la venta que cambia con el precio", "Elasticity, the percentage of sales that shifts with price"), t(f"Si no haces nada, de {va(R['socios'], '', 'las ' if fem(N['u']) else 'los ')}{gente(R['socios'])} de cada {N['lug']} se {va(R['irian'], 'iría', 'irían')} {cuantos(R['irian'])}: ", f"If you do nothing, {cuantos(R['irian'])} of {va(R['socios'], '', 'the ')}{gente(R['socios'])} in each {N['lug']} would leave: ") + junta([f"{g} {pct(x)}" for g, x in zip(K.n["grupos"], R["partes"])]) + "."),
         (t(f"Incentivo {del_(riv)}, lo que necesita ganar", f"{May(riv)}'s incentive, what it needs to break even"), t(f"Para pagar su costo fijo necesita {gente(math.ceil(R['necesita'] - 1e-9))} por {N['lug']}. Si no haces nada llega a {cuantos(R['tiene'])}.", f"To pay its fixed cost it needs {gente(math.ceil(R['necesita'] - 1e-9))} per {N['lug']}. If you do nothing it reaches {cuantos(R['tiene'])}.") if R["necesita"] < 1e9 else t("Con ese precio no paga ni lo que cuesta atender.", "At that price it does not even cover the cost to serve."))]
    x = []
    for o in R["opciones"]:
        if o["clave"] in ("no", "otro") and o is not B:
            continue
        b, q = o["rival"]
        if o["va_rival"]:
            x.append(May(si_(op_nombre(K, R, o["clave"]))) + t(f", se queda en {precio(v['precio_rival'])}: {gana(q[1])}, y si baja, {gana(b[1])}.", f", it stays at {precio(v['precio_rival'])}: it {gana(q[1])}, and if it drops it {gana(b[1])}."))
        else:
            x.append(May(si_(op_nombre(K, R, o["clave"]))) + t(f", baja a {precio(v['precio_rival_baja'])}: {gana(b[1])}, y si se queda, {gana(q[1])}.", f", it drops to {precio(v['precio_rival_baja'])}: it {gana(b[1])}, and if it stays it {gana(q[1])}."))
    x.append(t(f"Es lo que le queda {al_periodo(K)} después de pagar su costo fijo.", f"Its figures are per {al_periodo(K)[2:]}, after paying its fixed cost."))
    P.append((mejor_de(riv, True), " ".join(x)))
    no = R["opciones"][-1]
    if B["clave"] == "plan":
        of_ = t(f"Cobra {precio(v['plan'])} y {donde}.", f"Charge {precio(v['plan'])}, {donde}.") + (t(f" Con menos de {tope(L['menos'], 1)}, {al(riv)} ya le conviene bajar.", f" Below {tope(L['menos'], 1)}, {riv} is better off dropping its price.") if L["menos"] and B["va_rival"] else "")
        of_ += t(f" De cada {N['lug']} se {va(B['se_van'], 'iría', 'irían')} {gente(B['se_van'])} en vez de {cuantos(R['irian'])}, y {cuantos(B['toman'])} se {va(B['toman'], 'pasaría', 'pasarían')} a esta versión.", f" Each {N['lug']} would lose {gente(B['se_van'])} instead of {cuantos(R['irian'])}, and {cuantos(B['toman'])} would move to this version.")
        if v["lugares"] > v["enfrente"]:
            of_ += t(f" Si la ofreces en {'las' if fem(N['lug']) else 'los'} {cuantos(v['lugares'])} {lugs}, {ganas(R['en_todos'])}.", f" Offer it in all {cuantos(v['lugares'])} {lugs} and {ganas(R['en_todos'])}.")
        if B["va_rival"]:
            of_ += t(f" Si {riv} baja de todos modos, {ganas(B['rival'][0][2])}.", f" If {riv} drops anyway, {ganas(B['rival'][0][2])}.")
    elif B["clave"] == "no":
        of_ = t("Deja tu precio como está y cuida a los clientes que más margen te dejan.", "Leave your price where it is and take care of your most profitable customers.")
    else:
        of_ = t(f"Baja {donde} y con fecha de término.", f"Drop the price {donde}, with an end date.") + (t(f" Si bajas en {'tod' + ('a' if fem(N['lug']) else 'o') + 's'}, {ganas(R['igualar_todos'])}.", f" If you drop it everywhere, {ganas(R['igualar_todos'])}.") if B["clave"] == "igualas" and v["lugares"] > v["enfrente"] else "")
    deten = t(f"cada {N['lug']} pierde más de {dinero(R['corte'])} al mes, que es lo que perderías sin hacer nada", f"each {N['lug']} loses more than {dinero(R['corte'])} a month, which is what you would lose by doing nothing") if R["corte"] > 0 and B["clave"] != "no" else None
    return dict(titulo=titulo, pasos=P, oferta=of_, deten=deten)


def dice_otro(K, R, B):
    P = [(str(x.get("nombre") or ""), str(x.get("texto") or "")) for x in K.c.get("explica") or []]
    for o, c in zip(R["opciones"], K.c.get("opciones") or []):
        x = (c.get("respuestas") or [c])[o["va_rival"]]
        f = lambda s: re.sub(r"\s*([*/+−-])\s*", lambda m: f" {m[1].replace('*', '×').replace('/', '÷').replace('-', '−')} ", str(s)).replace("_", " ").strip()
        g = lambda s, y: (f"{f(s)} = " if re.search(r"[^\W\d]", str(s)) else "") + dinero(y) + "."           # una cuenta con nombres se enseña; un número solo, no
        P.append((o["nombre"], t("Tú: ", "You: ") + g(x.get("ganas_tu"), o["vale"]) + (t(" El otro: ", " The other side: ") + g(x["gana_el"], o["rival"][o["va_rival"]][1]) if x.get("gana_el") not in (None, "") else "")))
    return dict(titulo=B["nombre"], pasos=P, oferta=str(K.c.get("oferta_texto") or ""), deten=None)


DICE = dict(descuento=dice_descuento, costo=dice_costo, rival=dice_rival, otro=dice_otro)


DOCE = lambda: t(" en los doce meses después de subir", " in the twelve months after the increase")


def resumen(K, R, B):
    """Lo que deja la opción escogida y con qué se compara."""
    otras = sorted((o for o in R["opciones"] if o is not B and o["sirve"]), key=lambda o: -o["vale"])
    nada = next((o for o in otras if o["clave"] == "no"), None)
    x = nada or (otras[0] if otras else None)
    cual = May(si_(op_nombre(K, R, B["clave"]))) if K.que != "otro" else t(f"Con «{B['nombre']}»", f"With “{B['nombre']}”")
    s = f"{cual}, {ganas(B['vale'], DOCE() if K.que == 'costo' else ' ' + al_periodo(K))}"
    if K.que != "costo" and B["vale"] < 0 and redondo(B["vale"]):
        s += t(" contra lo que ganas hoy", " compared with what you earn today")
    if K.que == "costo" and nada:
        s += ""
    elif K.que == "costo":
        s = t(f"Si subes {precio(K.V['sube_precio'])}, ", f"If you raise your price {precio(K.V['sube_precio'])}, ") + ganas(x["vale"], DOCE()) if x else s
    elif x:
        s += ("; " + si_(op_nombre(K, R, x["clave"])) if K.que != "otro" else t(f"; con «{x['nombre']}»", f"; with “{x['nombre']}”")) + ", " + ganas(x["vale"])
    s += "."
    if B["vale"] < 0 and B["clave"] != "no" and x and redondo(B["vale"] - x["vale"]):
        s += t(f" No evita toda la pérdida, pero la reduce en {dinero(B['vale'] - x['vale'])}.", f" It does not avoid the whole loss, but it cuts it by {dinero(B['vale'] - x['vale'])}.")
    b = next((o for o in R["opciones"] if "junto" in o and o["junto"] < B.get("junto", 0) and o["vale"] > B["vale"] and o["clave"] != "no"), None)
    if b:
        s += t(f" {May(si_(op_nombre(K, R, b['clave'])))} ganarías más cada año, pero los meses de espera no lo pagan.", f" {May(si_(op_nombre(K, R, b['clave'])))} you would earn more each year, but not enough to pay for the wait.")
    return s


def dudas(K, R, B, M):
    """Los supuestos que cambian la decisión, y si ninguno la cambia, cuál está más cerca."""
    out, usados = [], set()
    F_ = sorted((m for m in M["filas"] if m["clase"] != "leido" and m["voltea"]), key=lambda m: round(abs(math.log(m["voltea"])), 6))

    def frase(m, sola=True):
        k, sube = m["ks"][0], m["voltea"] > 1
        otra = t("conviene más «", "“") + op_nombre(K, R, m["quien"]) + t("»", "” is better")
        if m["rechaza"]:
            otra = t(f"{quien(K)['cli']} ya no acepta {precio(K.V['ofreces'])} y tendrías que ofrecer más", f"{quien(K)['cli']} no longer accepts {precio(K.V['ofreces'])} and you would have to offer more")
        if len(m["ks"]) > 1:
            x = pct(abs(m["voltea"] - 1))
            return t(f"{May(nombre(K, m['ks']))}: si es {x} {'más alta' if sube else 'más baja'} que el supuesto, {otra}.", f"{May(nombre(K, m['ks']))}: if it is {x} {'higher' if sube else 'lower'} than assumed, {otra}.") if sola else \
                t(f"«{nombre(K, m['ks'])}»: tendría que ser {x} {'más alta' if sube else 'más baja'} que el supuesto", f"“{nombre(K, m['ks'])}”: it would have to be {x} {'higher' if sube else 'lower'} than assumed")
        x, y = valor(K, k, K.V[k]), valor(K, k, topa(k, K.V[k] * m["voltea"], K.V))
        return t(f"{May(nombre(K, m['ks']))}: el supuesto es {x}. Si {'pasa' if sube else 'baja'} de {y}, {otra}.", f"{May(nombre(K, m['ks']))}: the assumption is {x}. {'Above' if sube else 'Below'} {y}, {otra}.") if sola else \
            t(f"«{nombre(K, m['ks'])}»: el supuesto es {x} y tendría que {'pasar' if sube else 'bajar'} de {y}", f"“{nombre(K, m['ks'])}”: the assumption is {x} and it would have to go {'above' if sube else 'below'} {y}")
    for m in F_:
        g = {k.split(".")[-1] for k in m["ks"] if k.startswith("grupos")}
        if m["cambia"] and not usados & g:
            out.append(frase(m))
            usados |= g
    if not [m for m in M["filas"] if m["clase"] != "leido"]:
        return [], False
    cero = min((m for m in M["filas"] if m["clase"] != "leido" and m["cero"]), key=lambda m: round(abs(math.log(m["cero"])), 6), default=None)
    c = ""
    if cero:
        k = cero["ks"][0]
        y = valor(K, k, topa(k, K.V[k] * cero["cero"], K.V)) if len(cero["ks"]) == 1 else ("+" if cero["cero"] > 1 else "−") + pct(abs(cero["cero"] - 1))
        c = t(f"Con «{nombre(K, cero['ks'])}» en {y}, la opción escogida ya deja lo mismo {F['base']}.", f"With “{nombre(K, cero['ks'])}” at {y}, the chosen option leaves you no more {F['base']}.")
    m = next((m for m in M["filas"] if m["clase"] != "leido" and m["otra"] and len(m["ks"]) == 1 and not m["cambia"]), None)
    if m and K.que != "otro":
        k = m["ks"][0]
        x = next(o for o in corre(K, dict(K.V, **{k: topa(k, K.V[k] * m["otra"], K.V)}), False)["opciones"] if o["clave"] == B["clave"])
        if abs(x["vale"] - B["vale"]) > .05 * max(abs(B["vale"]), 1):
            c += (" " if c else "") + t(f"La respuesta de los otros sí puede cambiar: con «{nombre(K, m['ks'])}» en {valor(K, k, topa(k, K.V[k] * m['otra'], K.V))}, {ganas(x['vale'])}.", f"What the others do can change, though: with “{nombre(K, m['ks'])}” at {valor(K, k, topa(k, K.V[k] * m['otra'], K.V))}, {ganas(x['vale'])}.")
    if not out:
        s = t("Aunque cualquiera de los supuestos suba o baje 20%, la decisión no cambia.", "Even if any one of the assumptions goes up or down 20%, the decision does not change.")
        if F_:
            s += t(" El que está más cerca de cambiarla es ", " The closest to changing it is ") + frase(F_[0], False) + "."
        j = M["juntos"]
        if j and not j["gana"]:
            s += t(" Si todos salen mal al mismo tiempo, conviene más «", " If all of them go wrong at once, “") + op_nombre(K, R, j["quien"]) + t("».", "” is better.")
        out = [s]
        return out + ([c] if c else []), False
    return out + ([c] if c else []), True


# ------------------------------------------------------------------ la nota de una hoja
CSS = """@page{size:letter;margin:12mm 15mm}*{box-sizing:border-box}body{font:10pt/1.36 -apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#15202b;margin:0 auto;max-width:186mm;padding:14px}
h1{font-size:16.5pt;line-height:1.18;margin:3px 0 6px}h2{font-size:10.5pt;margin:11px 0 3px;color:#0b5cad}p{margin:0 0 4px}.arriba{color:#55606b;font-size:9pt}.res{font-size:11pt}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:4px 8px 4px 0;border-bottom:1px solid #d9dee3}th{font-size:8.5pt;color:#55606b;font-weight:600}td.n,th.n{text-align:right;white-space:nowrap;padding-right:0}
tr.si td{background:#e8f1fb;font-weight:650}tr.si td:first-child{padding-left:6px}ul{margin:2px 0;padding-left:17px}li{margin:0 0 3px}b.l{font-weight:650}.pie{margin-top:9px;color:#55606b;font-size:8.5pt}
.hoja2{break-before:page;page-break-before:always;margin-top:26px}.hoja2 table{font-size:8.7pt}@media print{body{padding:0;max-width:none;zoom:.9}.hoja2{margin-top:0}}@media(max-width:560px){body{font-size:12pt}table{font-size:10.5pt}}"""


def hoy_es():
    M = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split() if ES else "January February March April May June July August September October November December".split()
    d = datetime.date.today()
    return t(f"{d.day} de {M[d.month - 1]} de {d.year}", f"{M[d.month - 1]} {d.day}, {d.year}")


def hueco(H, es, en):
    H.append(t(es, en))
    return f"[{t(es, en)}]"


def arma_nota(K, R, B, M):
    """Regresa el HTML, las mismas frases en texto y lo que no cupo o quedó entre corchetes."""
    v, N = K.V, quien(K)
    D, H, fuera = DICE[K.que](K, R, B), [], []
    e = lambda s: html.escape(str(s), quote=False)
    titulo = str(K.c.get("titulo") or D["titulo"])
    preliminar, voltea = dudas(K, R, B, M)[1], None
    arriba = " · ".join(x for x in (K.c.get("empresa"), K.c.get("producto"), str(K.c.get("fecha") or hoy_es())) if x)
    res = resumen(K, R, B)
    ops = sorted(R["opciones"], key=lambda o: (-o["vale"] if o["sirve"] else math.inf))
    filas_ = [(op_nombre(K, R, o["clave"]), responden(K, R, o), dinero(o["vale"]) if o["sirve"] else t("no aplica", "n/a"), o is B) for o in ops]
    p = K.c.get("prueba") or {}
    deten = p.get("detener") or D["deten"]
    if p.get("texto"):
        prueba = str(p["texto"])
    elif B["clave"] == "no" and not p.get("detener"):
        prueba, m = None, next((m for m in M["filas"] if len(m["ks"]) > 1 and m["ks"][0].endswith("se_van") and (m["voltea"] or 0) > 1), None)
        if m:                                                                                       # no hay nada que probar, pero sí un número que vigilar
            n_ = cuantos(round(corre(K, dict(K.V, **{k: topa(k, K.V[k] * m["voltea"], K.V) for k in m["ks"]}), False)["irian"]), N["u"], N["us"])      # un grupo que ya perdió a todos no pierde más
            prueba = t(f"Cuenta cuántos se van en total. Si pasan de {n_} por {N['lug']}, vuelve a hacer esta cuenta, porque ya conviene más «{op_nombre(K, R, m['quien'])}».", f"Keep track of how many leave in total. If losses pass {n_} per {N['lug']}, run these numbers again, because “{op_nombre(K, R, m['quien'])}” becomes the better option.")
    else:
        donde, dura, dec = (p.get(q) for q in ("donde", "dura", "decide"))
        donde, dura, dec = donde or hueco(H, "dónde: pocos lugares o clientes", "where: a few locations or customers"), dura or hueco(H, "cuánto tiempo", "how long"), dec or hueco(H, "quién decide", "who decides")
        deten = deten or hueco(H, "qué resultado la detiene", "what result stops it")
        con = K.que in ("costo", "otro")
        prueba = t(f"Pruébala {'con' if con else 'en'} {donde} durante {dura}.", f"Test it {'with' if con else 'in'} {donde} for {dura}.")
        prueba += (" " + May(str(p["aviso"])).rstrip(".") + "." if p.get("aviso") else "")
        if K.que != "otro":
            c = dict(descuento=t("tiendas parecidas", "similar stores"), costo=t("clientes parecidos", "similar customers")).get(K.que) or t(f"{N['lugs']} parecid{'a' if fem(N['lug']) else 'o'}s", f"similar {N['lugs']}")
            prueba += t(f" Compara con tu grupo de control: {c} donde no cambies nada.", f" Compare with your control group: {c} where you change nothing.").replace("clientes parecidos donde no cambies", "clientes parecidos a los que no les cambies").replace("similar customers where you change nothing", "similar customers whose price stays the same")
        prueba += t(f" Detenla si {deten}. {May(dec)} toma esa decisión.", f" Stop if {deten}. {May(dec)} makes that call.")
    faltan = dudas(K, R, B, M)[0][:3]
    fuera += dudas(K, R, B, M)[0][3:]
    faltan += [x for x in [se_llena(K, R)] if x]
    pide = [f"{May(str(f.get('dato')))}" + (f". {May(str(f['decide_que'])).rstrip('.')}." if f.get("decide_que") else ".") + (t(f" Pregúntale a {f['a_quien']}.", f" Ask {f['a_quien']}.") if f.get("a_quien") else "") for f in K.c.get("faltan") or [] if f.get("dato")]
    choca = [str(x.get("texto")).rstrip(".") + (f" ({x['fuente']})." if x.get("fuente") else ".") for x in K.c.get("contradicciones") or [] if x.get("texto")]
    cabe, caben = (1, 2) if se_llena(K, R) else (3, 3)                                                              # para que la nota siga en una hoja
    fuera += pide[cabe:] + choca[caben:]
    T = [arriba, titulo, res]
    h = f'<p class="arriba">{e(arriba)}</p><h1>{e(titulo)}</h1><p class="res">{e(res)}</p><h2>{t("Equilibrio: tus opciones, ya con la respuesta de todos", "Equilibrium: your options, once everyone has responded")}</h2>'
    h += f'<table><tr><th>{t("Qué haces", "What you do")}</th><th>{t("Qué responden", "How they respond")}</th><th class="n">{t("Contra no subir, en doce meses", "Versus holding steady, 12 months") if K.que == "costo" else t("Contra hoy, ", "Versus today, ") + al_periodo(K)}</th></tr>' + "".join(f'<tr{" class=si" if x else ""}><td>{e(a)}</td><td>{e(b)}</td><td class="n">{e(c)}</td></tr>' for a, b, c, x in filas_) + "</table>"
    T += [" | ".join(f[:3]) for f in filas_]
    h += f'<h2>{t("La cuenta", "The numbers")}</h2>' + "".join(f'<p><b class="l">{e(a)}.</b> {e(b)}</p>' for a, b in D["pasos"])
    T += [f"{a}. {b}" for a, b in D["pasos"]]
    for a, b in ((t("Oferta y precio de reserva", "Offer and reservation price") if K.que in ("descuento", "costo") else t("La oferta y sus límites", "The offer and its limits"), D["oferta"]), (t("Decisión y prueba piloto", "Decision and pilot test"), prueba)):
        if b:
            h += f"<h2>{a}</h2><p>{e(b)}</p>"
            T.append(f"{a}. {b}")
    for a, L in ((t("Lo que falta saber", "What you still need to know"), faltan + pide[:cabe]), (t("Lo que no cuadra en los documentos", "What does not match in the documents"), choca[:caben])):
        if L:
            h += f"<h2>{a}</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in L) + "</ul>"
            T += [a] + L
    moneda = {"MXN": t("pesos mexicanos", "Mexican pesos"), "USD": t("dólares de Estados Unidos", "US dollars"), "EUR": "euros", "COP": t("pesos colombianos", "Colombian pesos"), "CLP": t("pesos chilenos", "Chilean pesos"), "ARS": t("pesos argentinos", "Argentine pesos"), "CAD": t("dólares canadienses", "Canadian dollars"), "PEN": t("soles", "soles")}.get(str(K.c.get("moneda") or "").upper())
    pie = t(f"Montos en {moneda or 'tu moneda'}, antes de costos fijos e impuestos. Uso interno: esta hoja dice hasta dónde puedes ceder.", f"All amounts are {'in ' + moneda + ', ' if moneda else ''}before fixed costs and taxes. Internal use only: this summary shows how far you can go.")
    if K.c.get("competidor") or K.que == "rival":
        pie += t(" Con el competidor no se habla de precios: es ilegal.", " Never discuss prices with the competitor: it is illegal.")
    h += f'<p class="pie">{e(pie)}</p>'
    T.append(pie)
    como = dict(leido=t("Leído", "Read"), supuesto=t("Supuesto", "Assumed"), nada=t("Sin origen", "No source"))
    orden = dict(supuesto=0, nada=1, leido=2)
    datos = [(May(nombre(K, [k])), valor(K, k, v[k]) + (" = " + str(o[2]).replace("*", " × ").replace("/", " ÷ ").replace("-", " − ") if o[2] else ""), como[o[0]], o[1]) for k, o in sorted(K.O.items(), key=lambda x: orden.get(x[1][0], 3)) if o[0] in como]
    h += f'<section class="hoja2"><h2>{t("De dónde sale cada dato", "Where each figure comes from")}</h2><table><tr><th>{t("Dato", "Figure")}</th><th>{t("Valor", "Value")}</th><th></th><th>{t("Documento y renglón, o cómo se estimó", "Document and line, or how it was estimated")}</th></tr>' + "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in f) + "</tr>" for f in datos) + "</table></section>"
    return f'<!doctype html><html lang="{t("es-MX", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titulo)}</title><style>{CSS}</style></head><body>{h}</body></html>\n', T, H, fuera


# ------------------------------------------------------------------ lo que no cuadra
def revisa(K):
    """[(grave, mensaje)]: lo grave detiene la cuenta."""
    v, A, N = K.V, [], quien(K)
    mal = lambda es, en, grave=False: A.append((grave, t(es, en)))
    if not K.c.get("moneda"):
        mal("Falta indicar en qué moneda están los montos. Llena `moneda` (por ejemplo, MXN o USD).", "The currency for the amounts is missing. Set `currency` (for example, MXN or USD).")
    for k in ("grupos", "fechas", "cliente_clave"):
        if k in (K.c.get("datos") or {}):
            mal(f"`{k}` está dentro de `datos` y va afuera, al mismo nivel.", f"`{clave(k)}` is inside `data`; it goes outside, at the same level.", True)
    for k in K.falta:
        mal(f"Falta `{k}`: {nombre(K, [k])}. Pídelo, o estímalo y escribe cómo en `supuesto`.", f"`{clave(k)}` is missing: {nombre(K, [k])}. Ask for it, or estimate it and say how in `assumed`.", True)
    for k, o in K.O.items():
        if o[0] == "nada":
            mal(f"`{k}` no dice de dónde sale. Agrega `de` (documento y renglón) o `supuesto` (cómo lo estimaste).", f"`{clave(k)}` has no source. Add `from` (document and line) or `assumed` (how you estimated it).")
        if k.split(".")[-1] in PARTES and K.que != "otro" and not 0 <= v[k] <= 1:
            mal(f"`{k}` es una parte y va de 0 a 1: escribe 0.60 o \"60%\", no {v[k]:g}.", f"`{clave(k)}` is a share from 0 to 1: write 0.60 or \"60%\", not {v[k]:g}.", True)
    if K.falta or any(g for g, _ in A) or K.que == "otro":
        O = [o for o in K.c.get("opciones") or [] if o.get("tu") and all(x.get("ganas_tu") is not None for x in o.get("respuestas") or [o])] if K.que == "otro" else []
        if K.que == "otro" and (len(O) < 2 or len(O) < len(K.c["opciones"])):
            mal("Escribe por lo menos dos `opciones`. Cada una lleva `tu` y sus `respuestas`, y cada respuesta, cuánto `ganas_tu`.", "Write at least two `options`. Each one needs `you` and its `answers`, and each answer needs `you_gain`.", True)
        return A
    n = neto(v)
    if n <= v["costo"]:
        mal(f"Lo que cobras ({precio(n)}) no cubre lo que cuesta una venta más ({precio(v['costo'])}). Revisa que el costo no traiga gastos fijos.", f"What you collect ({precio(n)}) does not cover the cost of one more sale ({precio(v['costo'])}). Check that the cost has no overhead in it.", True)
    if "lista" in v and "precio_neto" in v:
        x = v["lista"] - sum(filas(v, "descuentos", "monto"))
        if abs(x - n) > .005 * n:
            mal(f"La lista menos los descuentos da {precio(x)} y `precio_neto` dice {precio(n)}. La cuenta usa {precio(n)}.", f"List price minus discounts gives {precio(x)} and `net_price` says {precio(n)}. The calculation uses {precio(n)}.")
    if K.que == "descuento":
        i = 1 + v["iva"]
        if v["precio_publico"] / i <= n:
            mal(f"El precio en la tienda sin IVA ({precio(v['precio_publico'] / i)}) no es mayor que lo que cobras ({precio(n)}).", f"The shelf price before tax ({precio(v['precio_publico'] / i)}) is not above what you collect ({precio(n)}).", True)
        if K.O.get("iva", ("fijo",))[0] == "fijo":
            mal("No dice si el precio en la tienda trae IVA. La cuenta supone que no: si lo trae, pon `iva` en 0.16.", "It does not say whether the shelf price includes VAT or sales tax. The calculation assumes it does not: if it does, set `vat`.")
        for q in ("precio_prometido", "precio_condicion"):
            if v[q] >= v["precio_publico"]:
                mal(f"`{q}` ({precio(v[q])}) no baja el precio de hoy ({precio(v['precio_publico'])}).", f"`{clave(q)}` ({precio(v[q])}) is not below today's price ({precio(v['precio_publico'])}).", True)
        if not .02 <= v["traslado"] <= .97:
            mal(f"`traslado` va de 0.02 a 0.97; dice {v['traslado']:g}.", f"`pass_through` goes from 0.02 to 0.97; it says {v['traslado']:g}.", True)
        if "elasticidad" in v and not 1 < v["elasticidad"] <= 8:
            mal(f"`elasticidad` dice {v['elasticidad']:g}. Lo normal va de 1.5 a 5: con 1 o menos la cadena ya tendría que haber subido su precio.", f"`elasticity` says {v['elasticidad']:g}. The normal range is 1.5 to 5: at 1 or less the chain would already have raised its price.", v["elasticidad"] <= 0)
        if not any(g for g, _ in A):
            R = descuento(v, K)
            L = R["limite"]
            if K.propuso and L["mas"] > max(L["menos"], 0):
                mal(f"No escribiste `ofreces`. El guion propone {precio(v['ofreces'])} por pieza vendida a {precio(v['precio_condicion'])}, a la mitad entre el precio de reserva {del_(N['cli'])} y tu límite.", f"You did not set `offer`. The script proposes {precio(v['ofreces'])} per unit sold at {precio(v['precio_condicion'])}, halfway between the reservation price for {N['cli']} and your limit.")
            elif not K.propuso and not L["menos"] <= v["ofreces"] <= L["mas"]:
                mal(f"Tu oferta de {precio(v['ofreces'])} está fuera de los límites: va de {tope(L['menos'], 1)} a {tope(L['mas'], -1)}.", f"Your offer of {precio(v['ofreces'])} is outside the limits: they run from {tope(L['menos'], 1)} to {tope(L['mas'], -1)}.")
            if "alza" in v and .06 < R["e"] <= 1:
                mal(f"Con esa alza, la venta casi no responde al precio (elasticidad {R['e']:.2g}). Bajar el precio no se paga: revisa la medición antes de ofrecer algo.", f"With that lift, sales barely respond to price (elasticity {R['e']:.2g}). A price cut does not pay for itself: check the measurement before you offer anything.")
            if "alza" in v and not .06 < R["e"] < 19:
                mal("El alza que mediste no es posible con esa baja de precio. Revisa que solo traiga lo que provocó el precio.", "The lift you measured is not possible with that price cut. Check that it only includes what price caused.")
    if K.que == "costo":
        s = sum(filas(v, "grupos", "volumen"))
        if abs(s - v["volumen"]) > .02 * v["volumen"]:
            mal(f"Los grupos suman {cuantos(s)} y `volumen` dice {cuantos(v['volumen'])}. Busca cuál está mal y dilo en la nota.", f"The groups add up to {cuantos(s)} and `volume` says {cuantos(v['volumen'])}. Find out which is wrong and say so in the note.")
        if n - v["costo"] - v["sube_costo"] <= 0:
            mal("Con el costo nuevo ya pierdes en cada venta. No subir no es una opción: agrega una fecha más cercana.", "With the new cost you already lose on every sale. You cannot leave your price where it is: add an earlier date.")
        if v["sube_precio"] < v["sube_costo"]:
            mal(f"Subes {precio(v['sube_precio'])} y tu costo subió {precio(v['sube_costo'])}: no lo cubres.", f"You raise {precio(v['sube_precio'])} and your cost went up {precio(v['sube_costo'])}: you do not cover it.")
        x = se_pasa(K, costo(v), v)
        if x:
            mal(f"Con {precio(v['sube_precio'])}, {x}.", f"At {precio(v['sube_precio'])}, {x}.")
        if not v.get("cliente_clave.volumen") or not K.n.get("cliente_clave.cambiar"):
            mal("Falta `cliente_clave`: sin lo que le cuesta cambiar de proveedor no hay un tope para el aumento.", "`key_customer` is missing: without what it costs it to switch suppliers there is no ceiling for the increase.")
        for i, o in enumerate(K.n["fechas"], 1):
            if v[f"fechas.{i}.cabe"] >= v["volumen"]:
                mal(f"En {o}, al competidor le cabe toda tu venta. Revisa las unidades: lo que cabe va igual que `volumen`, por año.", f"In {o}, the competitor could take on all your sales. Check the units: what it can take goes in the same terms as `volume`, per year.")
    if K.que == "rival":
        if v["precio_rival"] >= n:
            mal(f"El competidor cobra {precio(v['precio_rival'])} y tú {precio(n)}: no es más barato.", f"The competitor charges {precio(v['precio_rival'])} and you charge {precio(n)}: it is not cheaper.", True)
        if v["precio_rival_baja"] >= v["precio_rival"]:
            mal("`precio_rival_baja` tiene que ser menor que `precio_rival`.", "`competitor_low_price` must be below `competitor_price`.", True)
        if v.get("plan") and not v["costo"] < v["plan"] < n:
            mal(f"La versión básica ({precio(v['plan'])}) tiene que costar menos que tu precio ({precio(n)}) y más que tu costo ({precio(v['costo'])}).", f"The basic version ({precio(v['plan'])}) must be below your price ({precio(n)}) and above your cost ({precio(v['costo'])}).", True)
        elif v.get("plan") and v["plan"] < v["precio_rival"]:
            mal("Tu versión básica cuesta menos que el competidor. Revisa si hace falta: lo normal es quedar un poco arriba.", "Your basic version costs less than the competitor. Check whether you need to: a little above is normal.")
        if not v.get("plan"):
            mal("No escribiste `plan`, el precio de una versión básica. Sin él, la nota solo compara igualar con no hacer nada.", "You did not set `plan_price`, the price of a basic version. Without it the note only compares matching with doing nothing.")
        if v["enfrente"] > v["lugares"]:
            mal("Hay más lugares con el competidor enfrente que lugares en total.", "There are more places facing the competitor than places in total.", True)
    return A


# ------------------------------------------------------------------ medir ventas pasadas
SENAS = dict(fecha=r"fecha|semana|mes\b|dia\b|date|week|month|day\b|period", lugar="tienda|store|sucursal|club|plantel|school|cliente|customer|account|location|branch|punto de venta|shop",
             unidades="unidades|piezas|pzas|cantidad|units|qty|quantity|cajas|bolsas|boxes|bags|socios|members|alumnos|students|volumen|volume|vendid|sold", precio="precio|price|pvp|etiqueta", exhibicion="exhib|cabecera|isla|display|endcap|end cap",
             inventario="existencia|inventario|stock|on hand|on-hand|inventory", grupo=r"grupo|segmento|giro|canal|tipo|programa|plan\b|group|segment|industry|program|type|sector|zona|region")
CAMPOS = dict(fecha="date", lugar="place", unidades="units", precio="price", exhibicion="display", inventario="stock", grupo="group")
pelon = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().replace("_", " ")).strip()


# Una cifra se lee igual aquí que en la app. Con los dos signos, el último es el decimal y el otro separa miles. Solo comas: en grupos de tres son miles, y una sola con otra cantidad de cifras es decimal. Un solo punto es decimal; dos o más son miles.
DOS_LECTURAS, MILES = re.compile(r"[1-9]\d{0,2}[.,]\d{3}"), re.compile(r"[1-9]\d{0,2}([.,])\d{3}(\1\d{3})*")


def signo_decimal(s):
    """Con qué signo separa los decimales esta cifra, o "" si se puede leer de dos maneras: 1,234 y 1.234."""
    c, p = s.count(","), s.count(".")
    if c and p:
        return "," if s.rfind(",") > s.rfind(".") else "."
    if c > 1 or p > 1:
        return "." if c else ","
    return "" if DOS_LECTURAS.fullmatch(s) else "," if c else "."


def cifra(s):
    """La cifra sin signo de pesos ni unidades, y si es negativa."""
    s = re.sub(r"[^\d.,()-]", "", str("" if s is None else s).replace("−", "-"))
    return s.strip("()-").rstrip(".,"), s.startswith("(") or s.startswith("-")


def escala(s):
    """Por cuánto se multiplica la cifra: «2.4 millones» y «12 mil», como en la app. None si no se sabe qué dice: «2 billones», «3 m», «10 de 12», «12/10»."""
    s = pelon(str(s).replace("’", "'"))
    if re.search(r"\d\D*[a-z/']\D*\d", s):
        return None
    w, k = re.sub(r"[^a-z]+", " ", re.sub(r".*\d", "", s)).split() + ["", ""], 1
    if w[0] in ("mil", "thousand", "k"):
        w, k = w[1:] + [""], 1000
    if w[0] in ("millones", "millon", "million", "millions", "mdp"):
        return k * 1000000
    return None if w[0] in ("mm", "mill", "millares", "bn", "billon", "billones", "billion", "billions") or w[0] == "m" and w[1] != "n" else k      # «M.N.» es moneda nacional


def numero(s, coma=False):
    """El número de una celda, o None si no se puede leer. coma: la columna usa coma decimal, y ahí 1.234 es 1234."""
    if re.fullmatch(r"-?\d+(\.\d+)?[eE][+-]?\d+", str(s).strip()):
        return float(s)
    k = escala(s)
    s, neg = cifra(s)
    if k is None or not re.search(r"\d", s):
        return None
    d = signo_decimal(s) or ("," if coma else ".")
    e, _, f = s.partition(d)
    if not re.fullmatch(r"\d*", f) or not (re.fullmatch(r"\d*", e) or MILES.fullmatch(e)):
        return None
    x = float(f"{re.sub('[.,]', '', e) or 0}.{f or 0}") * k
    return -x if neg else x


def lee_columna(titulo, X):
    """Si la columna separa los decimales con coma, y lo que la persona debe saber de cómo se leyó. Una celda como 1.250,50 o 512,30 decide por todas, si ninguna otra la contradice."""
    X = [x for x in (str(x).strip() for x in X) if x.lower() not in ("", "-", "--", "na", "n/a", "nd", "n/d", "s/d", "nan", "null", "none") and pelon(x) != pelon(titulo)]
    S = [s for s in (cifra(x)[0] for x in X) if re.search("[.,]", s)]
    coma = any(signo_decimal(s) == "," for s in S) and not any(signo_decimal(s) == "." for s in S)
    como, A = {}, []
    for s in S:
        x = numero(s, coma)
        if x and "," == (signo_decimal(s) or ("," if coma else ".")):
            como.setdefault(bool(signo_decimal(s)), (s, f"{x:,.{len(s.rpartition(',')[2]) if signo_decimal(s) and ',' in s else 0}f}"))
    if como:
        P = [como[k] for k in sorted(como, reverse=True)]
        A.append(t(f"En la columna «{titulo}», la coma es el punto decimal: leí {' y '.join(f'{a} como {b}' for a, b in P)}.", f"In the “{titulo}” column, the comma is the decimal point: I read {' and '.join(f'{a} as {b}' for a, b in P)}."))
    con = [s for s in S if "." in s]
    if con and not coma and all(DOS_LECTURAS.fullmatch(s) for s in con):
        A.append(t(f"En la columna «{titulo}» leí {con[0]} con punto decimal, no como {con[0].replace('.', ',')}. Si separa miles, quita los puntos en una copia y vuelve a correr el comando.", f"In the “{titulo}” column, I read {con[0]} with a decimal point, not as {con[0].replace('.', ',')}. If it separates thousands, remove the periods in a copy and run the command again."))
    mal = [x for x in X if numero(x, coma) is None]
    if mal:
        A.append(t(f"No pude leer {len(mal):,} {'cifra' if len(mal) == 1 else 'cifras'} de la columna «{titulo}», como «{mal[0]}».", f"I couldn't read {len(mal):,} {'figure' if len(mal) == 1 else 'figures'} in the “{titulo}” column, such as “{mal[0]}”."))
    return coma, A


def dia(s, orden="dmy"):
    s = str(s or "").strip()
    m = re.match(r"(\d{4})-(\d{1,2})(?:-(\d{1,2}))?", s)
    if m:
        a = int(m[1]), int(m[2]), int(m[3] or 1)
    else:
        m = re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", s)
        if m:
            x, y, z = int(m[1]), int(m[2]), int(m[3])
            a = (z + 2000 if z < 100 else z, *((y, x) if orden == "dmy" else (x, y)))
        else:
            MES = {"ene": 1, "jan": 1, "feb": 2, "mar": 3, "abr": 4, "apr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12, "dec": 12}
            m = re.search(r"([a-z]{3})[a-z]*\.?[ /-]*(?:\d{1,2},? +)?(?:de )?(\d{4}|\d{2})\b", pelon(s))
            if not m or m[1] not in MES:
                return None
            a = (int(m[2]) + (2000 if int(m[2]) < 100 else 0), MES[m[1]], 1)
    try:
        return datetime.date(*a)
    except ValueError:
        return None


def lee_ventas(ruta, columnas=None, orden=None):
    p = pathlib.Path(ruta)
    if not p.exists():
        raise Alto(t(f"No existe {ruta}.", f"{ruta} does not exist."))
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            raise Alto(t("Aquí no se puede abrir Excel. Guarda la hoja como CSV y vuelve a correr.", "Excel can't be opened here. Save the sheet as CSV and run it again."))
        H = [[("" if c is None else c.date().isoformat() if isinstance(c, datetime.datetime) else str(c)) for c in f] for f in openpyxl.load_workbook(p, data_only=True, read_only=True).worksheets[0].iter_rows(values_only=True)]
    else:
        crudo = p.read_bytes()
        try:
            s = crudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            s = crudo.decode("latin-1")
        sep = max(",;\t|", key=lambda c: sum(min(l.count(c), 30) for l in s.splitlines()[:40]))
        H = list(csv.reader(io.StringIO(s), delimiter=sep))
    manual = {pelon(a): {b: a_ for a_, b in CAMPOS.items()}.get(b, b) for a, b in (columnas or {}).items()}
    malos = [b for b in manual.values() if b not in SENAS]
    if malos:
        raise Alto(t(f"No conozco el dato «{malos[0]}». Usa: {', '.join(SENAS)}.", f"I don't know the field “{malos[0]}”. Use: {', '.join(CAMPOS.values())}."))

    def reconoce(fila):
        d = {}
        for i, x in enumerate(fila):
            x = pelon(x)
            if x in manual:
                d[manual[x]] = i
        for q, pat in SENAS.items():
            if q not in d:
                for i, x in enumerate(fila):
                    if i not in d.values() and pelon(x) and pelon(x) not in manual and re.search(r"\b(" + pat + ")", pelon(x)):
                        d[q] = i
                        break
        return d
    mejor_ = max(range(min(len(H), 25)), key=lambda i: (len(reconoce(H[i])) if sum(bool(str(x).strip()) for x in H[i]) >= 3 else 0, -i), default=None)
    C = reconoce(H[mejor_]) if mejor_ is not None else {}
    if mejor_ is not None and "unidades" not in C:                                                  # «Millares», «Alumnos»: la última columna que solo trae números
        for i in reversed(range(len(H[mejor_]))):
            X = [f[i] for f in H[mejor_ + 1:] if i < len(f) and str(f[i]).strip()]
            if i not in C.values() and X and sum(bool(re.fullmatch(r"[\d.,\s]+", str(x).strip())) for x in X) > .95 * len(X):
                C["unidades"] = i
                break
    if not {"fecha", "unidades"} <= set(C):
        raise Alto(t(f"No encuentro las columnas de fecha y unidades. Dilo con --columnas \"Título=fecha,Título=unidades\". Encabezados: {H[mejor_] if H else ''}", f"I can't find the date and units columns. Use --columns \"Header=date,Header=units\". Headers: {H[mejor_] if H else ''}"))
    cuerpo = H[mejor_ + 1:]
    if not orden:
        ab = [(int(m[1]), int(m[2])) for f in cuerpo if len(f) > C["fecha"] for m in [re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-]\d", str(f[C["fecha"]]).strip())] if m]
        orden = "dmy" if any(a > 12 for a, _ in ab) else "mdy" if any(b > 12 for _, b in ab) else t("dmy", "mdy")
    filas_, fuera, vistas = [], dict(total=0, repetida=0, sin_dato=0), set()
    coma, leidas = {}, []
    for q in ("unidades", "precio", "inventario"):
        if q in C:
            coma[q], A = lee_columna(str(H[mejor_][C[q]]).strip(), [f[C[q]] for f in cuerpo if C[q] < len(f)])
            leidas += A
    for f in cuerpo:
        if not any(str(x).strip() for x in f):
            continue
        g = lambda q: str(f[C[q]]).strip() if q in C and C[q] < len(f) else ""
        if any(re.match(r"(sub)?total|suma\b|grand total", pelon(x)) for x in f[:4]):
            fuera["total"] += 1
            continue
        d, u, pr = dia(g("fecha"), orden), numero(g("unidades"), coma["unidades"]), numero(g("precio"), coma.get("precio"))
        if d is None or u is None or ("precio" in C and pr is None):
            fuera["sin_dato"] += 1
            continue
        if tuple(f) in vistas:
            fuera["repetida"] += 1
            continue
        vistas.add(tuple(f))
        ex = pelon(g("exhibicion"))
        filas_.append(dict(fecha=d, lugar=g("lugar") or "·", grupo=g("grupo"), u=u, p=pr, ex=ex not in ("", "0", "no", "n", "false", "-"), inv=numero(g("inventario"), coma.get("inventario")), todo={pelon(H[mejor_][i]): str(x).strip() for i, x in enumerate(f) if i < len(H[mejor_])}))
    return filas_, {q: str(H[mejor_][i]).strip() for q, i in C.items()}, dict(fuera, leidas=leidas), orden


def mide(a, traslado=None):
    X, C, fuera, orden = lee_ventas(a["archivo"], a.get("columnas"), a.get("fechas"))
    if not X:
        raise Alto(t("No quedó ningún renglón con fecha y unidades.", "No rows were left with a date and units."))
    campo = lambda q: t(q, CAMPOS[q])
    print(t("Leí las columnas así: ", "I read the columns this way: ") + ", ".join(f"{b} = {campo(q)}" for q, b in C.items()))
    print(t(f"{len(X):,} renglones, del {min(x['fecha'] for x in X)} al {max(x['fecha'] for x in X)}, {len({x['lugar'] for x in X})} lugares o clientes. Fechas leídas como {orden}.", f"{len(X):,} rows, {min(x['fecha'] for x in X)} to {max(x['fecha'] for x in X)}, {len({x['lugar'] for x in X})} places or customers. Dates read as {orden}."))
    for x in fuera.pop("leidas"):
        print(x)
    if any(fuera.values()):
        print(t(f"Quité {fuera['total']} renglones de totales, {fuera['repetida']} repetidos y {fuera['sin_dato']} sin fecha, unidades o precio.", f"I removed {fuera['total']} total rows, {fuera['repetida']} duplicates, and {fuera['sin_dato']} without a date, units, or price."))
    return mide_cambio(X, a) if a.get("desde") else mide_promos(X, C, traslado or .67, traslado is None)


def mide_promos(X, C, tr, sin_tr):
    """Rebajas que empezaron y terminaron: separa lo que vendió la exhibición, lo que se compró por adelantado y lo que provocó el precio."""
    if "precio" not in C:
        raise Alto(t("Para medir promociones hace falta la columna de precio. Si el precio cambió y se quedó, usa --desde FECHA.", "Measuring promotions needs a price column. If the price changed and stayed, use --since DATE."))
    dias = sorted({x["fecha"] for x in X})
    if len(dias) > 1 and statistics.median((b - a).days for a, b in zip(dias, dias[1:])) < 5:                      # ventas por día: se suman por semana
        S = {}
        for x in X:
            k = (x["lugar"], x["fecha"] - datetime.timedelta(days=x["fecha"].weekday()))
            s = S.setdefault(k, dict(x, fecha=k[1], u=0.0, dinero=0.0, ex=False))
            s["u"] += x["u"]
            s["dinero"] += x["u"] * x["p"]
            s["ex"] = s["ex"] or x["ex"]
        X = [dict(s, p=s["dinero"] / s["u"] if s["u"] else s["p"]) for s in S.values()]
        dias = sorted({x["fecha"] for x in X})
        print(t("Las ventas venían por día y las sumé por semana.", "Sales came by day and I added them up by week."))
    pos = {d: i for i, d in enumerate(dias)}
    mensual = len(dias) > 1 and statistics.median((b - a).days for a, b in zip(dias, dias[1:])) > 20
    cola = 1 if mensual else 4
    T = {}
    for x in X:
        T.setdefault(x["lugar"], {})[pos[x["fecha"]]] = x
    normal, rebaja, secos = {}, {}, 0
    for l, s in T.items():
        p0 = statistics.mode([round(x["p"], 2) for x in s.values()]) if s else None
        R = {i for i, x in s.items() if x["p"] < p0 * .98}
        rebaja[l] = R
        cerca_ = {j for i in R for j in range(i, i + cola + 1)}
        libres = {i: x["u"] for i, x in s.items() if i not in cerca_ and abs(x["p"] - p0) <= .02 * p0 and not x["ex"] and x["inv"] != 0}
        normal[l] = dict(p=p0, u=statistics.mean(libres.values()) if libres else None, libres=libres)
    # la temporada de cada semana sale de las tiendas sin rebaja, y lo normal de cada tienda se mide ya sin temporada: una depende de la otra, así que se repite hasta que se acomodan
    control = {i: sum(i in n["libres"] for n in normal.values()) for i in range(len(dias))}
    indice = {i: 1.0 for i in control}
    for _ in range(25):
        for i in (i for i in control if control[i] >= 3):
            L = [(n["libres"][i], n["u"]) for n in normal.values() if n["u"] and i in n["libres"]]
            indice[i] = sum(a for a, _ in L) / (sum(b for _, b in L) or 1)
        for i in (i for i in control if control[i] < 3):                                            # nadie con quien comparar esa semana: se toma lo de las semanas vecinas
            V = sorted((j for j in control if control[j] >= 3), key=lambda j: abs(i - j))[:2]
            indice[i] = sum(indice[j] for j in V) / len(V) if V else 1.0
        for n in normal.values():
            if n["libres"]:
                n["u"] = sum(n["libres"].values()) / (sum(indice[i] for i in n["libres"]) or 1)
    eventos = []
    for i in sorted({i for R in rebaja.values() for i in R}):
        if eventos and i - eventos[-1][-1] <= 1:
            eventos[-1].append(i)
        else:
            eventos.append([i])
    if not eventos:
        print(t("No hay ninguna rebaja en el archivo: el precio no bajó más de 2% en ningún lugar. No se puede medir con esto.", "There is no price cut in the file: the price never dropped more than 2% anywhere. It can't be measured with this."))
        return
    if len(eventos) == 1 and len(eventos[0]) > len(dias) / 3:
        print(t("La rebaja ocupa más de un tercio del archivo. Si el precio cambió y se quedó, mídelo con --desde.", "The price cut covers more than a third of the file. If the price changed and stayed, measure it with --since."))
    suma = dict(con=[0, 0], sin=[0, 0], cola=[0, 0], p=[0, 0], p0=[0, 0])
    for E in eventos:
        r = dict(con=[0, 0], sin=[0, 0], cola=[0, 0], p=[0, 0], p0=[0, 0])
        for l, s in T.items():
            if not normal[l]["u"]:
                continue
            m = [i for i in E if i in rebaja[l] and i in s]
            for i in m:
                if s[i]["inv"] == 0:
                    secos += 1
                    continue
                esp = normal[l]["u"] * indice[i]
                for q in (r["con" if s[i]["ex"] else "sin"],):
                    q[0] += s[i]["u"]
                    q[1] += esp
                r["p"][0] += s[i]["p"] * esp
                r["p0"][0] += normal[l]["p"] * esp
                r["p"][1] += esp
            if m:
                for j in range(max(m) + 1, max(m) + 1 + cola):
                    if j in s and j not in rebaja[l] and s[j]["inv"] != 0:
                        r["cola"][0] += s[j]["u"] - normal[l]["u"] * indice[j]
                r["cola"][1] += sum(normal[l]["u"] * indice[i] for i in m)
        if not r["p"][1]:
            continue
        for q in suma:
            suma[q][0] += r[q][0]
            suma[q][1] += r[q][1]
        cuenta_promo(r, f"{dias[E[0]]}" + (t(" a ", " to ") + f"{dias[E[-1]]}" if len(E) > 1 else ""), min(control[i] for i in E), tr)
    if len(eventos) > 1:
        cuenta_promo(suma, t("Todas juntas", "All together"), 99, tr)
    if secos:
        print(t(f"No conté {secos} semanas de tiendas que se quedaron sin producto.", f"I left out {secos} store weeks with no stock."))
    print(t("Pasa al caso `alza` y `alza_con_precio` (o `elasticidad`).", "Copy `sales_lift` and `lift_price` (or `elasticity`) into the case.")
          + (t(f" La elasticidad supone que la cadena baja {F['signo']}0.67 por cada {F['signo']}1 en factura: si sabes cuánto pagaste en esas promociones, divide lo que bajó el precio sin IVA entre lo que pagaste, ponlo en `traslado` y repite con --traslado.", f" The elasticity assumes the chain cuts {F['signo']}0.67 for each {F['signo']}1 off invoice: if you know what you paid in those promotions, divide the price cut before tax by what you paid, put it in `pass_through`, and repeat with --pass-through.") if sin_tr else ""))


def cuenta_promo(r, titulo, control, tr):
    p0, p = r["p0"][0] / r["p"][1], r["p"][0] / r["p"][1]
    tod = (r["con"][0] + r["sin"][0]) / (r["con"][1] + r["sin"][1]) - 1
    cola = min(r["cola"][0] / r["cola"][1], 0) if r["cola"][1] else 0.0
    con, sin = (r[q][0] / r[q][1] - 1 if r[q][1] else None for q in ("con", "sin"))
    base = sin if sin is not None else con
    neta = base + cola
    print(f"\n{titulo}: {t('el precio bajó de', 'the price dropped from')} {precio(p0)} {t('a', 'to')} {precio(p)}, {t('la venta subió', 'sales rose')} {pct(tod)}")
    if con is not None and sin is not None:
        print(t(f"  En las tiendas con exhibición subió {pct(con)}; en las demás, {pct(sin)}. La exhibición explica {100 * (con - sin):.0f} puntos.", f"  In stores with a display they rose {pct(con)}; in the rest, {pct(sin)}. The display explains {100 * (con - sin):.0f} points."))
    elif con is not None:
        print(t("  Todas las tiendas tuvieron exhibición: no se puede separar del precio, así que el alza por precio está inflada.", "  Every store had a display: it can't be separated from price, so the lift from price is overstated."))
    print(t(f"  Después se vendió de menos lo que equivale a {pct(-cola)}: es compra adelantada.", f"  Afterwards sales fell short by the equivalent of {pct(-cola)}: shoppers had bought ahead."))
    e = elasticidad_de(neta, p, p0, tr) if neta > 0 else None
    print(t(f"  Por el puro precio: {pct(neta)}. `alza` {neta:.3f}, `alza_con_precio` {p:.2f}", f"  From price alone: {pct(neta)}. `sales_lift` {neta:.3f}, `lift_price` {p:.2f}") + (t(f", `elasticidad` {e:.2f}", f", `elasticity` {e:.2f}") if e else t(". El precio no movió la venta.", ". Price did not move sales.")))
    if control < 3:
        print(t("  Ojo: menos de tres lugares sin rebaja esas semanas. No se pudo restar la temporada.", "  Careful: fewer than three places without the cut in those weeks. The season could not be taken out."))


def mide_cambio(X, a):
    """Un cambio que se quedó: subiste el precio o te abrieron un competidor. Compara antes y después, por grupo, contra los que no lo vivieron o contra el año anterior."""
    D = dia(a["desde"])
    if not D:
        raise Alto(t(f"No entiendo la fecha {a['desde']}. Escríbela como 2025-03-01.", f"I can't read the date {a['desde']}. Write it as 2025-03-01."))
    dentro = lambda x: True
    if a.get("donde"):
        col, _, vals = a["donde"].partition("=")
        col, vals = pelon(col), {pelon(q) for q in vals.split("|")}
        if not any(col in x["todo"] for x in X):
            raise Alto(t(f"No encuentro la columna «{col}».", f"I can't find the column “{col}”."))
        dentro = lambda x: pelon(x["todo"].get(col, "")) in vals
        if not any(dentro(x) for x in X):
            raise Alto(t(f"Ningún renglón cumple {a['donde']}.", f"No row matches {a['donde']}."))
    dias = sorted({x["fecha"] for x in X})
    antes, despues = [d for d in dias if d < D], [d for d in dias if d >= D]
    n = min(int(a.get("ventana") or 99), len(antes), len(despues), 26 if len(dias) > 60 else 6)
    if n < 1:
        raise Alto(t("No hay ventas antes y después de esa fecha.", "There are no sales both before and after that date."))
    A, B = set(antes[-n:]), set(despues[:n])
    suma = lambda filtro, V: sum(x["u"] for x in X if x["fecha"] in V and filtro(x))
    pasa = lambda V: {d for d in dias if any(abs((d - v).days + 365) <= 6 for v in V)}
    A1, B1 = pasa(A), pasa(B)
    otros = bool(a.get("donde")) and any(not dentro(x) and x["fecha"] in A for x in X)
    ano = False
    while not otros and n > 1:                                                                      # el mismo tramo del año anterior, aunque haya que comparar menos meses
        A1, B1 = pasa(set(antes[-n:])), pasa(set(despues[:n]))
        if len(A1) >= n and len(B1) >= n and max(B1) < D:
            A, B, ano = set(antes[-n:]), set(despues[:n]), True
            break
        n -= 1
    if not ano and not otros:
        n = len(A)
    print(t(f"\nComparo {n} periodos antes y {n} después del {D}, ", f"\nI compare {n} periods before and {n} after {D}, ") + (t("contra los que no lo vivieron.", "against those that did not go through it.") if otros else t("contra los mismos meses del año anterior.", "against the same months a year earlier.") if ano else t("sin nada contra qué comparar: si cambió la temporada, el resultado la trae mezclada.", "with nothing to compare against: if the season changed, it is mixed into the result.")))
    G = sorted({x["grupo"] for x in X})
    tot = [0.0, 0.0]
    for g in G + ([None] if len(G) > 1 else []):
        f = (lambda x: dentro(x) and x["grupo"] == g) if g is not None else dentro
        c = (lambda x: not dentro(x) and x["grupo"] == g) if g is not None else (lambda x: not dentro(x))
        a0, b0 = suma(f, A), suma(f, B)
        if g is None:
            a0, b0, r, ref = tot[0], tot[1], 1.0, 1.0
        else:
            ref = (suma(c, B) / suma(c, A) if suma(c, A) else 1.0) if otros else (suma(f, B1) / suma(f, A1) if suma(f, A1) else 1.0) if ano else 1.0
            tot[0] += a0 * ref
            tot[1] += b0
        if not a0:
            continue
        x = 1 - b0 / (a0 * ref)
        print(f"  {g if g else (t('Todos', 'Total') if g is None else '·')}: {t('de', 'from')} {cuantos(a0)} {t('a', 'to')} {cuantos(b0)}" + (t(f"; se esperaban {cuantos(a0 * ref)}", f"; {cuantos(a0 * ref)} expected") if abs(ref - 1) > .005 else "") + f". {t('Se fue', 'Lost')} {pct(max(x, 0))}" + ("" if x >= 0 else t(f" (creció {pct(-x)})", f" (grew {pct(-x)})")))
    L = {}
    for x in X:
        if dentro(x) and x["fecha"] in A | B:
            L.setdefault(x["lugar"], [0.0, 0.0])[x["fecha"] in B] += x["u"]
    if len(L) > 1:
        idos = sorted((q for q in L.items() if q[1][0] > 0 and q[1][1] < .5 * q[1][0]), key=lambda q: q[1][1] - q[1][0])[:6]
        if idos:
            print(t("  Compraron menos de la mitad que antes: ", "  Bought less than half of what they used to: ") + ", ".join(f"{k} ({cuantos(v[0])} {t('a', 'to')} {cuantos(v[1])})" for k, v in idos))
    print(t("Pasa cada parte a `se_irian` o `se_van`. Si aquel cambio no fue del mismo tamaño que el de ahora, dilo y ajústala en proporción, como supuesto.", "Copy each share to `would_leave` or `leave`. If that change was not the same size as this one, say so and scale it, as an assumption."))


# ------------------------------------------------------------------ el caso vacío
def vacio(que):
    d = lambda: dict(valor=None, de=None, supuesto=None)
    grupo = dict(descuento=None, costo=("volumen", "se_irian"), rival=("clientes", "se_van", "toman_plan"), otro=None)[que]
    dt = dict(descuento=("lista", "precio_publico", "iva", "costo", "volumen", "pide", "precio_prometido", "ofreces", "precio_condicion", "alza", "alza_con_precio", "traslado", "del_competidor", "propias", "compraria", "margen_prometido"),
              costo=("lista", "costo", "sube_costo", "sube_precio", "volumen"), rival=("lista", "costo", "lugares", "enfrente", "precio_rival", "precio_rival_baja", "plan", "fijo_rival", "costo_rival", "nuevos", "nuevos_baja", "nuevos_igualas", "tope_igualas", "nuevos_plan", "tope_plan", "le_quitas"), otro=())[que]
    c = dict(situacion=que, empresa=None, producto=None, unidad=None, cliente=None, competidor=None, periodo=None, moneda="MXN" if ES else None)
    if que == "descuento":
        c["pago_pedido"] = "factura" if ES else "invoice"
    if que == "costo":
        c["lo_que_subio"] = None
    if que == "rival":
        c.update(lugar=None, plan_nombre=None)
    c["datos"] = {q: d() for q in dt}
    if que != "otro":
        c["datos"]["descuentos"] = [dict(nombre=None, monto=None, de=None)]
    if grupo:
        c["grupos"] = [dict(nombre=None, **{grupo[0]: None}, **{q: d() for q in grupo[1:]}, de=None)]
    if que == "costo":
        c["fechas"] = [dict(nombre=None, vende=None, cabe=None, espera=0, de=None, supuesto=None)]
        c["cliente_clave"] = dict(nombre=None, volumen=None, cambiar=[dict(nombre=None, monto=None)], de=None, supuesto=None)
    if que == "otro":
        c["opciones"] = [dict(tu=None, respuestas=[dict(el=None, gana_el=None, ganas_tu=None), dict(el=None, gana_el=None, ganas_tu=None)])]
        c["explica"] = [dict(nombre=None, texto=None)]
        c["oferta_texto"] = None
    c["prueba"] = dict(donde=None, dura=None, aviso=None, decide=None, **({"detener": None} if que == "otro" else {}))
    c["contradicciones"] = [dict(texto=None, fuente=None)]
    c["faltan"] = [dict(dato=None, a_quien=None, decide_que=None)]
    al_ingles = lambda x: {CLAVES.get(k, k): al_ingles(v) for k, v in x.items()} if isinstance(x, dict) else [al_ingles(v) for v in x] if isinstance(x, list) else x
    return c if ES else dict(al_ingles(c), situation=SITUACIONES[que])


# ------------------------------------------------------------------ lo que se imprime
def imprime(K, R, B, M):
    print(t("EQUILIBRIO (✓ es la mejor respuesta de cada quien; ▶, la opción que mejor resultado te deja)", "EQUILIBRIUM (✓ is each side's best response; ▶ is the option with the best outcome for you)"))
    for o in R["opciones"]:
        print(f"  {'▶' if o is B else ' '} {op_nombre(K, R, o['clave'])}: {dinero(o['vale']) if o['sirve'] else t('no aplica, la otra parte no lo acepta', 'n/a, the other side turns it down')}")
        for q, i in (("cliente", "va_cliente"), ("rival", "va_rival")):
            if K.que == "otro" and len(o["rival"]) == 1:                                            # una sola respuesta posible: no hay nada que comparar
                break
            for j, r in enumerate(o.get(q) or []):
                nom = dict(cumple=t("baja el precio", "cuts the price"), no_baja=t("no baja el precio", "does not cut the price"), nada=t("no hace nada", "does nothing"), iguala=t("iguala", "matches"), toma=t("toma la promoción", "takes the promotion"), te_quita=t("te quita clientes", "takes your customers"), sube=t("también sube", "raises prices too"), baja=t("baja más", "drops further"), se_queda=t("se queda igual", "stays put"))
                quien_ = quien(K)["cli" if q == "cliente" else "riv"]
                print(f"      {'✓' if j == o[i] else '✗'} {quien_ + ' ' if K.que != 'otro' else ''}{nom.get(r[0], r[0])}: {t('le deja', 'leaves it')} {dinero(r[1])}, {t('a ti', 'you')} {dinero(r[2])}" + (t(f" (si {quien(K)['riv']} te iguala; si no, {dinero(R['sin_respuesta']['ofrece'][0])} y {dinero(R['sin_respuesta']['ofrece'][1])})", f" (if {quien(K)['riv']} matches you; if not, {dinero(R['sin_respuesta']['ofrece'][0])} and {dinero(R['sin_respuesta']['ofrece'][1])})") if q == "cliente" and o["clave"] == "ofrece" and r[0] == "cumple" and o["va_rival"] else ""))
    F_ = [m for m in M["filas"]]
    for clase, tit in (("supuesto", t("SUPUESTOS MOVIDOS 20% (lo que te deja la opción escogida)", "ASSUMPTIONS MOVED 20% (what the chosen option leaves you)")), ("leido", t("LEÍDOS EN DOCUMENTOS, por si alguno está mal", "READ IN DOCUMENTS, in case one is wrong"))):
        L = [m for m in F_ if (m["clase"] == "leido") == (clase == "leido") and (clase == "supuesto" or m["cambia"])]
        if L:
            print("\n" + tit)
            quietos = [m for m in L if not m["voltea"] and not m["otra"] and abs(m["menos"][0] - m["mas"][0]) < .02 * max(abs(B["vale"]), 1)]
            for m in (m for m in L if m not in quietos):
                k = m["ks"][0]
                s = ".".join(["grupos", "*", k.split(".")[-1]]) if len(m["ks"]) > 1 else k
                y = (lambda f: ("+" if f > 1 else "−") + pct(abs(f - 1))) if len(m["ks"]) > 1 else (lambda f: valor(K, k, topa(k, K.V[k] * f, K.V)))
                print(f"  {clave(s)}: −20% {dinero(m['menos'][0])}{'' if m['menos'][1] else t(' CAMBIA', ' CHANGES')}, +20% {dinero(m['mas'][0])}{'' if m['mas'][1] else t(' CAMBIA', ' CHANGES')}" + (t(f"; en {y(m['voltea'])} el cliente ya no acepta la oferta", f"; at {y(m['voltea'])} the customer no longer accepts the offer") if m["rechaza"] else t(f"; cambia en {y(m['voltea'])} a «{op_nombre(K, R, m['quien'])}»", f"; changes at {y(m['voltea'])} to “{op_nombre(K, R, m['quien'])}”") if m["voltea"] else t("; no la cambia", "; does not change it")) + (t("; el otro responde distinto", "; the other side responds differently") if m["otra"] else ""))
            if quietos:
                print(t("  Casi no mueven el resultado: ", "  These barely move the result: ") + ", ".join(clave(m["ks"][0] if len(m["ks"]) == 1 else "grupos.*." + m["ks"][0].split(".")[-1]) for m in quietos))
    j = M["juntos"]
    if j:
        print(t(f"  Todos los supuestos mal a la vez: {dinero(j['vale'])}", f"  Every assumption wrong at once: {dinero(j['vale'])}") + ("" if j["gana"] else t(f"; convendría «{op_nombre(K, R, j['quien'])}»", f"; “{op_nombre(K, R, j['quien'])}” would be better")))


def pares(s):
    out = {}
    for x in (s or "").split(","):
        a, i, b = x.rpartition("=")
        if i:
            out[a.strip()] = b.strip()
    return out


def principal(A):
    global ES
    V = dict(nuevo="new", medir="measure", revisar="check", caso="case")
    O = dict(si="if", tabla="table", columnas="columns", desde="since", donde="where", ventana="window", traslado="pass-through", fechas="dates")
    A = [x if not x.startswith("--") else "--" + {b: a for a, b in O.items()}.get(x[2:].split("=")[0], x[2:].split("=")[0]) + ("=" + x.split("=", 1)[1] if "=" in x else "") for x in A]
    if not A or A[0] in ("-h", "--help", "--ayuda"):
        print(__doc__)
        return 0
    orden = {b: a for a, b in V.items()}.get(A[0], A[0])
    libres, op, actual = [], {}, None
    for x in A[1:] if orden in V else A:
        if x.startswith("--"):
            actual, _, y = x[2:].partition("=")
            if actual not in O:
                raise Alto(t(f"No conozco la opción --{actual}.", f"I don't know the option --{actual}."))
            op[actual] = [y] if y else []
        elif actual and (actual == "si" or not op[actual]):
            op[actual].append(x)
        else:
            libres.append(x)
    una = lambda q: op[q][0] if op.get(q) else None
    if orden == "nuevo":
        que = {b: a for a, b in SITUACIONES.items()}.get(libres[0], libres[0]) if libres else ""
        if que not in SITUACIONES or len(libres) < 2:
            raise Alto(t(f"Escribe: python3 {YO} nuevo descuento|costo|rival|otro caso.json", f"Write: python3 {YO} new discount|cost|rival|other case.json"))
        p = pathlib.Path(libres[1])
        if p.exists():
            raise Alto(t(f"{p} ya existe y no lo borro. Usa otro nombre.", f"{p} already exists and I won't overwrite it. Use another name."))
        p.write_text(json.dumps(vacio(que), ensure_ascii=False, indent=1), encoding="utf-8")
        print(t(f"Escribí {p}. Lo que no sepas déjalo en null.", f"Wrote {p}. Leave what you don't know as null."))
        return 0
    if not libres:
        raise Alto(t("Falta el nombre del archivo.", "The file name is missing."))
    if orden == "medir":
        tr = una("traslado")
        mide(dict(archivo=libres[0], columnas=pares(una("columnas")), desde=una("desde"), donde=una("donde"), ventana=una("ventana"), fechas=una("fechas")), cuenta(tr) if tr else None)
        return 0
    c = abre(libres[0])
    K = Caso(c)
    quien(K)
    avisos = revisa(K)
    if avisos:
        print(t("AVISOS", "WARNINGS"))
        for g, x in avisos:
            print(("  ✗ " if g else "  • ") + x)
        print()
    if any(g for g, _ in avisos):
        print(t("No corrí la cuenta: corrige lo marcado con ✗.", "I did not run the numbers: fix what is marked ✗."))
        return 2
    if orden == "revisar":
        print(t("Se puede calcular.", "Ready to calculate.") if avisos else t("Todo cuadra. Se puede calcular.", "Everything adds up. Ready to calculate."))
        return 0
    R = corre(K)
    B = mejor(R)
    if op.get("tabla"):
        k, _, r = una("tabla").partition("=")
        k = al_espanol(k)
        a, b, p = (cuenta(x) for x in (r.split(":") + ["1"])[:3])
        if k not in K.V or not p or p < 0 or (b - a) / p > 200:
            raise Alto(t(f"Escribe un dato del caso y sus valores: --tabla {'ofreces' if K.que == 'descuento' else 'costo'}=4:7:0.5", f"Write a figure from the case and its values: --table {'offer' if K.que == 'descuento' else 'unit_cost'}=4:7:0.5"))
        x = a
        if k == "sube_precio":
            print(t("La parte que se iría sube y baja en proporción al aumento.", "The share that would leave moves in proportion to the increase."))
        while x <= b + 1e-9:
            V2 = con_aumento(K, dict(K.V, **{k: x}))
            r = corre(K, V2)
            K2 = Caso(c)
            K2.V = V2
            print(f"{valor(K, k, x)}: " + " | ".join(f"{'▶ ' if o is mejor(r) else ''}{op_nombre(K2, r, o['clave'])}: {dinero(o['vale']) if o['sirve'] else t('no aplica', 'n/a')}" for o in r["opciones"]) + (f"  ⚠ {se_pasa(K, r, V2)}" if se_pasa(K, r, V2) else ""))
            x += p
        return 0
    if op.get("si"):
        V2, tocados = dict(K.V), []
        for x in op["si"]:
            k, _, y = x.partition("=")
            k = al_espanol(k)
            ks = [q for q in K.V if re.fullmatch(re.escape(k).replace(r"\*", r"\d+"), q)]
            if not ks:
                raise Alto(t(f"No hay un dato «{k}». Los que hay: {', '.join(q for q in K.V if not q.startswith('_'))}", f"There is no figure “{k}”. These exist: {', '.join(clave(q) for q in K.V if not q.startswith('_'))}"))
            tocados += ks
            for q in ks:
                V2[q] = V2[q] * cuenta(y[1:]) if y.startswith("x") else cuenta(y)
        K2 = Caso(c)
        K2.V = con_aumento(K, V2, tocados)
        R2 = corre(K2)
        B2 = mejor(R2)
        print(t("ANTES", "BEFORE") + f"  {op_nombre(K, R, B['clave'])}: {dinero(B['vale'])}")
        print(t("AHORA", "NOW") + f"  {op_nombre(K2, R2, B2['clave'])}: {dinero(B2['vale'])}" + (t("  CAMBIA LA DECISIÓN", "  THE DECISION CHANGES") if B2["clave"] != B["clave"] else ""))
        for o in R2["opciones"]:
            print(f"   {op_nombre(K2, R2, o['clave'])}: {dinero(o['vale']) if o['sirve'] else t('no aplica', 'n/a')} · {responden(K2, R2, o)}")
        if se_pasa(K, R2, K2.V):
            print("   ⚠ " + May(se_pasa(K, R2, K2.V)) + ".")
        return 0
    M = mueve(K, B)
    imprime(K, R, B, M)
    pagina, T, H, fuera = arma_nota(K, R, B, M)
    sale = pathlib.Path(libres[0]).resolve().parent / t("nota.html", "note.html")
    sale.write_text(pagina, encoding="utf-8")
    print("\n" + t("LA NOTA", "THE NOTE") + "\n  " + "\n  ".join(T))
    if H:
        print("\n" + t("Quedó entre corchetes, complétalo en `prueba`: ", "Left in brackets, fill it in under `test`: ") + "; ".join(H))
    if fuera:
        print("\n" + t("No cupo en la nota: ", "Did not fit in the note: ") + " | ".join(fuera))
    print("\n" + t(f"Escribí {sale}", f"Wrote {sale}"))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    try:
        sys.exit(principal(sys.argv[1:]))
    except Alto as e:
        print(e)
        sys.exit(2)
    except (ZeroDivisionError, OverflowError):
        print(t(f"Con esos números la cuenta no se puede hacer: alguno está en cero o fuera de lo posible. Corre `{YO} revisar`.", f"These numbers cannot be calculated: one of them is zero or not possible. Run `{YO} check`."))
        sys.exit(2)
