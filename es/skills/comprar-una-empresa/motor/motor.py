"""Motor de Fusiones: de la idea de comprar una empresa al día en que se paga, en catorce pasos. Lo corren la app, la skill y las pruebas.

  python3 motor.py --ejemplo paqueteria ejemplo.json   botanas, paqueteria o veterinarias
  python3 motor.py --blanco caso.json                  un caso vacío, con los renglones que casi siempre hacen falta
  python3 motor.py caso.json                           la decisión y los catorce pasos, en texto
  python3 motor.py caso.json --revisar                 lo que falta y lo que no cuadra
  python3 motor.py caso.json --si precio=250 llega=80 tarde=6      otro precio, 80% de los beneficios, seis meses de retraso
  python3 motor.py caso.json --si razones.2.vale=0 tasa=14         la segunda razón no llega; otra tasa
  python3 motor.py caso.json --html nota.html          la nota para el consejo        --en   todo en inglés
  python3 motor.py --sola ebitda=48 inversion=6 tasa=12 crece=3 impuesto=30 capital=18     cuánto vale la empresa sola
  python3 motor.py --razon anual=5 avance=50,90 tasa=12 impuesto=30                        cuánto suma una razón que tarda en llegar

Los montos van en millones. Lo que vale la empresa y cada razón van a pesos del día de la compra; «a valor de hoy» descuenta además los meses que faltan para comprarla. Los porcentajes se escriben enteros: 11 es 11%."""
import copy, html, json, math, pathlib, re, sys
try: from ejemplos import EJEMPLOS
except ImportError: EJEMPLOS = {}
PASOS = "caminos tesis embudo ventana proceso estructura planb loi revision pago contratos abogados tope cierre".split()
DEST, PAPEL, TIPO = ["nada", "precio", "garantia", "condicion"], ["presenta", "influye", "veto", "firma"], ["bien", "firma", "mal"]
NOM = {"es": dict(zip(PASOS, ["Comprar o construir", "Tesis", "Embudo", "Cuándo y con quién", "Acercamiento", "Forma de compra", "Plan B", "Carta de intención", "Due diligence", "Ajuste de valor", "Contratos", "Abogados", "Decisión final", "Cierre"])),
       "en": dict(zip(PASOS, ["Buy or build", "Thesis", "Funnel", "When and who", "Approach", "Deal structure", "Plan B", "Letter of intent", "Due diligence", "Price adjustment", "Contracts", "Lawyers", "Final decision", "Closing"]))}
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
    A = [["no_lee", str(v), ""] for v, (n, _) in zip(V, L) if n is None]; Y = [[str(v).strip(), y] for v, (_, y) in zip(V, L) if y]; q = next((q for q in Y if "." in q[1]), Y[0] if Y else None); W = [str(v).strip() for v, (n, _) in zip(V, L) if n]
    if q: A.insert(0, ["leimos", *q])
    elif W and all(isinstance(v, str) for v in V) and all(re.fullmatch(r"[-+−$\s]*[1-9]\d{0,2}\.\d{3}[$\s]*", w) for w in W): A.insert(0, ["miles", W[0], W[0].replace(".", ",")])
    return [n for n, _ in L], A
def pegadas(H):
    """Un CSV separado por comas con cifras como 3,5 sin comillas: la cifra se parte en dos columnas y ya no se sabe cuál es cuál"""
    H = [f for f in H if any(v.strip() for v in f)]; return any(any(str(v).strip() for v in f[len(H[0]):]) and any(re.search(r"\d$", a.strip()) and re.match(r"\d", b.strip()) for a, b in zip(f, f[1:])) for f in H[1:])
AVISO = {"es": dict(leimos="Leímos {x} como {y}.", miles="Leímos {x} con punto decimal. Si son miles, escribe {y}.", no_lee="No pudimos leer «{x}» en «{y}», así que la dejamos vacía.", nota="Dejamos vacía la calificación «{x}» de «{y}». Usa un número entero del 1 al 5.", comas="Las comas de las cifras se confunden con las que separan las columnas. Guarda el archivo en Excel o separa las columnas con punto y coma."),
         "en": dict(leimos="We read {x} as {y}.", miles="We read {x} with a decimal point. If you meant thousands, write {y}.", no_lee="We couldn’t read “{x}” in “{y}”, so we left it blank.", nota="We left the score “{x}” in “{y}” blank. Use a whole number from 1 to 5.", comas="The commas in your figures get mixed up with the ones that separate columns. Save the file in Excel, or separate the columns with semicolons.")}
def avisos_de(L, i="es"): return [AVISO[i][k].format(x=x, y=y) for k, x, y in L]
# ---------- números y letreros
CALIFICA = range(6)   # las candidatas se califican del 1 al 5, en enteros; 0 es sin calificar. La app revisa lo mismo (esNota, en app.js)
def num(x, d=0.):
    if x in (None, "") or isinstance(x, bool): return d if x in (None, "") else float(x)
    n = lectura(x)[0]; return d if n is None else n
hay = lambda x: x not in (None, "") and not (isinstance(x, str) and not x.strip())
def r2(x):
    """Un decimal si pasa de 10, dos si no; entero si ya lo es"""
    y = round(x + (1e-9 if x > 0 else -1e-9), 1 if abs(x) >= 10 else 2); return int(y) if y == int(y) else y
def red(x):
    """Para leerse: entero desde 100, un decimal desde 10, dos si no"""
    y = round(x + (1e-9 if x > 0 else -1e-9), 0 if abs(x) >= 100 else 1 if abs(x) >= 10 else 2); return int(y) if y == int(y) else y
def P(x, f=r2):
    y = f(x); s = f"{abs(y):,.2f}".rstrip("0").rstrip(".") if y != int(y) else f"{abs(int(y)):,}"
    if "." in s and len(s.split(".")[1]) == 1 and abs(y) < 10 and f is r2 and False: s += "0"
    return ("−$" if y < 0 else "$") + s
P0 = lambda x: P(x, lambda v: int(math.floor(abs(v) + .5)) * (1 if v >= 0 else -1) if abs(v) >= 10 else round(v, 1))
pc = lambda x: f"{round(x, 2):g}%"
def ent(x):
    """Entero desde 10, un decimal si es menos"""
    y = math.floor(abs(x) + .5) * (1 if x >= 0 else -1) if abs(x) >= 10 else round(x, 1); return int(y) if y == int(y) else y
def bonito(v): k = 10 ** math.floor(math.log10(v)); return next(m * k for m in (1, 2, 2.5, 5, 10) if m * k >= v * .999)
def escala(V, fija=None, desde0=False, aire=(.12, .08), n=4):
    """[de, hasta, marcas]. Usa la escala fija del caso mientras los números quepan y no queden apretados"""
    a, b = min(V), max(V)
    if fija and fija[0] <= a and b <= fija[1] and (desde0 or b - a >= .3 * (fija[1] - fija[0])): lo, hi, p = fija[:3]
    else:
        d = (b - a) or abs(b) or 1; lo, hi = (0 if desde0 else a - d * aire[0]), b + d * aire[1]; p = bonito((hi - lo) / n); lo, hi = (0 if desde0 else math.floor(lo / p) * p), math.ceil(hi / p) * p
        if lo < 0 <= a: lo = 0
    return lo, hi, [r2(lo + p * i) for i in range(int((hi - lo) / p + 1.0001))]
def vpn(f, r, g, f0=0.):
    """f: lo que deja cada año, del 1 al 10; después crece g para siempre"""
    g = min(g, r - .01); return f0 + sum(x / (1 + r) ** (i + 1) for i, x in enumerate(f)) + (f[-1] * (1 + g) / (r - g) / (1 + r) ** len(f) if f else 0)
def cien(v): return ("−" if v < 0 else "") + f"${abs(v):g}"
def junta(L, i, tope=3):
    L = [str(x) for x in L if str(x)]; y = " y " if i == "es" else " and "
    if len(L) > tope: L = L[:tope - 1] + [f"{len(L) - tope + 1} más" if i == "es" else f"{len(L) - tope + 1} more"]
    if len(L) < 2: return "".join(L)
    return ", ".join(L[:-1]) + ("," if i == "en" and len(L) > 2 or any(y in q and q[0] not in "«“" for q in L) else "") + (" e " if i == "es" and re.match(r"h?i(?![ae])", L[-1].lower().strip("«“\"")) else y) + L[-1]
def cu(n, i): return (("cero uno dos tres cuatro cinco seis siete ocho nueve diez" if i == "es" else "zero one two three four five six seven eight nine ten").split()[n]) if 0 <= n <= 10 else str(n)
# ---------- el caso, limpio
LISTAS = dict(opciones=3, razones=4, filtros=6, criterios=6, candidatas=8, personas=6, piezas=5, hallazgos=6, pagos=5, contratos=7, clausulas=6, condiciones=5, entregas=5, tratos=20)
NUMEROS = {k: set(v.split()) for k, v in dict(opciones="tarda costo deja llega valor dinero serie", razones="anual vale", filtros="salen", criterios="peso", candidatas="anos notas", ventana="ini fin cuantos", personas="hoy oferta", proceso="nivel", hallazgos="monto anual", pagos="mes oferta final", clausulas="vendedor tu acuerdo", tratos="pide", rondas="tu otro", credito="propio comprado debes veces", cuenta="inversion capital crece tasa", embudo="total", carta="precio", fiscal="base anos impuesto").items()} | {k: {k} for k in "tasa crece impuesto ebitda sola serie integrar quedas precio deuda caja faltante reclamo hoy llega mes_compra cuantas al_ano".split()}
DE_LISTA = set(LISTAS) | set("serie dinero banda grupos etapas renglones otro".split()); DE_GRUPO = set("cuenta credito embudo ventana proceso fiscal carta rondas escala revision_t".split())
def forma(c, papa=""):
    """Cambia por vacío lo que no tiene la forma esperada, por si el archivo viene mal escrito"""
    if isinstance(c, list): return [forma(q, papa) for q in c]
    if not isinstance(c, dict): return c
    if papa == "escala": return {k: v for k, v in c.items() if isinstance(v, list) and len(v) > 2 and all(isinstance(q, (int, float)) for q in v) and (k == "marcas" or v[1] > v[0] and v[2] > 0)}
    o = {}
    for k, v in c.items():
        if k == "avance": o[k] = ",".join(map(str, v)) if isinstance(v, list) else v if isinstance(v, (str, int, float)) else ""; continue
        lista = k in DE_LISTA or (papa, k) in (("rondas", "tu"), ("candidatas", "notas")) or papa == "notas"; grupo = k in DE_GRUPO or (papa, k) == ("", "notas"); v = [] if lista and not isinstance(v, list) else {} if grupo and not isinstance(v, dict) else v
        if not lista and not grupo and isinstance(v, (list, dict)) and k not in ("supuestos", "pendientes"): v = ""
        if papa == "notas": v = [q for q in v if isinstance(q, (list, tuple)) and len(q) == 2]
        elif k == "etapas": v = [q if isinstance(q, dict) else {} for q in v]
        elif k in LISTAS or k in ("grupos", "renglones"): v = [q for q in v if isinstance(q, dict)]
        elif k in ("supuestos", "pendientes"): v = [q for q in ([v] if isinstance(v, str) else v if isinstance(v, list) else []) if isinstance(q, (str, int, float))]
        o[k] = forma(v, k)
    return o
def vale_sola(E, I, r, g, t, k=0.):
    """Lo que deja en un año después de reponer equipo, pagar impuestos y financiar su crecimiento; y eso para siempre, a valor de hoy"""
    q = (E - I) * (1 - t) - k * g; return q, ((E - I) * (1 - t) * (1 + g) - k * g) / (r - g) if r > g else 0.
def vale_anual(A, r, t, av=()):
    """Lo que gana o ahorra al año, menos impuestos, para siempre; «av» es la parte que llega cada uno de los primeros años"""
    return A * (1 - t) * (1 / r - sum((1 - q) / (1 + r) ** (n + 1) for n, q in enumerate(av)))
def trozos(v):
    """Los porcentajes de «avance», uno por uno: 50,90 o 50% 90%"""
    return [q for q in re.split(r"[,;\s]+", re.sub(r"\s*%", " ", ",".join(map(str, v)) if isinstance(v, list) else str(v if v is not None else ""))) if q]
mal_avance = lambda v: any(num(q, None) is None for q in trozos(v)) or bool(any("," in str(q) for q in v) if isinstance(v, list) else re.search(r"\d,\d", str(v)) and ";" in str(v))   # en «12,5; 50» no se sabe si la coma separa años o decimales
def parte(s): return [] if mal_avance(s) else [min(1., max(0., num(q) / 100)) for q in trozos(s)]   # si un pedazo no se puede leer, no se adivina el resto; revisa lo avisa
def limpio(c):
    """Llena lo que no se ha escrito para que un caso a medias también se pueda ver"""
    c = forma(normal(copy.deepcopy(c or {}))); T = lambda k: str(c.get(k) or "").strip(); L = lambda k, sin=0: [q for q in c.get(k) or [] if isinstance(q, dict)][:None if sin else LISTAS[k]]; t = lambda q, k: str(q.get(k) or "").strip()
    x = {k: T(k) for k in ("moneda", "id", "nombre", "busca", "vende", "una", "varias", "mide", "dibujo", "compra", "sola_nota", "integrar_nota")}; x["cuantas"] = min(200, max(1, int(num(c.get("cuantas"), 1)))); x["al_ano"] = max(1, num(c.get("al_ano"), 12)); x["mes"] = min(240., max(0., num(c.get("mes_compra"))))
    x["r"] = min(100, max(.1, num(c.get("tasa"), 12))) / 100; x["g"] = min(50, max(-50, num(c.get("crece"), 3))) / 100
    for k in ("ebitda", "sola", "integrar", "quedas", "precio", "deuda", "caja", "faltante", "reclamo", "hoy", "llega"): x[k] = num(c.get(k))
    x["integrar"] = abs(x["integrar"]); x["tiene_quedas"] = hay(c.get("quedas")); x["serie"] = [num(v) for v in c.get("serie") or []]; x["impuesto"] = num(c.get("impuesto"), 30) / 100
    k = c.get("cuenta") or {}; x["cuenta"] = dict(hay=hay(k.get("inversion")), inversion=num(k.get("inversion")), capital=num(k.get("capital")), r=min(100, max(.1, num(k.get("tasa"), x["r"] * 100))) / 100, g=num(k.get("crece"), x["g"] * 100) / 100, avance=parte(k.get("avance")))
    x["sola_c"] = vale_sola(x["ebitda"], x["cuenta"]["inversion"], x["cuenta"]["r"], x["cuenta"]["g"], x["impuesto"], x["cuenta"]["capital"])[1] if x["cuenta"]["hay"] and x["ebitda"] else 0.; q = x["cuenta"]; mano = hay(c.get("sola")) or not q["hay"] or q["r"] <= q["g"]; x["sola"] = x["sola"] if hay(c.get("sola")) else max(0., x["sola_c"])
    x["baja_v"] = (x["sola"] / x["ebitda"] if x["ebitda"] else 0.) if mano else (1 - x["impuesto"]) * (1 + q["g"]) / (q["r"] - q["g"])   # cuánto baja el valor por cada peso que baja el EBITDA al año
    x["opciones"] = [dict(nombre=t(o, "nombre"), tarda=num(o.get("tarda"), 1), costo=num(o.get("costo")), deja=num(o.get("deja")), valor=num(o["valor"]) if hay(o.get("valor")) else None, dinero=[num(v) for v in o.get("dinero") or []], serie=[num(v) for v in o.get("serie") or []], llega=num(o.get("llega")), al_ano=bool(o.get("cada_ano")), nota=t(o, "nota"), sin=not (num(o.get("costo")) or num(o.get("deja")) or hay(o.get("valor")) or any(num(v) for v in o.get("dinero") or []))) for o in L("opciones")]
    x["razones"] = [dict(nombre=t(o, "nombre"), anual=num(o.get("anual")), vale=num(o["vale"]) if hay(o.get("vale")) else None, dicha=hay(o.get("anual")), avance=parte(o.get("avance")), responsable=t(o, "responsable"), nota=t(o, "nota")) for o in L("razones", 1)]
    if len(x["razones"]) > LISTAS["razones"]:                       # la gráfica lleva cuatro: de la cuarta en adelante se suman
        n = LISTAS["razones"] - 1; Z = x["razones"][n:]; x["razones"] = x["razones"][:n] + [dict(nombre="", mas=len(Z), anual=0., vale=sum(vale_razon(z, x) for z in Z), avance=[], responsable=", ".join(dict.fromkeys(z["responsable"] for z in Z)) if all(z["responsable"] for z in Z) else "", nota="")]
    k = c.get("credito") or {}; x["credito"] = dict(propio=num(k.get("propio")), comprado=num(k["comprado"]) if hay(k.get("comprado")) else x["ebitda"] * x["cuantas"], debes=num(k.get("debes")), veces=num(k.get("veces"), 2.5), hay=hay(k.get("propio")))
    e = c.get("embudo") or {}; x["embudo"] = dict(que=t(e, "que"), total=int(num(e.get("total"))), fin=t(e, "fin"), de=t(e, "de"), si=t(e, "si"), no=t(e, "no")); x["filtros"] = [dict(por=t(o, "por"), salen=int(num(o.get("salen"))), agenda=1 if o.get("agenda") else 0) for o in L("filtros")]
    x["criterios"] = [dict(nombre=t(o, "nombre"), peso=num(o.get("peso"))) for o in L("criterios")]; n = len(x["criterios"])
    x["candidatas"] = [dict(nombre=t(o, "nombre"), notas=([int(num(v)) if num(v) in CALIFICA else 0 for v in o.get("notas") or []] + [0] * n)[:n], sigue=1 if o.get("sigue") else 0, anos=num(o["anos"]) if hay(o.get("anos")) else None) for o in L("candidatas")]
    v = c.get("ventana") or {}; x["ventana"] = dict(que=t(v, "que"), x=t(v, "x"), ini=num(v.get("ini")), fin=num(v.get("fin")), banda=[str(b) for b in v.get("banda") or [] if str(b).strip()][:2], grupos=[dict(nombre=t(o, "nombre"), cuantos=int(num(o.get("cuantos"))), nota=t(o, "nota"), si=1 if o.get("si") else 0) for o in v.get("grupos") or []][:5], nota=t(v, "nota"))
    x["personas"] = [dict(nombre=t(o, "nombre"), papel=o.get("papel") if o.get("papel") in PAPEL else "influye", hoy=int(min(3, max(0, num(o.get("hoy"))))), oferta=int(min(3, max(0, num(o.get("oferta"), num(o.get("hoy")))))), como=t(o, "como")) for o in L("personas")]
    p = c.get("proceso") or {}; x["como"] = p.get("como") if p.get("como") in ("subasta", "directo") else "directo"; x["proceso_que"], x["proceso_nota"] = t(p, "que"), t(p, "nota"); x["etapas"] = [dict(cifra=str(o.get("cifra") if o.get("cifra") is not None else "").strip(), docs=t(o, "docs"), sabes=t(o, "sabes"), obliga=t(o, "obliga"), objeto=t(o, "objeto"), nivel=int(min(4, max(0, num(o.get("nivel")))))) for o in (p.get("etapas") or [])[:4]]
    x["forma"] = c.get("forma") if c.get("forma") in ("acciones", "activos", "capital") else "acciones"; x["sin_acciones"] = bool(c.get("sin_acciones")); x["piezas"] = [dict(nombre=t(o, "nombre"), acciones=1 if o.get("acciones", 1) else 0, activos=1 if o.get("activos") else 0, tipo=o.get("tipo") if o.get("tipo") in TIPO else "mal") for o in L("piezas")]
    f = c.get("fiscal") or {}; x["fiscal"] = dict(base=num(f.get("base")), anos=min(50, max(1, int(num(f.get("anos"), 15)) or 15)), impuesto=num(f.get("impuesto"), 30) / 100)
    q = c.get("carta") or {}; x["carta"] = dict(precio=num(q.get("precio")), nota=t(q, "nota"), que=t(q, "que"), renglones=[dict(nombre=t(o, "nombre"), dice=t(o, "dice"), obliga=1 if o.get("obliga") else 0) for o in q.get("renglones") or []][:6])
    x["hallazgos"] = [dict(area=t(o, "area"), que=t(o, "que"), destino=o.get("destino") if o.get("destino") in DEST else "nada", haces=t(o, "haces"), doble=o.get("destino") == "precio" and bool(num(o.get("monto")) and num(o.get("anual"))), monto=num(o.get("monto")) if num(o.get("monto")) or o.get("destino") != "precio" else abs(num(o.get("anual"))) * x["baja_v"], dicho=hay(o.get("monto")) or o.get("destino") == "precio" and hay(o.get("anual")), responsable=t(o, "responsable")) for o in L("hallazgos")]
    x["pagos"] = [dict(nombre=t(o, "nombre"), corto=t(o, "corto") or t(o, "nombre")[:1].upper() + t(o, "nombre")[1:], mes=int(num(o.get("mes"))), oferta=num(o.get("oferta")), final=num(o.get("final"), num(o.get("oferta"))), tipo="garantia" if o.get("tipo") == "garantia" else "si") for o in L("pagos")]
    x["contratos"] = [dict(nombre=t(o, "nombre"), con=t(o, "con"), asegura=t(o, "asegura"), vendedor=0 if o.get("vendedor") in (0, False) else 1, dibujo=o.get("dibujo") if o.get("dibujo") in ("contrato", "carta") else "", listo=1 if o.get("listo") else 0) for o in L("contratos")]
    x["clausulas"] = [dict(nombre=t(o, "nombre"), clave=t(o, "clave"), unidad=o.get("unidad") if o.get("unidad") in ("%", "meses", "anos") else "%", vendedor=num(o["vendedor"]) if hay(o.get("vendedor")) else None, tu=num(o["tu"]) if hay(o.get("tu")) else None, acuerdo=num(o["acuerdo"]) if hay(o.get("acuerdo")) else None) for o in L("clausulas")]
    x["condiciones"] = [dict(nombre=t(o, "nombre"), que=t(o, "que"), listo=1 if o.get("listo") else 0) for o in L("condiciones")]; x["entregas"] = [dict(nombre=t(o, "nombre"), que=t(o, "que")) for o in L("entregas")]
    q = c.get("rondas") or {}; x["trato"] = q.get("tipo") if q.get("tipo") in ("subasta", "directo", "lista") else "directo"; x["tu"], x["otro"] = ([num(v) for v in q.get(k) or [] if hay(v)][-6:] for k in ("tu", "otro")); x["tratos"] = [dict(nombre=t(o, "nombre"), pide=num(o.get("pide")), revisada=1 if o.get("revisada") else 0) for o in L("tratos") if hay(o.get("pide"))]
    if x["trato"] != "lista" and x["tu"]: x["precio"] = x["tu"][-1]
    N = c.get("notas") or {}; x["notas"] = {k: [[str(a or "").strip(), str(b or "").strip()] for a, b in N.get(k) or [] if str(b or "").strip()][:4] for k in ("tesis", "ventana", "mapa", "planb", "estructura", "pago", "cheque")}; x["escala"] = c.get("escala") or {}; x["deuda_nota"] = T("deuda_nota"); x["revision_t"] = c.get("revision_t") or {}
    x["supuestos"], x["pendientes"] = ([str(s) for s in ([c[k]] if isinstance(c.get(k), str) else c.get(k) or []) if str(s).strip()] for k in ("supuestos", "pendientes")); return x
def dinero(o):
    """Hoy y los diez años siguientes: lo que entra menos lo que sale"""
    if any(o["dinero"]): return (o["dinero"] + [0.] * 11)[:11] if len(o["dinero"]) > 1 else [o["dinero"][0]] + [0.] * 10
    return [0. if o["al_ano"] else -o["costo"]] + [o["deja"] * min(1, a / max(1, o["tarda"])) for a in range(1, 11)]   # si se paga cada año, «deja» ya viene restado
vale_razon = lambda s, x: s["vale"] if s["vale"] is not None else vale_anual(s["anual"], x["cuenta"]["r"], x["impuesto"], s["avance"] or x["cuenta"]["avance"])
con_razon = lambda x: any(s["vale"] is not None or s.get("dicha") for s in x["razones"])
valor_op = lambda o, x: o["valor"] if o["valor"] is not None else vpn(dinero(o)[1:], x["r"], x["g"], dinero(o)[0])
def serie_op(o, x):
    if any(o["serie"]): return (o["serie"] + [o["serie"][-1]] * 11)[:11]
    h, t = x["hoy"], max(.5, o["tarda"]); return [r2(h + (o["llega"] - h) * (0 if not a else .88 * min(1, a / t) + .12 * max(0, min(1, (a - t) / max(1, 10 - t))))) for a in range(11)] if o["llega"] else [h] * 11
def serie_compra(x, M):
    if any(x["serie"]): return (x["serie"] + [x["serie"][-1]] * 11)[:11]
    h, n = x["hoy"], len(M)
    if not x["llega"]: return [h] * 11
    if n > 1: return [r2(h + (x["llega"] - h) * sum(m <= 12 * a + .01 for m in M) / n) for a in range(11)]
    return [r2(h if a < M[0] / 12 - .01 else h + (x["llega"] - h) * (.75 + .25 * (a - M[0] / 12) / max(1, 10 - M[0] / 12))) for a in range(11)]
# ---------- las cuentas
def calcula(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None):
    """Los catorce pasos, con la misma forma que usan las gráficas de la página"""
    x = limpio(caso); es = idioma == "es"; T = lambda a, b: a if es else b; varias = x["trato"] == "lista"
    if precio is not None and not varias: x["precio"] = float(precio); x["tu"] = x["tu"][:-1] + [x["precio"]] if x["tu"] else [x["precio"]]
    for s in x["razones"]:
        if s.get("mas"): s["nombre"] = T(f"Otras {cu(s['mas'], idioma)}", f"{cu(s['mas'], idioma).capitalize()} more")
    # 2. Tesis: lo que vale sola, lo que cambia contigo y lo más que se paga
    baja = llega / 100 / (1 + x["r"]) ** (tarde / 12); Z = [[s["nombre"] or T("Sin nombre", "No name"), vale_razon(s, x) * baja, s["nota"]] for s in x["razones"]]; Z = [z for z in Z if z[1]]
    contigo = x["sola"] + sum(z[1] for z in Z) - x["integrar"]; quedas = x["quedas"]
    if maximo is not None: quedas = contigo - float(maximo)
    maxi = contigo - quedas if maximo is not None else red(contigo - quedas); quita = sum(h["monto"] for h in x["hallazgos"] if h["destino"] == "precio"); q9 = 0. if varias else quita; vale9 = contigo - q9; m9 = red(contigo - quedas - quita) if quita else maxi; tope = maxi if varias else m9   # el máximo que se enseña, ya redondeado, es el que se respeta
    veces = x["sola"] / x["ebitda"] if x["ebitda"] else 0
    e = dict(id=x["id"], dibujo=x["dibujo"] or "otra", nombre=x["nombre"], sola=red(x["sola"]), contigo=red(contigo), quedas=red(quedas), maximo=red(maxi), vale9=red(vale9), quita=red(q9), suma=round((contigo / x["sola"] - 1) * 100) if x["sola"] else 0, veces=round(veces, 1),
        cascada=[[T("Vale sola", "Stand-alone"), red(x["sola"]), x["sola_nota"]]] + [[a, red(v), n] for a, v, n in Z] + [[T("Integrarla", "Integration"), red(-x["integrar"]), x["integrar_nota"]]], unidad=T("Millones de ", "Million " if x["cuantas"] > 1 else "Millions of ") + (x["moneda"] or "pesos") + (T(" por ", " per ") + (x["una"] or T("empresa", "company")) if x["cuantas"] > 1 else ""))
    # 1. Caminos: comprar al máximo contra las otras opciones, a valor de hoy
    M = [x["mes"] + i * 12 / x["al_ano"] for i in range(x["cuantas"])]; S = sum(1 / (1 + x["r"]) ** (m / 12) for m in M); L = [[T("Comprar", "Buy"), serie_compra(x, M), round(M[-1] / 12, 1), red((maxi + x["integrar"]) * x["cuantas"]), quedas * S, 0]]
    L += [[o["nombre"] or T("Otro camino", "Another path"), serie_op(o, x), r2(o["tarda"]), red(o["costo"]), valor_op(o, x), 1 if o["al_ano"] else 0] for o in x["opciones"]]; mejor = max(((valor_op(o, x), i) for i, o in enumerate(x["opciones"]) if not o["sin"]), default=(0, -1))
    if mejor[0] <= 0: mejor = (0, -1)
    k = max(abs(q[4]) for q in L); L = [q[:4] + [(int(round(q[4])) if k >= 10 else round(q[4], 1 if k >= 1 else 2)), q[5]] for q in L]   # se comparan entre sí: todos con los mismos decimales
    lo, hi, mk = escala([0] + [v for q in L for v in q[1]], x["escala"].get("rutas"), True, n=2); e["rutas"] = dict(que=x["mide"] or T("Lo que mides", "Your measure"), tope=hi or 1, marcas=mk, L=L)
    # 3. Embudo y finalistas
    n = [x["embudo"]["total"]]
    for f in x["filtros"]: n.append(max(0, n[-1] - f["salen"]))
    e["embudo"] = dict(n=n, por=[f["por"] for f in x["filtros"]], agenda=[f["agenda"] for f in x["filtros"]], que=x["embudo"]["que"] or T("empresas", "companies"), fin=x["embudo"]["fin"] or T("finalistas", "finalists"))
    W = sum(q["peso"] for q in x["criterios"]) or 1; k = len(x["candidatas"]); de = x["embudo"]["de"]
    e["matriz"] = dict(C=[[q["nombre"], r2(q["peso"])] for q in x["criterios"]], F=[[q["nombre"], q["notas"], q["sigue"], round(sum(a["peso"] * b for a, b in zip(x["criterios"], q["notas"])) / W, 1)] for q in x["candidatas"]], de=de if str(k) in de else T(f"Las {k} candidatas", f"The {k} candidates") if k > 1 else T("La candidata", "The candidate"), si=x["embudo"]["si"] or T("Sigue", "Stays"), no=x["embudo"]["no"] or T("Sale", "Out"), gris=1 if x["filtros"] and x["filtros"][-1]["agenda"] else 0)
    # 4. Cuándo y con quién
    v = x["ventana"]; C = sorted([[q["nombre"], r2(q["anos"])] for q in x["candidatas"] if q["anos"] is not None], key=lambda q: q[1]); B = v["banda"] or [T("Preséntate aquí", "Reach out here")]
    e["ventana"] = dict(que=v["que"] or T("Años desde la señal", "Years since the signal"), nota=v["nota"], T=x["notas"]["ventana"])
    if v["grupos"]: e["ventana"]["G"] = [[g["nombre"], g["cuantos"], g["nota"], g["si"]] for g in v["grupos"]]
    else: lo, hi, mk = escala([v["fin"]] + [q[1] for q in C] + [1], x["escala"].get("ventana"), True, n=4); e["ventana"].update(C=C, x=v["x"] or T("Años", "Years"), ini=r2(v["ini"]), fin=r2(v["fin"]), tope=hi, marcas=x["escala"]["marcas"] if x["escala"].get("marcas") and hi == x["escala"].get("ventana", [0, 0])[1] else mk, banda=B)
    e["mapa"] = dict(P=[[q["nombre"] or T("Sin nombre", "No name"), q["hoy"], q["oferta"], 100 - i, q["papel"], q["como"]] for i, q in enumerate(x["personas"])], T=x["notas"]["mapa"])
    # 5. Acercamiento
    sub = x["como"] == "subasta"; base = BASE_ETAPAS[idioma][x["como"]]; E = []
    for i in range(4):
        q = x["etapas"][i] if i < len(x["etapas"]) else {}; b = base[i]; f = q.get("cifra") or ""; f = (T("Mes ", "Month ") + f"{num(f):g}" if re.fullmatch(r"[\d.]+", f) and not sub else f) or "–"
        E.append([b[0], f, q.get("docs") or b[1], [q.get("sabes") or b[2], q.get("obliga") or b[3]], q.get("objeto") if q.get("objeto") in OBJETOS else b[4], q.get("nivel") or b[5]])
    e["proceso"] = dict(que=x["proceso_que"] or (T("Compradores que entran a cada etapa", "Buyers entering each stage") if sub else T("Mes en que empieza cada etapa", "Month each stage starts")), nota=x["proceso_nota"] or (T("Subasta con banquero", "Banker-run auction") if sub else T("Trato directo", "Direct deal")), E=E)
    # 6. Forma de compra
    F = x["fiscal"]; anual = F["base"] / F["anos"] * F["impuesto"]; e["estructura"] = dict(compra={"acciones": T("Acciones", "Stock"), "activos": T("Activos", "Assets"), "capital": T("Capital", "New equity")}[x["forma"]], arriba=[0 if x["sin_acciones"] else 1, 1], C=[[q["nombre"] or T("Sin nombre", "No name"), 0 if x["sin_acciones"] else q["acciones"], q["activos"], q["tipo"]] for q in x["piezas"]], T=x["notas"]["estructura"])
    e["fiscal"] = dict(base=red(F["base"]), anual=ent(F["base"] / F["anos"]), ahorro=ent(anual), hoy=ent(sum(anual / (1 + x["r"]) ** i for i in range(1, F["anos"] + 1)) / (1 + x["r"]) ** (M[0] / 12)))
    # 7. Plan B: lo que deja la mejor salida, llevado al día en que se pagaría la compra
    b_dia = mejor[0] / S; con = red(vale9 - b_dia); piso = x["sola"]; lo, hi, mk = escala([piso, con, vale9, tope], x["escala"].get("planb"), aire=(.3, .22), n=4); op = x["opciones"][mejor[1]]["nombre"] if mejor[1] >= 0 else ""
    e["planb"] = dict(lo=lo, hi=hi, ejes=mk, sin=red(vale9), con=red(con), piso=red(piso), autoriza=red(tope), T=[[T("Tu plan B", "Your plan B"), T(f"{op}: deja {P0(mejor[0])} a valor de hoy", f"{op}: {P0(mejor[0])} in today’s value") if op else T("Ninguno: tu única salida es no comprar", "None: your only option is not to buy")]] + x["notas"]["planb"], op=op, hoy=ent(mejor[0]), dia=red(b_dia))
    # 9. Lo que encontró la revisión y que baja el precio
    e["areas"] = [[h["area"] or T("Área", "Area"), DEST.index(h["destino"]), h["que"] or T("Por revisar", "To be reviewed"), h["haces"] or T("Por decidir", "To be decided")] for h in x["hallazgos"]]
    # 13. Ofertas
    compra, renta = [], [-1, -1]
    if varias:
        G = sorted(x["tratos"], key=lambda q: q["pide"]); PZ = []
        for q in G:
            m = m9 if q["revisada"] else maxi; si = q["pide"] <= m + 1e-9; pz = q["pide"]
            if si: compra.append(q["pide"])
            elif q["revisada"] and q["pide"] <= maxi + 1e-9: renta = [r2(q["pide"]), red(m9)]
            PZ.append(r2(pz))
        PZ = [v + 1e-6 if v == renta[0] and i != next((j for j, w in enumerate(PZ) if w == renta[0]), -1) else v for i, v in enumerate(PZ)]; x["precio"] = round(sum(compra) / len(compra) + 1e-9, 1 if sum(compra) / len(compra) < 100 else 0) if compra else 0.
    tu, otro = [r2(v) for v in (x["tu"] or ([x["precio"]] if x["precio"] else []))], [r2(v) for v in x["otro"]]; acuerdo = x["trato"] == "directo" and bool(tu and otro and tu[-1] >= otro[-1]); pide = otro[-1] if otro else 0
    if x["trato"] == "directo" and tu and otro and len(tu) != len(otro):
        k = max(len(tu), len(otro)); tu, otro = ([L_[0]] * (k - len(L_)) + L_ for L_ in (tu, otro))
    if acuerdo: otro = otro[:-1] + [tu[-1]]
    V13 = (PZ + [tope]) if varias else tu + otro + [tope]; lo, hi, mk = escala(V13 or [0, 1], x["escala"].get("tope"), varias)
    # 10. Del precio al cheque
    pre = x["precio"]; an, ah = [q for q in x["pagos"] if q["oferta"]], [q for q in x["pagos"] if q["final"]]; ca, cf = 100 - sum(q["oferta"] for q in an), 100 - sum(q["final"] for q in ah); al = T("al cierre", "at closing"); orden = lambda L_, k: [[q["mes"], r2(q[k]), q["nombre"], q["tipo"]] for q in sorted(L_, key=lambda q: q["mes"])]
    e["pago"] = dict(antes=[[0, r2(ca), al, "cierre"]] + orden(an, "oferta"), ahora=[[0, r2(cf), al, "cierre"]] + orden(ah, "final"), T=x["notas"]["pago"])
    R = [[T("Precio", "Price"), r2(pre), 0]]; t = pre; pico = pre
    if x["deuda"] or x["caja"] or x["faltante"]:
        for a, v, q in ((T("Deuda", "Debt"), -x["deuda"], 1), (T("Caja", "Cash"), x["caja"], 2), (T("Capital de trabajo", "Working capital"), -x["faltante"], 1)):
            if v: R.append([a, r2(v), q]); t += v; pico = max(pico, t)
        R.append([T("Para los socios", "For the owners") if x["forma"] == "acciones" else T("Para quien vende", "For the seller"), r2(t), 0])
    neto = t; gar = sum(q["final"] for q in ah if q["tipo"] == "garantia") * pre / 100; dep = sum(q["final"] for q in ah if q["tipo"] == "si") * pre / 100
    for q in sorted(ah, key=lambda q: q["mes"]): v = q["final"] * pre / 100; R.append([q["corto"] + T(", mes ", ", month ") + str(q["mes"]), r2(-v), 3 if q["tipo"] == "garantia" else 4]); t -= v
    R.append([T("Cobran al cierre", "To owners at closing") if x["forma"] == "acciones" else T("Cobra al cierre", "To seller at closing"), r2(t), 0]); cobra = t; e["cheque"] = dict(que="", L=R, T=x["notas"]["cheque"], tope=r2(pico) or 1)
    rev = next((q for q in x["tratos"] if q["revisada"]), None) if varias else dict(pide=pide or pre)
    if quita and rev: lo9, hi9, _ = escala([maxi, m9, rev["pide"]], x["escala"].get("revision"), True); e["revision"] = dict(antes=red(maxi), ahora=red(m9), pide=r2(rev["pide"]), tope=hi9, que=x["revision_t"].get("que") or T("Precio máximo que puedes pagar", "Your maximum price"), n=x["revision_t"].get("n") or T("Después de la revisión", "After due diligence"))
    # la decisión y lo que cambia con ella
    un = [(s["nombre"], vale_razon(s, x) * baja) for s in x["razones"] if not s["responsable"] and vale_razon(s, x) > 0]; d = decide(x, e, dict(maxi=tope, contigo=vale9, un=sum(v for _, v in un), quien=[n for n, _ in un], S=S, con=con, pide=pide, acuerdo=acuerdo, compra=compra, mejor=mejor[0], op=op, llega=llega, tarde=tarde, cobra=cobra, n=len(x["tratos"]), m_firmado=tope), idioma); no = d["bien"] is False; e["decision"] = d; una = len(M) == 1
    e["cierre"] = dict(tipo={"subasta": "puja", "directo": "acuerdo", "lista": "lista"}[x["trato"]], maximo=red(tope), lo=lo, hi=hi, ejes=mk, tu=tu, otro=otro, P=PZ if varias else [], renta=renta, junta=acuerdo, fin=T("Te retiras", "You walk away") if no and x["trato"] == "subasta" else T("Acuerdas", "You agree") if acuerdo else T("Ganas", "You gain") if x["trato"] == "subasta" and tu and tu[-1] > pide else T("Tu oferta", "Your offer"), depende=r2(dep))
    ref = max(pide, pre) if no and not varias else pre; e["si_paga"] = dict(precio=r2(ref), queda=red(vale9 - ref), hoy=r2((vale9 - ref) * (S if una else S / len(M)))); e["precio"] = None if no and not varias else r2(pre) or None; e["planb_n"], e["planb_v"] = (op or T("Plan B", "Plan B")), ent(mejor[0]); e["gana"] = r2(contigo * len(compra) - sum(compra)) if varias else r2(vale9 - pre)
    # títulos que dependen de cómo va el trato
    ganada = not no; perdio = no and x["trato"] == "subasta" and pide > pre; e["cheque"]["que"] = (T("Si ganara con su última oferta", "If its last bid won") if perdio else T("Una compra típica", "A typical deal") if varias else T("Del precio a lo que cobra quien vende", "From price to what the seller collects"))
    Q = x["carta"]; dice = T(f"{pc(ca)} al cierre", f"{pc(ca)} at closing"); e["loi"] = dict(que=Q["que"] or (T("Primera oferta en la subasta", "First bid in the auction") if x["como"] == "subasta" else T("Carta de intención (LOI)", "Letter of intent (LOI)")), nota=T("Millones de ", "Millions of ") + (x["moneda"] or "pesos"), R=[[T("Precio", "Price"), P(Q["precio"]) + (", " + Q["nota"] if Q["nota"] else ""), 0]] + [[q["nombre"], q["dice"], q["obliga"]] for q in Q["renglones"][:1]] + [[T("Cómo paga", "How it pays"), dice, 0]] + [[q["nombre"], q["dice"], q["obliga"]] for q in Q["renglones"][1:]])
    n_c = len(x["contratos"]); PAL = {"es": ["", "La compraventa", "La compraventa y un contrato más", "La compraventa y dos contratos más", "La compraventa y tres contratos más", "La compraventa y cuatro contratos más", "La compraventa y cinco contratos más", "La compraventa y seis contratos más"], "en": ["", "The purchase agreement", "Purchase agreement plus one contract", "Purchase agreement plus two contracts", "Purchase agreement plus three contracts", "Purchase agreement plus four contracts", "Purchase agreement plus five contracts", "Purchase agreement plus six contracts"]}[idioma]
    e["contratos"] = dict(que=T("Lo que habría que firmar", "What would have to be signed") if no else T("Lo que se firma en cada compra", "What gets signed in each deal") if varias else T("Lo que se firma", "What gets signed"), nota=PAL[n_c], L=[[q["nombre"] or T("Sin nombre", "No name"), q["con"] or T("Por definir", "To be defined"), q["asegura"] or T("Por definir", "To be defined"), q["dibujo"] or ("contrato" if i % 2 == 0 else "carta"), q["vendedor"]] for i, q in enumerate(x["contratos"])])
    # 12. Cláusulas
    def dice_cl(v, u): return (T("Nada", "None") if not v and u == "anos" else pc(v) if u == "%" else f"{v:g} " + (T("meses", "months") if u == "meses" else T("año" if v == 1 else "años", "year" if v == 1 else "years")))
    A = []
    for q in x["clausulas"]:
        if q["vendedor"] is None or q["tu"] is None: continue
        a, b = q["vendedor"], q["tu"]; c = q["acuerdo"]; pos = .5 if c is None or a == b else min(1, max(0, (c - a) / (b - a))); s = T("Sin acuerdo", "No agreement") if c is None else dice_cl(c, q["unidad"]) + (f", {P(c * pre / 100)}" if q["unidad"] == "%" and c * pre / 100 >= .05 else ""); A.append([q["nombre"], dice_cl(a, q["unidad"]), dice_cl(b, q["unidad"]), round(pos, 3), s])
    e["abogados"] = dict(que=T("Lo que propone con su oferta", "What it proposes with its bid") if perdio else T("Las cláusulas que se pelean", "The clauses under negotiation"), nota=T("Porcentajes del precio", "Percentages of the price"), L=A)
    cl = {q["clave"]: q["acuerdo"] for q in x["clausulas"] if q["clave"] and q["acuerdo"] is not None}; desde, hasta = cl.get("desde", 0) * pre / 100, cl.get("tope", 0) * pre / 100; rec = x["reclamo"]; reg = min(max(0, rec - desde), hasta) if hasta else 0.; e["reclamo"] = dict(monto=r2(rec), pones=r2(rec - reg), regresa=r2(reg), tope=r2(hasta), garantia=r2(gar), plazo=cl.get("plazo", 0))
    # 14. Cierre
    paga = cobra + gar; din = T(f"{P(cobra)} a quien vende y {P(gar)} en garantía", f"{P(cobra)} to the seller and {P(gar)} in escrow") if gar else T(f"{P(cobra)} a quien vende", f"{P(cobra)} to the seller")
    e["condiciones"] = dict(que=T("Lo que habría faltado para cerrar", "What would have been needed to close") if no else T("Lo que falta para cerrar", "What is needed to close"), nota=(T("Perdió la subasta y no firma", "Lost the auction and doesn’t sign") if perdio else T("No compra y no firma", "No deal, no signature")) if no else T("Cada barrera es una condición", "Each barrier is a condition"), que2=T("Lo que se habría entregado ese día", "What would have changed hands that day") if no else T("Lo que se entrega ese día", "What changes hands that day"), nota2=T("Perdió la subasta y no firma", "Lost the auction and doesn’t sign") if perdio else T("No compra y no firma", "No deal, no signature") if no else T("El dinero cambia por la empresa", "Money changes hands for the company"),
        C=[[q["nombre"] or T("Sin nombre", "No name"), q["que"], 0 if no else q["listo"]] for q in x["condiciones"]], D=[[q["nombre"], q["que"]] for q in x["entregas"]] + [[T("Dinero", "Money"), din]], **({"nofirma": 1} if no else {})); e["paga"] = r2(paga); e["cobra"] = r2(cobra); e["garantia"] = r2(gar); e["despues"] = r2(gar + dep)
    # crédito
    k = x["credito"]; e["deuda"] = max(0, round(k["veces"] * (k["propio"] + k["comprado"]) - k["debes"])) if k["hay"] else None; e["tesis"] = x["notas"]["tesis"][:3] + ([[T("Pide prestado", "Borrows"), T(f"Hasta {P(e['deuda'])}", f"Up to {P(e['deuda'])}") + (x["deuda_nota"] and f" ({x['deuda_nota']})" or T(f" ({k['veces']:g} × EBITDA de ambas)", f" ({k['veces']:g} × combined EBITDA)"))]] if k["hay"] else []); e["a_pagar"] = r2(sum(compra) if varias else pre); return e
def decide(x, e, d, i):
    """La respuesta en dos renglones: si se compra, hasta cuánto y por qué"""
    es = i == "es"; T = lambda a, b: a if es else b; mx, ct, pr = d["maxi"], d["contigo"], x["precio"]; M = lambda v: P(v, red); R = lambda v: P(v, lambda y: int(round(y, 2)) if round(y, 2) == int(round(y, 2)) else round(y, 2)); pr = round(pr, 2); un = d["un"]; Q = [f"«{q}»" if es else f"“{q}”" for q in d["quien"]]; quien = junta(Q, i) if len(Q) < 3 else T(f"{cu(len(Q), i)} beneficios", f"{cu(len(Q), i)} benefits"); muchos = len(Q) > 2; nadie = T(f"{quien} no tienen responsable" if muchos else f"nadie responde por {quien}", f"{quien} have no assigned lead" if muchos else f"no lead is assigned to {quien}"); sin = T("Sin ese beneficio", "Without it") if len(Q) == 1 else T("Sin esos beneficios", "Without them"); ap = d["llega"] != 100 or d["tarde"]; res = lambda b, s, t="": dict(bien=b, s=s, d=t)
    if not x["sola"] or not con_razon(x) or not x["tiene_quedas"]: return res(None, T("Escribe cuánto vale la empresa sola, una razón por la que vale más contigo y tu ganancia mínima.", "Enter the company’s stand-alone value, one reason it is worth more with you, and your minimum gain."))
    if d["m_firmado"] <= 0: return res(False, T("Así no conviene a ningún precio.", "At these numbers, no price works."), T(f"Vale {P(ct, red)} millones contigo y quieres ganar por lo menos {P(x['quedas'], red)}.", f"The business is worth {P(ct, red)} million with you, and you want to gain at least {P(x['quedas'], red)}."))
    vs = T(f"Con tu plan B, «{d['op']}», ganas {P0(d['mejor'])}.", f"With your plan B, “{d['op']}”, you gain {P0(d['mejor'])}.") if d["op"] else ""; hoy = lambda p: (ct - p) * d["S"] / x["cuantas"]
    if x["trato"] == "lista":
        n, k = d["n"], len(d["compra"]); q = x["varias"] or T("empresas", "companies")
        if not n: return res(None, T(f"Puedes pagar hasta {M(mx)} millones por cada una.", f"You can pay up to {M(mx)} million for each one."), T("Escribe cuánto pide cada dueño en el paso 13.", "Enter what each owner asks in step 13."))
        if not k: return res(False, T(f"No compres ninguna: todas piden más de {M(mx)} millones.", f"Do not buy any: they all ask more than {M(mx)} million."), vs)
        if un > 0 and max(d["compra"]) > red(mx - un) + 1e-9: return res(None, T(f"Todavía no compres: {nadie}.", f"Do not buy yet: {nadie}."), T(f"{sin}, tu precio máximo es {M(max(0, mx - un))} millones por cada una.", f"{sin}, your maximum price is {M(max(0, mx - un))} million for each one."))
        return res(True, T(f"Compra {k} de {n} {q}", f"Buy {k} of {n} {q}") + (T(" en esta ronda.", " this round.") if x["cuantas"] > n else "."), T(f"{f'Pagas {R(pr)} millones y vale {P(ct, red)} contigo.' if k == 1 else f'Pagas {R(pr)} millones en promedio y cada una vale {P(ct, red)} contigo.'} {'La otra pide más de tu precio máximo.' if n - k == 1 else 'Las demás piden más de tu precio máximo.' if n > k else 'Ninguna rebasa tu precio máximo.'}", f"{f'You pay {R(pr)} million, and it is worth {P(ct, red)} with you.' if k == 1 else f'You pay {R(pr)} million on average, and each is worth {P(ct, red)} with you.'} {'The other asks more than your maximum price.' if n - k == 1 else 'The rest ask more than your maximum price.' if n > k else 'None exceeds your maximum price.'}"))
    con = d["con"] if d["op"] and d["mejor"] > 0 else mx; por = con < mx - 1e-9; cap = min(mx, con); arriba = T(f"Arriba de {M(con)} ganas más con «{d['op']}»", f"Above {M(con)}, you gain more with “{d['op']}”")
    if por and con <= 0: return res(False, T(f"No compres: ganas más con «{d['op']}».", f"Do not buy: you gain more with “{d['op']}”."), T(f"Con «{d['op']}» ganas {P0(d['mejor'])} millones a valor de hoy.", f"With “{d['op']}”, you gain {P0(d['mejor'])} million in today’s value."))
    if not pr and un > 0:
        b = cap - un; return res(None, T(f"Puedes pagar hasta {M(cap)} millones si {'cada beneficio tiene responsable' if muchos else 'alguien responde por ' + quien}.", f"You can pay up to {M(cap)} million if {'every benefit has a lead' if muchos else 'a lead is assigned to ' + quien}."), ((T(f"{sin}, hasta {M(b)}. ", f"{sin}, up to {M(b)}. ") if b > 0 else T(f"{sin}, no conviene a ningún precio. ", f"{sin}, no price works. ")) + (f"{arriba}." if por else vs)).strip())
    if not pr and por: return res(None, T(f"Puedes pagar hasta {M(cap)} millones.", f"You can pay up to {M(cap)} million."), T(f"{arriba}: {P0(d['mejor'])} a valor de hoy. Vale {P(x['sola'], red)} sola y {P(ct, red)} contigo.", f"{arriba}: {P0(d['mejor'])} in today’s value. The business is worth {P(x['sola'], red)} stand-alone and {P(ct, red)} with you."))
    if not pr: return res(None, T(f"Puedes pagar hasta {M(mx)} millones.", f"You can pay up to {M(mx)} million."), T(f"Vale {P(x['sola'], red)} sola y {P(ct, red)} contigo. {vs}", f"The business is worth {P(x['sola'], red)} stand-alone and {P(ct, red)} with you. {vs}").strip())
    causa = T(f"Con {d['llega']:g}% de los beneficios" + (f" y {d['tarde']} meses de retraso" if d["tarde"] else "") + ", tu", f"With {d['llega']:g}% of the benefits" + (f" and a {d['tarde']}-month delay" if d["tarde"] else "") + ", your") if ap else T("Tu", "Your")
    if d["pide"] > pr and x["trato"] == "subasta" and d["pide"] > mx: h = hoy(d["pide"]); return res(False, T(f"No compres: otro comprador ofrece {R(d['pide'])} millones y tu precio máximo es {M(mx)}.", f"Do not buy: another buyer offers {R(d['pide'])} million and your maximum price is {M(mx)}."), T(f"A {R(d['pide'])} de contado {'ganarías' if h >= 0 else 'perderías'} {P0(abs(h))} a valor de hoy. {vs}", f"At {R(d['pide'])} in cash, you would {'gain' if h >= 0 else 'lose'} {P0(abs(h))} in today’s value. {vs}").strip())
    if pr > mx + 1e-9:
        if pr > ct: return res(False, T(f"No compres a {R(pr)} millones: pagas más de lo que vale para ti.", f"Do not buy at {R(pr)} million: you would pay more than the business is worth to you."), T(f"{causa} precio máximo es {M(mx)} y contigo vale {P(ct, red)}. {vs}", f"{causa} maximum price is {M(mx)}, and the business is worth {P(ct, red)} with you. {vs}").strip())
        return res(False, T(f"No compres a {R(pr)} millones: rebasa tu precio máximo.", f"Do not buy at {R(pr)} million: it exceeds your maximum price."), T(f"{causa} precio máximo es {M(mx)}. A {R(pr)} ganarías {P0(hoy(pr))} a valor de hoy. {vs}", f"{causa} maximum price is {M(mx)}. At {R(pr)}, you would gain {P0(hoy(pr))} in today’s value. {vs}").strip())
    if pr > d["con"] + 1e-9: return res(False, T(f"No compres a {R(pr)} millones: te conviene más «{d['op']}».", f"Do not buy at {R(pr)} million: “{d['op']}” earns you more."), T(f"Con la compra ganas {P0(hoy(pr))} a valor de hoy. {vs}", f"Buying earns you {P0(hoy(pr))} in today’s value. {vs}"))
    va = d["pide"] if pr < d["pide"] <= cap + 1e-9 else pr
    if un > 0 and va > red(cap - un) + 1e-9: return res(None, T(f"Todavía no compres: {nadie}.", f"Do not buy yet: {nadie}."), ((T(f"{sin}, tu precio máximo es {M(cap - un)} millones y ", f"{sin}, your maximum price is {M(cap - un)} million and ") + (T(f"ofreces {R(pr)}.", f"you offer {R(pr)}.") if va == pr else T(f"piden {R(va)}.", f"they ask {R(va)}."))) if cap - un > 0 else T(f"{sin}, no conviene a ningún precio.", f"{sin}, no price works.")))
    f = [c["nombre"] for c in x["condiciones"] if not c["listo"]]; fal = (T(" Falta una condición para cerrar.", " One closing condition is still open.") if len(f) == 1 else T(f" Faltan {cu(len(f), i)} condiciones para cerrar.", f" {cu(len(f), i).capitalize()} closing conditions are still open.")) if f else ""; gana = T(f"Vale {P(ct, red)} contigo y ganas {P(ct - pr, red)}.", f"The business is worth {P(ct, red)} with you, and you gain {P(ct - pr, red)}.")
    if d["pide"] > pr:
        if d["pide"] > cap + 1e-9:
            su = x["trato"] == "subasta"; mas_ = red(cap - un) - pr; mien = T(f" mientras {quien} no tengan responsable" if muchos else f" mientras nadie responda por {quien}", f" while {nadie}") if un > 0 else ""; q = T("otro comprador ofrece" if su else "piden", "another buyer offers" if su else "they ask"); sube = T(f"Ofreces {R(pr)} y puedes subir {P(mas_)} más{mien}. ", f"You offer {R(pr)} and can go up another {P(mas_)}{mien}. ") if mas_ > .005 else T(f"Ofreces {R(pr)} y ya no puedes subir. ", f"You offer {R(pr)} and cannot go higher. ")
            return res(None, T(f"Todavía no compres: {q} {R(d['pide'])} millones y te conviene pagar hasta {M(cap)}." if por else f"Todavía no compres: {q} {R(d['pide'])} millones y tu precio máximo es {M(mx)}.", f"Do not buy yet: {q} {R(d['pide'])} million, and buying only beats your plan B up to {M(cap)}." if por else f"Do not buy yet: {q} {R(d['pide'])} million, and your maximum price is {M(mx)}."), (sube + (arriba + "." if por else vs)).strip())
        return res(True, T(f"Puedes subir hasta {M(cap - un)} millones: {'el rival ofrece' if x['trato'] == 'subasta' else 'piden'} {R(d['pide'])}.", f"You can go up to {M(cap - un)} million: {'the rival offers' if x['trato'] == 'subasta' else 'they ask'} {R(d['pide'])}."), T(f"A {R(d['pide'])} todavía ganas {P(ct - d['pide'], red)}.", f"At {R(d['pide'])}, you still gain {P(ct - d['pide'], red)}.") + fal)
    dep = sum(q["final"] for q in x["pagos"] if q["tipo"] == "si"); return res(True, T(f"Compra y paga hasta {R(pr)} millones." if dep else f"Compra en {R(pr)} millones.", f"Buy, and pay up to {R(pr)} million." if dep else f"Buy at {R(pr)} million."), gana + (f" {arriba}." if por else T(f" Tu precio máximo es {M(mx)}", f" Your maximum price is {M(mx)}") + (T(f", o {M(mx - un)} si {nadie}.", f", or {M(mx - un)} if {nadie}.") if un > 0 else ".")) + fal)
OBJETOS = ("ficha", "memo", "archivo", "contrato", "contratos", "carta", "prueba", "cafe")
BASE_ETAPAS = {"es": dict(subasta=[["Conocer", "Ficha (teaser) y confidencialidad (NDA)", "Qué vende, sin decir quién", "A guardar confidencialidad", "ficha", 1], ["Ofertar", "Memorándum (CIM) y primera oferta", "Las cifras, según el vendedor", "A pagar tus gastos, pero el precio sigue abierto", "memo", 1], ["Comprobar", "Directivos y cuarto de datos (data room)", "Qué cifras son ciertas", "A pagar a tus abogados y contadores", "archivo", 2], ["Firmar", "Ajuste de valor, oferta final y contrato", "Qué falta para cerrar", "A comprar, si se cumple lo pactado", "contrato", 4]],
        directo=[["Conocer", "Un café y confidencialidad", "Por qué vende y cuándo", "A guardar confidencialidad", "cafe", 1], ["Ofertar", "Carta de intención (LOI)", "Cuánto pide", "A pagar tus gastos, y el dueño te espera", "carta", 1], ["Comprobar", "Cuarto de datos (data room)", "Qué cifras son ciertas", "A pagar la revisión", "archivo", 2], ["Firmar", "Ajuste de valor y contrato", "Qué falta para cerrar", "A comprar, si se cumple lo pactado", "contrato", 4]]),
    "en": dict(subasta=[["Meet", "Anonymous teaser and NDA", "What is for sale, not who sells", "To keep it confidential", "ficha", 1], ["Offer", "Memorandum (CIM) and first bid", "The numbers, per the seller", "To pay your costs, but price stays open", "memo", 1], ["Check", "Management meeting and data room", "Which numbers are true", "To pay your lawyers and accountants", "archivo", 2], ["Sign", "Price adjustment, final bid, and contract", "What is needed to close", "To buy, if the conditions are met", "contrato", 4]],
        directo=[["Meet", "Coffee and an NDA", "Why they sell and when", "To keep it confidential", "cafe", 1], ["Offer", "Letter of intent (LOI)", "How much they ask", "To pay your costs, and no other buyers", "carta", 1], ["Check", "Data room", "Which numbers are true", "To pay for due diligence", "archivo", 2], ["Sign", "Price adjustment and contract", "What is needed to close", "To buy, if the conditions are met", "contrato", 4]])}
# ---------- lo que se lee en cada paso
def huecos(x, e, i):
    """Qué falta escribir para que la gráfica de cada paso tenga sentido; uno por cada vista"""
    T = lambda a, b: a if i == "es" else b; no = e["sola"] <= 0 or len(e["cascada"]) < 3; val = T("Escribe en el paso 2 cuánto vale sola y por qué vale más contigo.", "In step 2, enter the company’s stand-alone value and why it is worth more with you.")
    return dict(caminos=["" if x["opciones"] and max(v for q in e["rutas"]["L"] for v in q[1]) > 0 and any(e["rutas"]["L"][0][1]) else T("Escribe otro camino y a cuánto llega cada uno en el año 10.", "Enter another path and how far each one gets by year 10.")],
        tesis=[T("Escribe cuánto vale la empresa sola y por qué vale más contigo.", "Enter the company’s stand-alone value and why it is worth more with you.") if no else T("Con estos datos no conviene a ningún precio.", "At these numbers, no price works.") if e["maximo"] <= 0 else T("Escribe tu ganancia mínima.", "Enter your minimum gain.") if e["quedas"] <= 0 and not x["tiene_quedas"] else ""],
        embudo=["" if e["embudo"]["n"][0] > 0 and len(e["embudo"]["n"]) > 1 else T("Escribe cuántas empresas revisaste y por qué sale cada grupo.", "Enter how many companies you screened and why each group drops out."), "" if e["matriz"]["C"] and e["matriz"]["F"] else T("Escribe tus criterios y califica a cada candidata.", "Enter your criteria and score each candidate.")],
        ventana=["" if e["ventana"].get("G") or e["ventana"].get("C") else T("Escribe cuántos años han pasado desde la señal en cada candidata.", "Enter how many years have passed since each candidate’s signal.")] + ["" if e["mapa"]["P"] else T("Escribe quién presenta, quién influye y quién firma.", "Enter who introduces you, who has influence, and who signs.")] * 2,
        proceso=["", ""], estructura=["" if e["estructura"]["C"] else T("Escribe qué te llevas y qué se queda.", "Enter what you take and what stays.")] * 3, planb=[val if no or e["maximo"] <= 0 else ""] * 2, loi=["" if x["carta"]["precio"] > 0 else T("Escribe tu primera oferta.", "Enter your first offer.")] * 2,
        revision=["" if any(h["que"] for h in x["hallazgos"]) else T("Escribe qué encontró cada especialista.", "Enter what each specialist found.")] * 2, pago=["", "" if x["precio"] > 0 else T("Escribe el precio que acordaste o tu última oferta.", "Enter the agreed price or your last offer.")], contratos=["" if e["contratos"]["L"] else T("Escribe qué contratos hay que firmar.", "Enter which contracts must be signed.")] * 2,
        abogados=["" if e["abogados"]["L"] else T("Escribe lo que pide el vendedor y lo que pides tú en cada cláusula.", "For each clause, enter what the seller asks and what you ask.")] * 2, tope=[val if no or e["maximo"] <= 0 else "" if e["cierre"]["P"] or e["cierre"]["tu"] else T("Escribe tus ofertas y lo que piden.", "Enter your offers and what they ask.")], cierre=["" if e["condiciones"]["C"] else T("Escribe qué tiene que pasar antes de pagar.", "Enter what has to happen before you pay.")] * 2)
def frases(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None, _x=None, _e=None):
    """Una oración por paso y por vista, con los números de este caso"""
    x = _x or limpio(caso); e = _e or calcula(caso, idioma, llega, tarde, precio, maximo); i = idioma; es = i == "es"; T = lambda a, b: a if es else b; H = huecos(x, e, i); L = e["rutas"]["L"]; o = sorted((q for q, z in zip(L[1:], x["opciones"]) if not z["sin"]), key=lambda q: -q[4]); u = lambda b, s: b if re.search(r"[A-ZÁÉÍÓÚÑ]", b[1:]) or b.split(" ")[0].endswith(".") else b[:1].lower() + b[1:]; S = {}
    c = L[0][4]; S["caminos"] = [(T(f"Si compras a tu precio máximo ganas {P0(c)} millones a valor de hoy, y con «{o[0][0]}» ganas {P0(o[0][4])}.", f"Buying at your maximum price earns {P0(c)} million in today’s value, while “{o[0][0]}” earns {P0(o[0][4])}.") if c >= o[0][4] else T(f"Con «{o[0][0]}» ganas más que si compras: {P0(o[0][4])} millones contra {P0(c)}, a valor de hoy.", f"“{o[0][0]}” earns more than buying: {P0(o[0][4])} million vs. {P0(c)}, in today’s value.")) if o else ""]
    S["tesis"] = [T(f"Vale {P(e['sola'], red)} millones sola y {P(e['contigo'], red)} contigo. Tu precio máximo es {P(e['maximo'])}.", f"The business is worth {P(e['sola'], red)} million stand-alone and {P(e['contigo'], red)} with you. Your maximum price is {P(e['maximo'])}.") + (T(f" Con lo que encontró la revisión, baja a {P(e['cierre']['maximo'])}.", f" After due diligence, it drops to {P(e['cierre']['maximo'])}.") if e["quita"] > 0 else "")]
    n = e["embudo"]["n"]; F = sorted(e["matriz"]["F"], key=lambda q: -q[3]); si = [q[0].split(",")[0] for q in F if q[2]]; baj = [q for q in F if not q[2]]; S["embudo"] = [T(f"Revisaste {n[0]:,} {e['embudo']['que']} y {'no queda ninguna opción' if n[-1] == 0 else f'siguen {n[-1]:,} sin descartar' if n[-1] == n[0] else 'queda 1' if n[-1] == 1 else f'quedan {n[-1]:,}'}.", f"You screened {n[0]:,} {e['embudo']['que']} and {'none are left' if n[-1] == 0 else f'all {n[-1]:,} remain' if n[-1] == n[0] else '1 is left' if n[-1] == 1 else f'{n[-1]:,} are left'}."), (T(f"{'Sigue' if len(si) == 1 else 'Siguen'} {junta(si, i)}. ", f"{junta(si, i)} {'stays' if len(si) == 1 else 'stay'}. ") if si else "") + (T(f"La mejor calificada es {F[0][0].split(',')[0]}, con {F[0][3]:.1f} de 5.", f"{F[0][0].split(',')[0]} scores highest, at {F[0][3]:.1f} of 5.") if F and F[0][3] > 0 else "" if si else T("Califica del 1 al 5 a cada candidata.", "Score each candidate from 1 to 5."))]
    V = e["ventana"]; den = [q[0].split(",")[0] for q in V.get("C", []) if V["ini"] <= q[1] <= V["fin"]]; g = [q for q in V.get("G", []) if q[3]]; M = x["personas"]; fi, ve_ = [u(q["nombre"], 0) for q in M if q["papel"] == "firma"], [u(q["nombre"], 0) for q in M if q["papel"] == "veto"]; ay = sum(q["oferta"] >= 2 for q in M); m1 = " ".join(y[:1].upper() + y[1:] + "." for y in ([T(f"{'firma' if len(fi) == 1 else 'firman'}: {junta(fi, i)}", f"signed by: {junta(fi, i)}")] if fi else [T("falta saber quién firma", "you still need to know who signs")]) + ([T(f"{'puede' if len(ve_) == 1 else 'pueden'} frenar la venta: {junta(ve_, i)}", f"can block the deal: {junta(ve_, i)}")] if ve_ else []))
    S["ventana"] = [T(f"Es buen momento para llamar a {junta(den, i)}.", f"Now is a good time to call {junta(den, i)}.") if den else T(f"Es buen momento para llamar a {sum(q[1] for q in g)} de {sum(q[1] for q in V['G'])}.", f"Now is a good time to call {sum(q[1] for q in g)} of {sum(q[1] for q in V['G'])}.") if g else T("Todavía no es momento de llamar a ninguna. Ponlas en la agenda.", "It is still too early to call any of them. Put them on the call list."), m1, T(f"Cuando ofertas, {'no te contesta ninguna' if ay == 0 else 'te contesta una' if ay == 1 else f'te contestan {cu(ay, i)}'} de {cu(len(M), i)} personas.", f"When you make an offer, {'none' if ay == 0 else cu(ay, i)} of {cu(len(M), i)} people {'takes' if ay == 1 else 'take'} your call.")]
    E = e["proceso"]["E"]; S["proceso"] = [T(f"Antes de firmar ya sabes {u(E[2][3][0], 0)}.", f"Before you sign, you already know {u(E[2][3][0], 0)}."), T("Antes de firmar la compraventa solo arriesgas tus propios gastos. Al firmarla debes comprar, si se cumple lo pactado.", "Before signing the purchase agreement, you risk only your own expenses. Once you sign, you must buy if conditions are met.")]
    Z = e["estructura"]["C"]; mal = lambda k: [u(q[0], 0) for q in Z if q[3] == "mal" and q[k]]; fir = [u(q[0], 0) for q in Z if q[3] == "firma" and q[2]]
    S["estructura"] = [T("Aquí no hay acciones que comprar.", "There is no stock to buy here.") if x["sin_acciones"] else (T(f"Si compras acciones, te llevas también {junta(mal(1), i)}.", f"If you buy stock, you also take on {junta(mal(1), i)}.") if mal(1) else T("Si compras acciones, la empresa sigue igual y solo cambia de dueño.", "If you buy stock, the company stays the same and only the owner changes.")), ((T(f"Si compras activos, todavía respondes por {junta(mal(2), i)}. ", f"If you buy assets, you are still liable for {junta(mal(2), i)}. ") if mal(2) else T("Si compras activos, casi todos los riesgos se quedan con quien vende. ", "If you buy assets, most risks stay with the seller. ")) + (T(f"Alguien más tiene que autorizar que pasen a tu nombre: {junta(fir, i)}.", f"Someone else must approve these transfers: {junta(fir, i)}.") if fir else "")).strip(), T("Con capital nuevo, formas una sociedad con el dueño y tu dinero entra al negocio.", "With new equity, you form a company with the owner and your cash goes into the business.") if x["sin_acciones"] else T("Con capital nuevo, tu dinero entra a la empresa y los socios actuales no cobran.", "With new equity, your cash goes into the company and current owners take no cash out.")]
    B = e["planb"]; S["planb"] = [T(f"Sin plan B podrías pagar hasta {P(B['sin'], red)} millones y no ganar nada.", f"Without a plan B, you could pay up to {P(B['sin'], red)} million and gain nothing."), T(f"A {P(B['con'])} millones comprar deja lo mismo que «{B['op']}». Tu precio máximo es {P(B['autoriza'])}.", f"At {P(B['con'])} million, buying breaks even with “{B['op']}”. Your maximum price is {P(B['autoriza'])}.") if B["op"] else T("No tienes un plan B que gane dinero. Busca uno antes de ofertar.", "You have no plan B that makes money. Find one before making an offer.")]
    Q = x["carta"]; ob = [u(q["nombre"], 0) for q in Q["renglones"] if q["obliga"]]; S["loi"] = [T(f"Tu primera oferta, {P(Q['precio'])} millones, rebasa tu precio máximo de {P(e['cierre']['maximo'])}.", f"Your first offer, {P(Q['precio'])} million, exceeds your maximum price of {P(e['cierre']['maximo'])}.") if Q["precio"] > e["cierre"]["maximo"] > 0 else T(f"Empiezas en {P(Q['precio'])} millones y puedes llegar a {P(e['cierre']['maximo'])}.", f"You start at {P(Q['precio'])} million and can go up to {P(e['cierre']['maximo'])}."), T(f"La carta te obliga en: {junta(ob, i, 5)}. El precio todavía puede cambiar.", f"The letter binds you on: {junta(ob, i, 5)}. The price can still change.") if ob else T("Esta carta no te obliga a nada.", "This letter does not bind you to anything.") if Q["renglones"] else T("Escribe qué dice la carta sobre exclusividad, confidencialidad y gastos.", "Enter what the letter says about exclusivity, confidentiality, and costs.")]
    A = x["hallazgos"]; k = [h for h in A if h["destino"] != "nada"]; ng = lambda t: sum(h["destino"] == t for h in A); par = [s for s in ((T("un hallazgo baja el precio" if ng("precio") == 1 else f"{cu(ng('precio'), i)} bajan el precio", "one finding lowers the price" if ng("precio") == 1 else f"{cu(ng('precio'), i)} lower the price")) if ng("precio") else "", (T("un hallazgo se cubre con dinero en garantía" if ng("garantia") == 1 else f"{cu(ng('garantia'), i)} se cubren con dinero en garantía", "one is covered by escrow" if ng("garantia") == 1 else f"{cu(ng('garantia'), i)} are covered by escrow")) if ng("garantia") else "", (T("uno es condición para cerrar" if ng("condicion") == 1 else f"{cu(ng('condicion'), i)} son condición para cerrar", "one is a closing condition" if ng("condicion") == 1 else f"{cu(ng('condicion'), i)} are closing conditions")) if ng("condicion") else "") if s]
    S["revision"] = [(T(f"De {'un área revisada' if len(A) == 1 else f'{cu(len(A), i)} áreas revisadas'}, {'una cambia' if len(k) == 1 else f'{cu(len(k), i)} cambian'} el trato.", f"Of {'one area reviewed' if len(A) == 1 else f'{cu(len(A), i)} areas reviewed'}, {'one changes' if len(k) == 1 else f'{cu(len(k), i)} change'} the deal.") if k else T("Ningún hallazgo cambia el trato.", "No finding changes the deal.")), (junta(par, i)[:1].upper() + junta(par, i)[1:] + ".") if par else T("Ningún hallazgo cambia el trato.", "No finding changes the deal.")]
    no = e["decision"]["bien"] is False; a0, a1 = e["pago"]["antes"][0][1], e["pago"]["ahora"][0][1]; S["pago"] = [T(("En la que revisaste, tu" if x["trato"] == "lista" else "Tu") + f" precio máximo baja de {P(e['revision']['antes'], red)} a {P(e['revision']['ahora'])} millones y piden {P(e['revision']['pide'])}.", ("For the one you reviewed, your" if x["trato"] == "lista" else "Your") + f" maximum price drops from {P(e['revision']['antes'], red)} to {P(e['revision']['ahora'])} million and they ask {P(e['revision']['pide'])}.") if e.get("revision") else (T(f"De cada $100 del precio, el vendedor {'recibiría' if no else 'recibe'} {cien(a1)} al cierre y hasta {cien(100 - a1)} después" + (f". Antes de la revisión {'habría recibido' if no else 'recibía'} {cien(a0)} al cierre." if a0 != a1 else "."), f"Of every $100 of the price, the seller {'would get' if no else 'gets'} {cien(a1)} at closing and up to {cien(100 - a1)} later" + (f". Before due diligence, it {'would have been' if no else 'was'} {cien(a0)}{'' if no else ' at closing'}." if a0 != a1 else "."))), T(f"De {P(x['precio'] if e['precio'] is None else e['precio'])} millones" + f", el vendedor {'recibiría' if no else 'recibe'} {P(e['cobra'])} al cierre y hasta {P(e['despues'])} después" + (", ya descontada la deuda." if x["deuda"] else "."), f"Of {P(x['precio'] if e['precio'] is None else e['precio'])} million, the seller {'would get' if no else 'gets'} {P(e['cobra'])} at closing and up to {P(e['despues'])} later" + (", after deducting debt." if x["deuda"] else "."))]
    K = x["contratos"]; fa = [q for q in K if not q["listo"]]; S["contratos"] = [T(f"{'Es un contrato' if len(K) == 1 else f'Son {cu(len(K), i)} contratos'} y {'falta firmarlo' if fa and len(K) == 1 else 'ninguno está firmado' if len(fa) == len(K) else 'falta uno por firmar' if len(fa) == 1 else f'faltan {cu(len(fa), i)} por firmar' if fa else 'ya está listo' if len(K) == 1 else 'todos están listos'}.", f"{'One contract' if len(K) == 1 else f'{cu(len(K), i).capitalize()} contracts'}, {'not signed yet' if fa and len(K) == 1 else 'none signed yet' if len(fa) == len(K) else f'{cu(len(fa), i)} still to be signed' if fa else 'ready to sign' if len(K) == 1 else 'all ready'}."), T("Cada riesgo debe quedar cubierto en un contrato, o decides asumirlo tú.", "A contract covers each risk, or you decide to accept it.")]
    R = e["reclamo"]; S["abogados"] = [T("El vendedor busca cobrar y deslindarse. Tú quieres poder reclamarle si algo falla.", "The seller wants to cash out with no liability. You want the right to claim if anything goes wrong."), T(f"Si algo que declaró el vendedor {'resultara falso, podrías' if no else 'resulta falso, puedes'} reclamar hasta {P(R['tope'])} millones" + (f" durante los primeros {R['plazo']:g} meses." if R["plazo"] else "."), f"If a seller representation {'proved false, you could' if no else 'proves false, you can'} claim up to {P(R['tope'])} million" + (f" during the first {R['plazo']:g} months." if R["plazo"] else ".")) if R["tope"] else T("Falta acordar cuánto te regresan si algo sale mal.", "You still need to agree how much they reimburse if something goes wrong.")] + ([T(f"De un problema de {P(R['monto'])} millones, te {'regresarían' if no else 'regresan'} {P(R['regresa'])} y {'pondrías' if no else 'pones'} {P(R['pones'])}.", f"On a {P(R['monto'])} million problem, they {'would reimburse' if no else 'reimburse'} {P(R['regresa'])} and you {'would pay' if no else 'pay'} {P(R['pones'])}.")] if R["monto"] and R["tope"] else [])
    S["tope"] = [e["decision"]["s"]]; fc = [c["nombre"] for c in x["condiciones"] if not c["listo"]]
    nc = lambda L_: junta([u(q, 0) for q in L_], i, 5); S["cierre"] = [T(f"No firmas. {'Habría faltado' if len(x['condiciones']) == 1 else 'Habrían faltado'}: {nc([q['nombre'] for q in x['condiciones']])}.", f"You do not sign. Closing would have needed {nc([q['nombre'] for q in x['condiciones']])}.") if no else (T(f"Todavía no pagues. {'Falta' if len(fc) == 1 else 'Faltan'}: {nc(fc)}.", f"Do not pay yet. Still open: {nc(fc)}.") if fc else T("Se cumplieron todas las condiciones: ya puedes pagar.", "All conditions are met, so you can pay.")), T("Para saber cuánto pagas ese día, escribe el precio acordado en el paso 10.", "To see what you pay on closing day, enter the agreed price in step 10.") if not x["precio"] else T(f"Ese día {'habrías pagado' if no else 'pagas'} {P(e['paga'])} millones: {P(e['cobra'])} a quien vende" + (f" y {P(e['garantia'])} en garantía." if e["garantia"] else ".") + (f" La deuda de {P(x['deuda'])} también se paga ese día, o se queda en la empresa." if x["deuda"] and not no else ""), f"That day you {'would have paid' if no else 'pay'} {P(e['paga'])} million: {P(e['cobra'])} to the seller" + (f" and {P(e['garantia'])} in escrow." if e["garantia"] else ".") + (f" The {P(x['deuda'])} in debt is also paid off that day, or stays in the company." if x["deuda"] and not no else ""))]
    return {k: [h or s for h, s in zip(H[k], S[k])] + S[k][len(H[k]):] for k in PASOS}      # lo que no tiene hueco también sale: quién paga un reclamo es la tercera frase de abogados
def revisa(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None, _x=None, _e=None):
    """Lo que falta y lo que no cuadra, con el paso en que se corrige"""
    x = _x or limpio(caso); e = _e or calcula(caso, idioma, llega, tarde, precio, maximo); es = idioma == "es"; R = []; T = lambda a, b: a if es else b; c = lambda s: T(f"«{s}»", f"“{s}”")
    def di(paso, tipo, a, b): R.append(dict(paso=paso, tipo=tipo, texto=a if es else b))
    # 2
    if not x["sola"]: di("tesis", "falta", "Cuánto vale la empresa sola, sin ninguna mejora tuya.", "The company’s stand-alone value, without your improvements.")
    if not con_razon(x): di("tesis", "falta", "Por qué vale más contigo, en millones.", "Why it is worth more with you, in millions.")
    if not x["tiene_quedas"]: di("tesis", "falta", "Tu ganancia mínima, para calcular tu precio máximo.", "Your minimum gain, to set your maximum price.")
    if not x["ebitda"]: di("tesis", "falta", "El EBITDA anual de la empresa (utilidad operativa antes de depreciación y amortización).", "The company’s annual EBITDA (earnings before interest, taxes, depreciation, and amortization).")
    s = [q["nombre"] or T("sin nombre", "no name") for q in x["razones"] if not q["responsable"] and (vale_razon(q, x) > 0 or not q["dicha"] and q["vale"] is None)]
    if s:
        sin = e["cierre"]["maximo"] - sum(max(0, vale_razon(q, x)) for q in x["razones"] if not q["responsable"]) * llega / 100 / (1 + x["r"]) ** (tarde / 12); v = e["sola"] and any(q["responsable"] for q in x["razones"]) and sin > 0
        di("tesis", "falta", f"Quién responde por {junta([c(q) for q in s], 'es')}. " + (f"Mientras nadie responda, tu precio máximo es {P(sin, red)} millones y no {P(e['cierre']['maximo'])}." if v else "Mientras nadie responda, no lo sumes al precio."), f"Who leads {junta([c(q) for q in s], 'en')}. " + (f"Until someone does, your maximum price is {P(sin, red)} million, not {P(e['cierre']['maximo'])}." if v else "Until someone does, don’t count it in the price."))
    if x["razones"] and not x["integrar"]: di("tesis", "falta", "Cuánto cuesta integrarla: sistemas, mudanzas y liquidaciones.", "What integration costs: systems, moves, and severance.")
    if e["deuda"] is not None and e["a_pagar"] > e["deuda"]: di("tesis", "ojo", f"El banco te presta hasta {P(e['deuda'])} millones y la compra cuesta {P(e['a_pagar'])}: di de dónde sale el resto.", f"The bank lends you up to {P(e['deuda'])} million and the deal costs {P(e['a_pagar'])}: say where the rest comes from.")
    if x["sola"] and con_razon(x) and e["contigo"] < e["sola"]: di("tesis", "ojo", f"Vale {P(e['contigo'], red)} millones contigo y {P(e['sola'], red)} sola: tus mejoras no alcanzan a pagar lo que cuesta integrarla.", f"The business is worth {P(e['contigo'], red)} million with you and {P(e['sola'], red)} stand-alone: your improvements don’t cover integration costs.")
    crudo = normal(caso or {}); DONDE = dict(opciones="caminos", mes_compra="caminos", tasa="caminos", crece="caminos", hoy="caminos", llega="caminos", filtros="embudo", embudo="embudo", criterios="embudo", candidatas="embudo", ventana="ventana", personas="ventana", piezas="estructura", fiscal="estructura", carta="loi", hallazgos="revision", precio="pago", deuda="pago", caja="pago", faltante="pago", pagos="pago", contratos="contratos", clausulas="abogados", reclamo="abogados", rondas="tope", tratos="tope", condiciones="cierre", entregas="cierre")
    def raros(o, k="", papa=""):
        if isinstance(o, dict): return [z for a, b in o.items() for z in raros(b, a, papa or a)]
        if isinstance(o, list): return [z for b in o for z in raros(b, k, papa)]
        return [(papa, k, o)] if isinstance(o, str) and o.strip() and k in NUMEROS.get(papa, ()) and num(o, None) is None else []
    if any(num(z) > 100 for q in [crudo.get("cuenta"), *(crudo.get("razones") if isinstance(crudo.get("razones"), list) else [])] if isinstance(q, dict) for z in trozos(q.get("avance"))): di("tesis", "ojo", "En «avance» pusiste un porcentaje mayor a 100. Escribe qué parte llega cada año, así: 50,90.", "A percentage in “ramp” exceeds 100. Enter the share arriving each year, like this: 50,90.")
    for o in [q.get("avance") for q in [crudo.get("cuenta"), *(crudo.get("razones") if isinstance(crudo.get("razones"), list) else [])] if isinstance(q, dict) and mal_avance(q.get("avance"))][:2]: di("tesis", "ojo", f"No pudimos leer {c(o)} en «avance». Escribe qué parte llega cada año, así: 50,90.", f"We couldn’t read {c(o)} in “ramp”. Enter the share arriving each year, like this: 50,90.")
    for papa, k, o in raros(crudo)[:4]: di(DONDE.get(papa, "tesis"), "ojo", f"No pudimos leer {c(o)} en «{k}». Escribe un solo número, sin sumas ni letras.", f"We couldn’t read {c(o)} in “{EN.get(k, k)}”. Enter a single number, with no formulas or letters.")
    for v in [v for q in (crudo.get("candidatas") if isinstance(crudo.get("candidatas"), list) else []) if isinstance(q, dict) and isinstance(q.get("notas"), list) for v in q["notas"] if num(v, 0) not in CALIFICA][:1]: di("embudo", "ojo", f"La calificación {c(v)} no cuenta. Usa un número entero del 1 al 5.", f"The score {c(v)} does not count. Use a whole number from 1 to 5.")
    for k, n in LISTAS.items():
        m = len([q for q in crudo.get(k) or [] if isinstance(q, dict)]) if isinstance(crudo.get(k), list) else 0
        if m > n and k != "razones": di(DONDE[k], "ojo", f"Solo caben {cu(n, 'es')} renglones en «{k}» y escribiste {cu(m, 'es')}, así que lo que sobra no cuenta. Junta los que se parezcan.", f"Only {cu(n, 'en')} rows fit in “{EN.get(k, k)}” and you entered {cu(m, 'en')}, so anything beyond that doesn’t count. Merge similar rows.")
    # 1
    f = [q["nombre"] or T("Otro camino", "Another path") for q in x["opciones"] if q["sin"]]
    if f: di("caminos", "falta", f"Cuánto cuesta y cuánto gana al año {junta([c(q) for q in f], 'es')}.", f"What {junta([c(q) for q in f], 'en')} costs and earns a year.")
    if not x["opciones"]: di("caminos", "falta", "Otro camino para comparar contra la compra.", "Another path to compare the purchase against.")
    elif e["rutas"]["L"][0][4] < e["planb_v"]: di("caminos", "ojo", f"Con {c(e['planb_n'])} ganas más que si compras al precio máximo.", f"{c(e['planb_n'])} earns more than buying at the maximum price.")
    # 3
    if e["embudo"]["n"][0] and sum(q["salen"] for q in x["filtros"]) > e["embudo"]["n"][0]: di("embudo", "ojo", "Tus filtros descartan más empresas de las que revisaste.", "Your filters drop more companies than you screened.")
    w = sum(q["peso"] for q in x["criterios"])
    if x["criterios"] and abs(w - 100) > .5: di("embudo", "ojo", f"Los criterios pesan {w:g} en total y deben sumar 100.", f"The criteria weights total {w:g}, and they must add up to 100.")
    for q in x["candidatas"]:
        b = [k["nombre"] for k, v in zip(x["criterios"], q["notas"]) if 0 < v <= 2]
        if q["sigue"] and b: di("embudo", "ojo", f"{c(q['nombre'])} sigue con 2 o menos en {junta([c(k) for k in b], 'es')}.", f"{c(q['nombre'])} still scores 2 or less on {junta([c(k) for k in b], 'en')}.")
    if not x["embudo"]["total"] and not x["candidatas"]: di("embudo", "falta", "Cuántas empresas revisaste y cuáles siguen.", "How many companies you screened and which ones remain.")
    # 4
    if not x["personas"]: di("ventana", "falta", "Quién firma, quién influye y quién puede frenar la venta.", "Who signs, who has influence, and who can block the sale.")
    else:
        if not any(q["papel"] == "firma" for q in x["personas"]): di("ventana", "falta", "Quién firma la venta.", "Who signs the sale.")
        for q in x["personas"]:
            if q["papel"] in ("firma", "veto") and q["oferta"] < 2: di("ventana", "ojo", f"{c(q['nombre'])} {'firma la venta' if q['papel'] == 'firma' else 'puede frenar la venta'} y todavía no te contesta cuando ofertas.", f"{c(q['nombre'])} {'signs the sale' if q['papel'] == 'firma' else 'can block the sale'} and still doesn’t take your call when you make an offer.")
    # 6
    k = {"acciones": 1, "activos": 2}.get(x["forma"]); m = [q[0] for q in e["estructura"]["C"] if k and q[3] == "mal" and q[k]]
    if m and not e["garantia"]: di("estructura", "ojo", f"Te quedas con {junta([c(q) for q in m], 'es')} y no dejas dinero en garantía.", f"You take on {junta([c(q) for q in m], 'en')} and leave no money in escrow.")
    if x["forma"] == "acciones" and x["sin_acciones"]: di("estructura", "ojo", "Escogiste acciones, pero el dueño no tiene acciones que vender.", "You chose stock, but the owner has no stock to sell.")
    # 7
    if any(not q["sin"] for q in x["opciones"]) and not e["planb"]["op"]: di("planb", "ojo", "Ninguno de tus otros caminos gana dinero, así que no tienes plan B.", "None of your other paths makes money, so you have no plan B.")
    if e["planb"]["op"] and x["sola"] and e["planb"]["con"] <= e["planb"]["piso"]: di("planb", "ojo", f"Con {c(e['planb']['op'])} solo te conviene comprar por menos de lo que vale sola, así que es difícil cerrar trato.", f"With {c(e['planb']['op'])}, buying only works below stand-alone value, so a deal is unlikely.")
    elif e["planb"]["op"] and e["planb"]["autoriza"] > e["planb"]["con"]: di("planb", "ojo", f"Tu precio máximo de {P(e['planb']['autoriza'])} rebasa los {P(e['planb']['con'])} donde te da igual retirarte.", f"Your maximum price of {P(e['planb']['autoriza'])} exceeds {P(e['planb']['con'])}, where buying breaks even with plan B.")
    # 8
    q = x["carta"]
    if not q["precio"]: di("loi", "falta", "Tu primera oferta.", "Your first offer.")
    elif e["maximo"] > 0 and q["precio"] > e["maximo"]: di("loi", "ojo", "Tu primera oferta ya rebasa tu precio máximo.", "Your first offer already exceeds your maximum price.")
    if q["precio"] and x["como"] == "directo" and not any(re.search("exclusiv", z["nombre"], re.I) and z["obliga"] for z in q["renglones"]): di("loi", "ojo", "La carta no obliga al dueño a negociar solo contigo.", "The letter doesn’t bind the owner to negotiate only with you.")
    # 9
    h9 = [h for h in x["hallazgos"] if h["que"]]
    if not h9: di("revision", "falta", "Qué encontró la revisión en cada área.", "What due diligence found in each area.")
    for h in h9:
        f = [t for ok, t in ((h["haces"], T("qué haces", "what you do")), (h["responsable"], T("quién responde", "who leads it")), (h["dicho"] or h["destino"] == "condicion", T("cuánto cuesta", "what it costs"))) if not ok]
        if h["destino"] != "nada" and f: di("revision", "falta", f"En {c(h['area'])}: {junta(f, 'es')}.", f"In {c(h['area'])}: {junta(f, 'en')}.")
        if h["doble"]: di("revision", "ojo", f"En {c(h['area'])} anotaste cuánto baja el EBITDA y cuánto baja el valor. Se usa {P(h['monto'])}, así que borra uno de los dos.", f"In {c(h['area'])}, you entered both an EBITDA drop and a value drop. The app uses {P(h['monto'])}, so delete one of them.")
    g = sum(h["monto"] for h in h9 if h["destino"] == "garantia")
    if g > e["despues"] * 1.02 + .005 and x["precio"]: di("pago", "ojo", f"Los hallazgos cubiertos con garantía suman {P(g)} millones, pero solo retienes {P(e['despues'])}.", f"Findings covered by escrow total {P(g)} million, but you hold back only {P(e['despues'])}.")
    if any(h["destino"] == "condicion" for h in h9) and not x["condiciones"]: di("cierre", "falta", "Las condiciones que salieron de la revisión.", "The conditions that came out of due diligence.")
    # 10
    if e["pago"]["ahora"][0][1] < 0: di("pago", "ojo", "Los pagos después del cierre suman más de 100% del precio.", "Post-closing payments add up to more than 100% of the price.")
    if e["cobra"] < 0 and x["precio"]: di("pago", "ojo", "Al cierre no alcanza, porque la deuda y lo que retienes suman más que el precio.", "There isn’t enough left at closing, because debt and holdbacks exceed the price.")
    if x["forma"] == "acciones" and x["precio"] and not x["deuda"] and not x["caja"]: di("pago", "falta", "La deuda y la caja de la empresa, para ajustar lo que recibe el vendedor.", "The company’s debt and cash, to adjust what the seller receives.")
    # 11
    if not x["contratos"]: di("contratos", "falta", "Qué contratos hay que firmar.", "Which contracts must be signed.")
    f = [q["nombre"] for q in x["contratos"] if not q["con"]]
    if f: di("contratos", "falta", f"Con quién se firma {junta([c(q) for q in f], 'es')}.", f"The other party to {junta([c(q) for q in f], 'en')}.")
    # 12
    f = [q["nombre"] for q in x["clausulas"] if q["acuerdo"] is None]
    if f: di("abogados", "falta", f"En qué quedan {junta([c(q) for q in f], 'es')}.", f"Where you settle on {junta([c(q) for q in f], 'en')}.")
    for q in x["clausulas"]:
        if q["clave"] == "garantia" and q["acuerdo"] is not None and x["pagos"] and abs(q["acuerdo"] - sum(z["final"] for z in x["pagos"] if z["tipo"] == "garantia")) > .05: di("abogados", "ojo", f"Los abogados acordaron {pc(q['acuerdo'])} en garantía, pero el paso 10 deja {pc(sum(z['final'] for z in x['pagos'] if z['tipo'] == 'garantia'))}.", f"The lawyers agreed on {pc(q['acuerdo'])} in escrow, but step 10 holds {pc(sum(z['final'] for z in x['pagos'] if z['tipo'] == 'garantia'))}.")
        if q["clave"] == "plazo" and q["acuerdo"] is not None and (gm := [z["mes"] for z in x["pagos"] if z["tipo"] == "garantia" and z["final"]]) and max(gm) < q["acuerdo"]: di("abogados", "ojo", f"Puedes reclamar {q['acuerdo']:g} meses, pero la garantía se libera en el mes {max(gm)}.", f"You can claim for {q['acuerdo']:g} months, but escrow releases in month {max(gm)}.")
    # 13 y 14
    if x["trato"] == "lista":
        if not x["tratos"]: di("tope", "falta", "Cuánto pide cada dueño.", "What each owner asks.")
    elif not x["precio"]: di("tope", "falta", "Tu última oferta.", "Your last offer.")
    elif not x["otro"]: di("tope", "falta", "Cuánto pide el vendedor o cuánto ofrece el rival.", "What the seller asks or the rival offers.")
    if not x["condiciones"]: di("cierre", "falta", "Qué tiene que pasar antes de que pagues.", "What has to happen before you pay.")
    O = {p: n for n, p in enumerate(PASOS)}; return sorted(R, key=lambda q: O[q["paso"]])
def tablas(x, e, i):
    """Las cuentas de los pasos 7, 10 y 13, renglón por renglón: [qué, cuánto, 1 si es total · 2 si va mal]"""
    T = lambda a, b: a if i == "es" else b; B = e["planb"]; una = x["cuantas"] == 1; C = e["cierre"]
    t = dict(planb=[[T("Vale contigo, después de la revisión", "Worth with you, after due diligence") if e["quita"] > 0 else T("Vale contigo", "Worth with you"), P(B["sin"], red), 0]] + ([[T(f"«{B['op']}», a valor de hoy", f"“{B['op']}”, in today’s value"), P0(B["hoy"]), 0], [T("Ese valor, el día de la compra", "That value on the day of purchase") if una else T("Ese valor, por cada compra", "That value, per purchase"), P(B["dia"], red), 0]] if B["op"] else []) + [[T("Precio al que da igual comprar o retirarse", "Price where buying and plan B earn the same"), P(B["con"]), 1], [T("Tu precio máximo", "Your maximum price"), P(B["autoriza"]), 2 if B["autoriza"] > B["con"] else 0]], pago=[[a, P(v), 1 if not q else 0] for a, v, q in e["cheque"]["L"]] if x["precio"] else [])
    if x["trato"] == "lista": n = sum(v <= C["maximo"] and v != C["renta"][0] for v in C["P"]); t["tope"] = [[T("Compras", "You buy"), f"{n}" + T(" de ", " of ") + str(len(C["P"])), 1], [T("Pagas por todas", "You pay for all"), P(e["a_pagar"]), 0], [T("Valen contigo", "Worth with you"), P(n * (e["contigo"])), 0], [T("Ganas", "You gain"), P(e["gana"]), 1]]
    else: p = x["precio"]; t["tope"] = [[T("Vale contigo, después de la revisión", "Worth with you, after due diligence") if e["quita"] > 0 else T("Vale contigo", "Worth with you"), P(e["vale9"], red), 0], [T("Tu última oferta", "Your last offer"), P(p), 2 if p > C["maximo"] else 0], [T("Tu precio máximo", "Your maximum price"), P(C["maximo"]), 0], [T("Ganas si compras a ese precio", "Your gain at that price"), P(e["vale9"] - p, red), 1]] if p else []
    return t
def ve(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None):
    """Todo lo que la app pinta de un jalón"""
    a = (idioma, llega, tarde, precio, maximo); x = limpio(caso); e = calcula(caso, *a)
    if precio is not None and x["trato"] != "lista": x["precio"] = float(precio)
    if x["trato"] == "lista": x["precio"] = e["precio"] or 0.
    s = dict(veces=f"{e['veces']:g}", maximo=P(e["maximo"]), contigo=P(e["contigo"], red), comprar=P0(e["rutas"]["L"][0][4]), deuda="" if e["deuda"] is None else P(e["deuda"]), ahorro=P(e["fiscal"]["hoy"], red) if e["fiscal"]["base"] else "", cierre=f"{e['pago']['ahora'][0][1]:g}%", cierre0=f"{e['pago']['antes'][0][1]:g}%", pones=P(e["reclamo"]["pones"]) if e["reclamo"]["monto"] else "", regresa=P(e["reclamo"]["regresa"]) if e["reclamo"]["monto"] else "", paga=P(e["paga"]) if x["precio"] or x["trato"] == "lista" else "–")
    s |= {"sola": P(x["sola_c"], red) if x["sola_c"] > 0 else ""} | {f"vale.{i}": P(vale_razon(q, x), red) if vale_razon(q, x) else "" for i, q in enumerate(x["razones"])} | {f"halla.{i}": P(q["monto"], red) if q["destino"] == "precio" and q["monto"] else "" for i, q in enumerate(x["hallazgos"])} | {f"op.{i}": P0(valor_op(q, x)) for i, q in enumerate(x["opciones"])} | {f"nota.{i}": f"{q[3]:.1f}" for i, q in enumerate(e["matriz"]["F"])} | {f"queda.{i}": f"{v:,}" for i, v in enumerate(e["embudo"]["n"][1:])}
    return dict(e=e, frases=frases(caso, *a, _x=x, _e=e), hueco=huecos(x, e, idioma), decision=e["decision"], revisa=revisa(caso, *a, _x=x, _e=e), sale=s, tablas=tablas(x, e, idioma), maximo=e["maximo"], anos=[[r2(v) for v in dinero(o)] for o in x["opciones"]], series=[r[1] for r in e["rutas"]["L"]])
# ---------- la nota para el consejo
NOS = dict(es=[(r"^Compra y paga", "Recomendación: comprar y pagar"), (r"^Compra (?=en |\d)", "Recomendación: comprar "), (r"^No compres", "Recomendación: no comprar"), (r"^Todavía no compres", "Recomendación: no comprar todavía"), (r"^Puedes (subir|pagar) hasta", "Recomendación: autorizar hasta"), (r": pagas más de lo que vale", ": pagaríamos más de lo que vale"), (r"\bcontigo\b", "con nosotros"), (r"\bpara ti\b", "para nosotros"), (r"\bte conviene\b", "nos conviene"), (r"\bTe quedas\b", "Nos quedamos"), (r"\bno dejas\b", "no dejamos"), (r"\bte\b", "nos"), (r"\bTe\b", "Nos"), (r"\b(T|t)us (?=[a-zñáéíóú]+as\b)", lambda m: "Nuestras " if m[1] == "T" else "nuestras "), (r"\b(T|t)us (?=[a-zñáéíóú])", lambda m: "Nuestros " if m[1] == "T" else "nuestros "), (r"\b(T|t)u (?=(?:carta|oferta|última|primera|ganancia|empresa|marca|fábrica|planta|deuda)\b)", lambda m: "Nuestra " if m[1] == "T" else "nuestra "), (r"\b(T|t)u (?=[a-zñáéíóú])", lambda m: "Nuestro " if m[1] == "T" else "nuestro "), (r"\btú\b", "nosotros"), (r"\btuya\b", "nuestra"), (r": di de dónde sale el resto", ": falta decir de dónde sale el resto"), (r"\bvas a pagar\b", "vamos a pagar"), (r"\bvas a\b", "vamos a"), (r"\bEscogiste\b", "Escogimos")]
    + [(rf"\b{a}\b", b) for x, y in dict(ganas="ganamos", ganarías="ganaríamos", perderías="perderíamos", pagas="pagamos", puedes="podemos", podrías="podríamos", pones="ponemos", pondrías="pondríamos", quieres="queremos", ofreces="ofrecemos", compras="compramos", retienes="retenemos", ofertas="ofertamos", tienes="tenemos", haces="hacemos", pides="pedimos", revisaste="revisamos", escoges="escogemos", escribiste="escribimos", anotaste="anotamos", pusiste="pusimos", debes="debemos", decides="decidimos").items() for a, b in ((x, y), (x.capitalize(), y.capitalize()))],
    en=[(r"^Buy, and pay", "Recommendation: buy and pay"), (r"^Buy (?=at |\d)", "Recommendation: buy "), (r"^Do not buy", "Recommendation: do not buy"), (r"^You can (pay|go) up to", "Recommendation: authorize up to"), (r"^You can", "We can"), (r": say where the rest comes from", ": the source of the rest is still open"), (r"\bwith you\b", "with us"), (r"\bto you\b", "to us"), (r"\b(earns?|leaves?|lends?|bill|pays?) you\b", r"\1 us"), (r"\b(Y|y)our(?= [a-z])", lambda m: "Our" if m[1] == "Y" else "our"), (r"\bYou\b", "We"), (r"\byou\b", "we")])
def nosotros(s, i, poco=0):
    """La nota la firma quien compra: «ganas» pasa a «ganamos». En lo que escribió la persona (poco=1) solo cambia «tu» por «nuestro»"""
    dichos = re.findall(r"«[^»]*»|“[^”]*”", s)   # lo que va entre comillas es un nombre que escribió la persona («Compras») y no se toca
    for k, q in enumerate(dichos): s = s.replace(q, f"\0{k}\0", 1)
    for a, b in NOS[i]:
        if poco == 2 and re.match(r"\\b(?!compras|haces)[a-zñáéíóú]+(as|es|ías|aste|iste)\\b$", a, re.I) or not poco or re.search(r"\bt\b|\|t\)u|te\\b|tigo|ti\\b|our|\\by|to you|with you|leaves", a) and "conviene" not in a: s = re.sub(a, b, s)
    for k, q in enumerate(dichos): s = s.replace(f"\0{k}\0", q, 1)
    return re.sub(r"^((?:Recomendación: (?:no comprar|autorizar)|Recommendation: (?:do not buy|authorize))[^:]*): ", r"\1; ", s)
ACCION = {"Pide constancia por cada impuesto": "Pedimos constancia por cada impuesto", "Se renueva o no compra": "Se renueva o no compramos"}   # en la nota, junto a «Retenemos…»
def nota(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None):
    """La nota de una página, en HTML"""
    i = idioma; T = lambda a, b: a if i == "es" else b; V = ve(caso, i, llega, tarde, precio, maximo); e, F, D = V["e"], V["frases"], V["decision"]; x = limpio(caso); x["precio"] = e["precio"] or (float(precio) if precio is not None else x["precio"]); h = lambda s: html.escape(str(s)); w = lambda s: h(nosotros(str(s), i))
    tabla = lambda C, R, al=(): ("<table>" + ("<tr>" + "".join(f"<th>{h(c)}</th>" for c in C) + "</tr>" if C else "") + "".join(("<tr class=al>" if k in al else "<tr>") + "".join(f"<td>{h(nosotros(str(c), i, 1))}</td>" for c in r) + "</tr>" for k, r in enumerate(R)) + "</table>"); tit = lambda a, b: f"<h2>{T(a, b)}</h2>"
    o = [f"<h1>{h(x['nombre'] or T('Comprar una empresa', 'Buying a company'))}</h1>", f"<p class=sub>{h(x['busca'])}{'. ' if x['busca'] else ''}{T('Montos en millones de ', 'Amounts in millions of ')}{h(x['moneda'] or T('pesos', 'Mexican pesos'))}.</p>", f"<p class=dec><b>{w(D['s'])}</b> {w(D['d'])}</p>"]
    if llega != 100 or tarde: o.append("<p>" + T(f"Esta nota supone que se logra {llega:g}% de los beneficios, {'sin retraso' if not tarde else 'con 1 mes de retraso' if tarde == 1 else f'con {tarde} meses de retraso'}.", f"This memo assumes {llega:g}% of the benefits arrive, with {'no delay' if not tarde else f'a {tarde}-month delay'}.") + "</p>")
    if len(e["cascada"]) > 2: q = {s["nombre"]: s["responsable"] for s in x["razones"]}; o += [tit("De dónde sale el precio máximo", "Where the maximum price comes from"), tabla([T("Parte", "Item"), T("Millones", "Millions"), T("De dónde sale o quién responde", "Source or lead")], [[a if k else T("Vale sola", "Stand-alone value"), ("+" if v > 0 and k else "") + P(v, red), n if not k else q.get(a) or n] for k, (a, v, n) in enumerate(e["cascada"])] + [*([[T("Lo que encontró la revisión", "Due diligence findings"), P(-e["quita"], red), ""]] if abs(e["quita"]) > .005 else []), [T("Vale con nosotros", "Worth with us"), P(e["vale9"], red), ""], [T("Ganancia mínima", "Minimum gain"), P(-e["quedas"], red), ""], [T("Precio máximo", "Maximum price"), P(e["cierre"]["maximo"]), T("Por autorizar en el consejo", "For the board to approve")]])]
    if len(e["rutas"]["L"]) > 1: o += [tit("Con qué se compara", "What we compare it with"), f"<p>{w(F['caminos'][0]) if not V['hueco']['tesis'][0] else ''} {w(F['planb'][1])}</p>"]
    H = [q for q in x["hallazgos"] if q["que"]]
    if H: o += [tit("Hallazgos", "Findings"), tabla([T("Área", "Area"), T("Hallazgo", "Finding"), T("Acción", "Action"), T("Responsable", "Lead")], [[q["area"], q["que"], nosotros(ACCION.get(q["haces"], q["haces"]), i, 2) or (T("Nada", "None") if q["destino"] == "nada" else T("Falta", "Missing")), q["responsable"] or ("" if q["destino"] == "nada" else T("Falta", "Missing"))] for q in H])]
    q = x["carta"]; no = D["bien"] is False   # al desistir, la nota habla de la oferta rechazada
    if q["renglones"] and not any(z["acuerdo"] is not None for z in x["clausulas"]): o += [tit("Lo que dice la carta de intención", "What the letter of intent says"), tabla([T("Punto", "Item"), T("Qué dice", "What it says"), T("¿Obliga?", "Binding?")], ([[T("Precio", "Price"), P(q["precio"]) + (", " + q["nota"] if q["nota"] else ""), "No"]] if q["precio"] else []) + [[z["nombre"], z["dice"], T("Sí", "Yes") if z["obliga"] else "No"] for z in q["renglones"]])]
    corto = {f"{z['corto']}, {T('mes', 'month')} {z['mes']}": f"{z['nombre'][:1].upper() + z['nombre'][1:]}, {T('mes', 'month')} {z['mes']}" for z in x["pagos"]} | ({T("Precio", "Price"): T("Precio de la oferta rechazada", "Price in the rejected offer"), "Cobran al cierre": "Cobrarían al cierre", "Cobra al cierre": "Cobraría al cierre", "To owners at closing": "Would go to owners at closing", "To seller at closing": "Would go to seller at closing"} if no else {})
    if x["precio"]: o += [tit("De la oferta rechazada a lo que recibiría el vendedor al cierre", "From the rejected offer to what the seller would get at closing") if no else tit("Del precio a lo que recibe el vendedor al cierre", "From the price to what the seller gets at closing"), tabla([], [[corto.get(a, a), ("+" if t and v > 0 else "") + P(v)] for a, v, t in e["cheque"]["L"]])]
    if e["abogados"]["L"]: o += [tit("Quién pagaría si algo saliera mal", "Who would pay if something went wrong") if no else tit("Quién paga si algo sale mal", "Who pays if something goes wrong"), tabla([T("Cláusula", "Clause"), T("Pide el vendedor", "Seller asks"), T("Pedimos", "We ask"), T("Oferta rechazada", "Rejected offer") if no else T("Acuerdo", "Agreed")], [[q[0], q[1], q[2], q[4]] for q in e["abogados"]["L"]])] + [f"<p>{w(q)}</p>" for q in F["abogados"][2:]]
    pend = [f"{q['nombre']}: {q['que']}".rstrip(": ") for q in x["condiciones"] if not q["listo"]]; firma = [q["nombre"] + (T(", con ", ", with ") + q["con"][:1].lower() + q["con"][1:] if q["con"] else "") for q in x["contratos"] if not q["listo"]]
    if pend or firma: o += [tit("Lo que habría faltado para cerrar", "What would have been needed to close") if no else tit("Lo que falta para cerrar", "What is needed to close"), "<ul>" + "".join(f"<li>{h(nosotros(q, i, 1))}</li>" for q in pend + ([T("Por firmar: ", "To be signed: ") + "; ".join(firma)] if firma else [])) + "</ul>"]
    for t, n in (("supuestos", T("Lo que supusimos", "What we assumed")), ("pendientes", T("Lo que falta pedir", "What to request"))):
        if x[t]: o += [f"<h2>{n}</h2><ul>" + "".join(f"<li>{h(q)}</li>" for q in x[t]) + "</ul>"]
    for t, n in (("falta", T("Falta", "Missing")), ("ojo", T("Por resolver", "Open items"))):
        L = [nosotros(q["texto"], i) for q in V["revisa"] if q["tipo"] == t and (x["precio"] or x["carta"]["precio"] or x["trato"] == "lista" or q["tipo"] == "ojo" or PASOS.index(q["paso"]) <= PASOS.index("loi"))][:8]; o += [f"<h2>{n}</h2><ul>" + "".join(f"<li>{h(q)}</li>" for q in L) + "</ul>"] if L else []
    return "\n".join(o)
HOJA = "<!doctype html><html lang=%IDIOMA%><meta charset=utf-8><meta name=viewport content='width=device-width'><title>%TITULO%</title><style>body{font:15px/1.45 Archivo,system-ui,sans-serif;color:#0d1626;max-width:820px;margin:32px auto;padding:0 20px}h1{font-size:28px;margin:0}h2{font-size:17px;margin:22px 0 6px;color:#0f4d92}p{margin:6px 0}ul{margin:4px 0;padding-left:18px}.sub{color:#3f4c62}.dec{font-size:18px;margin:14px 0}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid #cbd4e0;vertical-align:top}th{color:#3f4c62;font-weight:600}@media print{@page{size:letter;margin:11mm 15mm}body{font-size:10.5px;line-height:1.27;margin:0;max-width:none;padding:0}h1{font-size:20px}.dec{font-size:13.5px;margin:5px 0}p{margin:2px 0}h2{font-size:12.5px;margin:7px 0 1px;break-after:avoid}th,td{padding:1.5px 8px 1.5px 0}tr{break-inside:avoid}}</style>%NOTA%</html>"
def hoja(caso, idioma="es", llega=100, tarde=0, precio=None, maximo=None): return HOJA.replace("%IDIOMA%", idioma).replace("%TITULO%", html.escape(str(normal(caso).get("nombre") or ""))).replace("%NOTA%", nota(caso, idioma, llega, tarde, precio, maximo))
# ---------- caso en blanco: los renglones que casi siempre hacen falta, sin ninguna cifra
def blanco(idioma="es"):
    T = lambda a, b: a if idioma == "es" else b; q = lambda L, *k: [dict(zip(k, r)) for r in L]
    return dict(id="tuya", moneda=T("pesos", "dollars"), nombre="", busca="", mes_compra="", tasa=12, crece=3, mide="", llega="", opciones=[], ebitda="", sola="", cuenta=dict(inversion="", capital="", avance=""), razones=[], integrar="", quedas="", embudo=dict(que="", total="", fin=""), filtros=[], criterios=q([[T("Cumple la tesis", "Fits the thesis"), 40], [T("Precio", "Price"), 20], [T("Se vende hoy", "For sale today"), 20], [T("Personal", "Team"), 20]], "nombre", "peso"), candidatas=[], ventana=dict(que="", x="", ini="", fin="", banda=[]), personas=[], proceso=dict(como="directo", etapas=[]), forma="acciones",
        piezas=q([[T("Contratos de clientes", "Customer contracts"), 1, 1, "firma"], [T("Empleados", "Employees"), 1, 1, "firma"], [T("Deudas y demandas", "Debts and lawsuits"), 1, 0, "mal"], [T("Impuestos atrasados", "Unpaid taxes"), 1, 1, "mal"]], "nombre", "acciones", "activos", "tipo"), carta=dict(precio="", nota=T("por comprobar", "to be confirmed"), renglones=q([[T("Qué compra", "What it buys"), T("Todas las acciones", "All the stock"), 0], [T("Exclusividad", "Exclusivity"), T("Por acordar", "To be agreed"), 1], [T("Confidencialidad", "Confidentiality"), T("Sigue vigente", "Still in force"), 1], [T("Gastos", "Costs"), T("Cada quien los suyos", "Each side pays its own"), 1], [T("Ley y tribunales", "Law and courts"), T("Por acordar", "To be agreed"), 1]], "nombre", "dice", "obliga")),
        hallazgos=q([[a, "", "nada", ""] for a in T(["Finanzas", "Fiscal", "Legal", "Personal", "Operación"], ["Finance", "Tax", "Legal", "Team", "Operations"])], "area", "que", "destino", "haces"), pagos=q([[T("garantía", "escrow"), T("Garantía", "Escrow"), 18, 10, 10, "garantia"]], "nombre", "corto", "mes", "oferta", "final", "tipo"), precio="", deuda="", caja="", faltante="",
        contratos=q([[T("Compraventa", "Purchase agreement"), T("Quien vende", "The seller"), T("Qué compras y qué declara", "What you buy and what the seller represents"), 1], [T("Garantía (escrow)", "Escrow"), T("Quien vende y un banco", "The seller and a bank"), T("El dinero que se retiene", "The money held back"), 1], [T("No competencia", "Non-compete"), T("Quien vende", "The seller"), T("Que no abra otro negocio igual", "Not to open a competing business"), 1]], "nombre", "con", "asegura", "vendedor"),
        clausulas=q([[T("Tope de lo que te regresa", "Cap on what you can claim"), "tope", "%"], [T("Tiempo para reclamar", "Time to claim"), "plazo", "meses"], [T("Deducible", "Deductible"), "desde", "%"], [T("Dinero en garantía", "Money in escrow"), "garantia", "%"], [T("No competencia", "Non-compete"), "competencia", "anos"]], "nombre", "clave", "unidad"), reclamo="", rondas=dict(tipo="directo", tu=[], otro=[]), condiciones=q([[T("Tu crédito", "Your loan"), T("El banco deposita", "The bank wires the funds"), 0]], "nombre", "que", "listo"), entregas=q([[T("Acciones", "Stock"), T("Endosadas y registradas", "Endorsed and recorded")], [T("Mando", "Control"), T("Consejo, poderes y claves nuevas", "New board, powers, and passwords")]], "nombre", "que"), notas={}, supuestos=[], pendientes=[])
# ---------- archivos: caso.json en español o en inglés, o listas en CSV y Excel
EN = dict(moneda="currency", cuenta="calculation", inversion="investment", capital="working_capital", avance="ramp", nombre="name", busca="target", vende="seller", una="unit", varias="units", mide="measure", dibujo="drawing", cuantas="how_many", al_ano="per_year", mes_compra="purchase_month", tasa="rate", crece="growth", impuesto="tax", ebitda="ebitda", sola="stand_alone", sola_nota="stand_alone_note", integrar="integration", integrar_nota="integration_note", quedas="minimum_gain", precio="price", deuda="debt", deuda_nota="debt_note", caja="cash", faltante="shortfall", reclamo="claim", hoy="today", llega="reaches", serie="series", opciones="paths", tarda="takes", costo="cost", deja="leaves", valor="value", dinero="money", cada_ano="every_year", nota="note", razones="reasons", anual="yearly", vale="worth", responsable="owner", credito="loan", propio="own", comprado="acquired", debes="owed", veces="times",
    embudo="funnel", que="what", total="total", fin="end", de="of", si="yes", no="no", filtros="filters", por="why", salen="leave", agenda="call_list", criterios="criteria", peso="weight", candidatas="candidates", notas="notes", sigue="stays", anos="years", ventana="window", x="axis", ini="from", banda="band", grupos="groups", cuantos="count", personas="people", papel="role", oferta="at_offer", como="how", proceso="process", etapas="stages", cifra="figure", docs="docs", sabes="you_know", obliga="binds", objeto="object", nivel="level", forma="deal_form", sin_acciones="no_stock", piezas="pieces", acciones="stock", activos="assets", tipo="type", fiscal="tax_shield", base="base", carta="letter", renglones="lines", dice="says", hallazgos="findings", area="area", destino="goes_to", haces="action", monto="amount",
    pagos="payments", corto="short", mes="month", final="final", contratos="contracts", con="with", asegura="covers", vendedor="seller_side", listo="done", clausulas="clauses", clave="key", unidad="measure_unit", tu="you", acuerdo="agreed", rondas="rounds", otro="other", tratos="deals", pide="asks", revisada="reviewed", condiciones="conditions", entregas="handover", supuestos="assumptions", pendientes="requests", escala="scale", tesis="thesis", mapa="map", planb="plan_b", estructura="structure", pago="payment", cheque="check", revision_t="review_text", n="n")
ES = {b: a for a, b in EN.items()} | dict(shares="acciones", no_shares="sin_acciones", secures="asegura"); VAL = dict(nothing="nada", price="precio", escrow="garantia", condition="condicion", introduces="presenta", influences="influye", veto="veto", signs="firma", auction="subasta", direct="directo", list="lista", shares="acciones", stock="acciones", assets="activos", equity="capital", good="bien", consent="firma", bad="mal", contingent="si", months="meses", years="anos"); VEN = {b: a for a, b in VAL.items() if a != "consent"}
CLV = dict(cap="tope", period="plazo", deductible="desde", escrow="garantia", non_compete="competencia"); VLC = {b: a for a, b in CLV.items()}
def _papel(k, v, a):
    if k == "clave": return (VLC if a == "en" else CLV).get(v, v)
    return ("consent" if v == "firma" and k == "tipo" else VEN.get(v, v)) if a == "en" else VAL.get(v, v)
def normal(c, a="es"):
    """Las claves del caso en español (a='es') o en inglés (a='en'); acepta cualquiera de las dos"""
    M = ES if a == "es" else EN
    if isinstance(c, list): return [normal(q, a) for q in c]
    if not isinstance(c, dict): return c
    o = {}
    for k, v in c.items():
        z = M[k] if k in M and not (a == "es" and k in EN and k not in ("no", "total", "final", "area", "docs", "base", "ebitda", "n", "veto")) else k; e = z if a == "es" else ES.get(z, z)
        o[z] = _papel(e, v, a) if e in ("destino", "papel", "como", "forma", "tipo", "unidad", "clave") and isinstance(v, str) else normal(v, a)
    return o
def guarda(caso, idioma="es"): return normal(normal(caso), "en") if idioma == "en" else normal(caso)
CAMPOS = dict(hallazgos=dict(area="area", que="hallazgo que_encontro finding what", destino="destino goes_to", haces="que_haces haces action", monto="monto amount", responsable="responsable owner"), tratos=dict(nombre="nombre empresa candidata name company", pide="pide precio asks price"), candidatas=dict(nombre="candidata empresa nombre candidate company name", anos="anos years", sigue="sigue stays"), contratos=dict(nombre="contrato contract", con="con_quien con with", asegura="asegura que_cubre covers secures"), condiciones=dict(nombre="condicion condition", que="que what", listo="listo done"))
def _lee_json(ruta):
    """Abre un JSON aunque PowerShell o el Bloc de notas lo hayan guardado con otra codificación."""
    b = open(ruta, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return json.loads(b.decode("utf-16"))
    try: return json.loads(b.decode("utf-8-sig"))
    except UnicodeDecodeError: return json.loads(b.decode("cp1252"))
def _escribe_json(o, ruta, i):
    """Guarda el caso en su archivo, sin usar «>», que en PowerShell cambia los acentos. No pisa un caso que ya existe."""
    p = pathlib.Path(ruta)
    if p.exists(): sys.exit(f"Ya existe {ruta} y no se sobrescribe. Indica otro nombre." if i == "es" else f"{ruta} already exists and will not be overwritten. Choose another name.")
    p.write_text(json.dumps(guarda(o, i), ensure_ascii=False, indent=1), encoding="utf-8"); print(ruta)
def lee(ruta):
    """Abre un caso.json, o listas en CSV o Excel. En la lista de candidatas, cada columna con calificaciones de 1 a 5 es un criterio"""
    p = pathlib.Path(ruta); llano = lambda s: re.sub(r"\W+", "_", str(s or "").strip().lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_"); celda = lambda f, j: f[j] if j < len(f) else None
    if p.suffix.lower() == ".json":
        d = _lee_json(p)
        if not isinstance(d, dict) or not set(normal(d)) & set(EN): raise ValueError("ese archivo no es un caso")
        A = []; en = set(d) & set(ES) - set(EN); d = _cifras_json(normal(d), A); A = [[q, x, EN.get(y, y) if en and q in ("no_lee", "nota") else y] for q, x, y in A]; return {**d, "avisos": A} if A else d
    if p.suffix.lower() == ".xlsx":
        try: import openpyxl
        except ImportError: sys.exit("Falta openpyxl para leer archivos de Excel. Guarda la hoja como CSV y vuelve a correr el comando.\n\nCannot read Excel files because openpyxl is missing. Save the sheet as CSV and run the command again.")
        H = [[list(f) for f in w.iter_rows(values_only=True)] for w in openpyxl.load_workbook(p, data_only=True).worksheets]
    else:
        import csv; b = p.read_bytes()
        try: t = b.decode("utf-8-sig")
        except UnicodeDecodeError: t = b.decode("latin-1")
        s = max(",;\t", key=t.lstrip().split("\n")[0].count); H = [list(csv.reader(t.splitlines(), delimiter=s))]
        if s == "," and pegadas(H[0]): return {"avisos": [["comas", "", ""]]}
    R, A = {}, []; si = lambda v: llano(v) in ("si", "yes", "x", "1", "true", "ok", "listo", "done", "1_0")
    for h in H:
        h = [f for f in h if any(hay(v) for v in f)]
        if len(h) < 2: continue
        cab = [llano(c) for c in h[0]]; busca = lambda k: {c: next(cab.index(n) for n in v.split() if n in cab) for c, v in CAMPOS[k].items() if any(n in cab for n in v.split())}; Q = {k: busca(k) for k in CAMPOS}; notas = [j for j, c in enumerate(cab) if c and j not in Q["candidatas"].values() and califica([f[j] for f in h[1:] if j < len(f) and hay(f[j])])]
        pt = {k: len(v) for k, v in Q.items()}; pt["candidatas"] = pt["candidatas"] + len(notas) if "nombre" in Q["candidatas"] and ("anos" in Q["candidatas"] or len(notas) > 1) else 0; pt["tratos"] = pt["tratos"] if "pide" in Q["tratos"] and "nombre" in Q["tratos"] else 0; k = max(pt, key=pt.get)
        if pt[k] < 2: continue
        L, F, N = [], h[1:LISTAS[k] + 1], {}
        for j in [Q[k][c] for c in ("monto", "pide", "anos") if c in Q[k]] + (notas if k == "candidatas" else []):   # cada columna de cifras se lee completa; lo que no se puede leer queda vacío y se avisa
            V = [r for r, f in enumerate(F) if hay(celda(f, j))]; n, a = columna([F[r][j] for r in V]); mal = [r for r, x in zip(V, n) if k == "candidatas" and j in notas and x is not None and x not in CALIFICA]; a = [q for q in a if q[1] not in {str(F[r][j]).strip() for r in mal}] + [["nota", str(F[r][j]).strip(), ""] for r in mal] if k == "candidatas" and j in notas else a; n = [None if r in mal else x for r, x in zip(V, n)]; N |= {(r, j): "" if x is None else x for r, x in zip(V, n)}; A += [[q, x, y or str(h[0][j]).strip()] for q, x, y in a]
        for r, f in enumerate(F):
            y = {c: f[j] for c, j in Q[k].items() if j < len(f) and hay(f[j])}
            for c in ("monto", "pide", "anos"):
                if c in y: y[c] = N[r, Q[k][c]]
            for c in ("sigue", "listo"):
                if c in y: y[c] = 1 if si(y[c]) else 0
            if "destino" in y: d = llano(y["destino"]); y["destino"] = "precio" if re.search("precio|price|baja", d) else "garantia" if re.search("garant|asegur|escrow|secur", d) else "condicion" if re.search("condic|condit", d) else "nada"
            if k == "candidatas": y["notas"] = [N.get((r, j), 0) for j in notas]
            if y: L.append({c: str(v) if c in ("nombre", "area", "que", "haces", "responsable", "con", "asegura") else v for c, v in y.items()})
        R[k] = L
        if k == "candidatas" and notas: n = len(notas[:LISTAS["criterios"]]); R["criterios"] = [dict(nombre=str(h[0][j]).strip(), peso=100 // n + (1 if a < 100 % n else 0)) for a, j in enumerate(notas[:n])]
        if k == "tratos": R["rondas"] = dict(tipo="lista")
    if not R: raise ValueError("no encontré ninguna lista")
    return {**R, "avisos": A} if A else R
def califica(V):
    """Una columna de calificaciones: más de la mitad de sus celdas trae un número del 0 al 5. Las que no, quedan vacías y se avisa"""
    N = [n for n in columna(V)[0] if n is not None]; return sum(0 <= n <= 5 for n in N) * 2 > len(V)
def _cifras_json(o, A, k="", papa=""):
    """Las cifras que en el JSON vienen entre comillas, «3,5», se vuelven números. Lo que no se puede leer queda vacío y se avisa, como en una lista"""
    if isinstance(o, dict): return {a: _cifras_json(b, A, a, papa or a) for a, b in o.items()}
    if k == "avance" and mal_avance(o): A.append(["no_lee", "; ".join(map(str, o)) if isinstance(o, list) else str(o).strip(), k]); return ""
    if isinstance(o, list): return [_cifras_json(b, A, k, papa) for b in o]
    if (papa, k) == ("candidatas", "notas") and num(o, 0) not in CALIFICA: A.append(["nota", str(o).strip(), k]); return ""
    if not isinstance(o, str) or not o.strip() or k not in NUMEROS.get(papa, ()): return o
    n, y = lectura(o)
    if y or n is None: A.append(["leimos", o.strip(), y] if y else ["no_lee", o.strip(), k])
    return "" if n is None else n
def cuenta_sola(d, i="es"):
    """--sola: lo que vale la empresa sola, en una oración"""
    E, I, r, g, t, k = num(d.get("ebitda")), num(d.get("inversion")), num(d.get("tasa"), 12) / 100, num(d.get("crece"), 3) / 100, num(d.get("impuesto"), 30) / 100, num(d.get("capital")); assert E > 0 and "inversion" in d, "ebitda, inversion" if i == "es" else "ebitda, investment"; assert r > g, "tasa > crece" if i == "es" else "rate > growth"
    q, v = vale_sola(E, I, r, g, t, k); return v, f"Vale sola {P(v)} millones, {v / E:.1f} veces su EBITDA. Deja {P(q)} al año: ({P(E)} − {P(I)} de equipo) menos {t:.0%} de impuestos" + (f" y {P(k * g)} de capital de trabajo" if k else "") + "." if i == "es" else f"Stand-alone value is {P(v)} million, {v / E:.1f} times its EBITDA. It yields {P(q)} a year: ({P(E)} − {P(I)} of equipment) less {t:.0%} tax" + (f" and {P(k * g)} of working capital" if k else "") + "."
def cuenta_razon(d, i="es"):
    """--razon: lo que suma una razón, en una oración"""
    A = num(d.get("anual")); assert A, "anual" if i == "es" else "yearly"; v = vale_anual(A, num(d.get("tasa"), 12) / 100, num(d.get("impuesto"), 30) / 100, parte(d.get("avance"))); return v, f"Suma {P(v)} millones a lo que vale la empresa contigo." if i == "es" else f"It adds {P(v)} million to what the company is worth with you."
def ejemplo(cual="paqueteria", idioma="es"): return copy.deepcopy(EJEMPLOS[idioma][cual])
AYUDA = """Mergers engine: from the idea of buying a company to the day it is paid for, in fourteen steps.

  python3 motor.py --example courier example.json --en     snacks, courier or clinics
  python3 motor.py --blank case.json --en                  an empty case, with the rows that are almost always needed
  python3 motor.py case.json --en                          the decision and the fourteen steps, as text
  python3 motor.py case.json --check --en                  what is missing and what does not add up
  python3 motor.py case.json --if price=250 arrives=80 late=6 --en      another price, 80% of the benefits, six months late
  python3 motor.py case.json --if reasons.2.worth=0 --en                the second reason never arrives
  python3 motor.py case.json --html memo.html --en         the memo for the board
  python3 motor.py --alone ebitda=48 investment=6 rate=12 growth=3 tax=30 working_capital=18 --en     the company's stand-alone value
  python3 motor.py --reason yearly=5 ramp=50,90 rate=12 tax=30 --en                                   what a reason that takes time adds

Amounts are in millions. What the company and each reason are worth is measured on the day of the purchase; "today's value" also discounts the months left until then. Percentages are whole numbers: 11 is 11%."""
if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    A = sys.argv[1:]; i = "en" if "--en" in A else "es"; A = [{"--example": "--ejemplo", "--blank": "--blanco", "--check": "--revisar", "--if": "--si"}.get(a, a) for a in A if a != "--en"]; fuera = lambda o: print(json.dumps(guarda(o, i), ensure_ascii=False, indent=1))
    if not A or A[0] in ("-h", "--help"): print(__doc__ if i == "es" else AYUDA); sys.exit()
    raro = [a for a in A if a.startswith("--") and a not in ("--ejemplo", "--blanco", "--revisar", "--si", "--html", "--sola", "--alone", "--razon", "--reason")]
    if raro: sys.exit((f"Opción desconocida: «{raro[0]}». Corre --help para ver los comandos." if i == "es" else f"Unknown option: {raro[0]}. Run --help --en to see the commands."))
    if A[0] == "--ejemplo": k = dict(snacks="botanas", courier="paqueteria", clinics="veterinarias").get(A[1], A[1]) if len(A) > 1 else "paqueteria"; (_escribe_json(ejemplo(k, i), A[2], i) if len(A) > 2 else fuera(ejemplo(k, i))) if k in EJEMPLOS["es"] else print("botanas, paqueteria, veterinarias" if i == "es" else "snacks, courier, clinics"); sys.exit()
    if A[0] == "--blanco": _escribe_json(blanco(i), A[1], i) if len(A) > 1 else fuera(blanco(i)); sys.exit()
    def avisa(v): (y := lectura(v)[1]) and print(*avisos_de([["leimos", v, y]], i), file=sys.stderr)
    if A[0] in ("--sola", "--alone", "--razon", "--reason"):
        U = dict(investment="inversion", rate="tasa", growth="crece", tax="impuesto", working_capital="capital", yearly="anual", ramp="avance"); d = {U.get(k, k): v for k, _, v in (q.partition("=") for q in A[1:])}
        for k in d:
            if k not in ("ebitda", *U.values()) or (mal_avance(d[k]) if k == "avance" else num(d[k], None) is None): sys.exit(f"No pudimos leer «{k}»." if i == "es" else f"We couldn’t read “{k}”.")
            if k != "avance": avisa(d[k])
        try: print((cuenta_sola if A[0] in ("--sola", "--alone") else cuenta_razon)(d, i)[1])
        except AssertionError as z: sys.exit(("Falta o no cuadra: " if i == "es" else "Missing or wrong: ") + str(z))
        sys.exit()
    c = lee(A[0]); op = {}; [print(z, file=sys.stderr) for z in avisos_de(c.pop("avisos", []), i)]
    if not c: sys.exit(1)
    if "--si" in A:
        for s in A[A.index("--si") + 1:]:
            if s.startswith("--"): break
            if "=" not in s: sys.exit(f"Falta el valor: {s}=…" if i == "es" else f"Missing value: {s}=…")
            k, v = s.split("=", 1); k = {"price": "precio", "arrives": "llega", "late": "tarde", "maximum": "maximo"}.get(k, k); z = k.split(".")[-1]; camino = [q if q in EN else ES.get(q, q) for q in k.split(".") if not q.isdigit()]; cifra = z not in ("avance", "ramp") and num(v, None) is not None
            if cifra and camino == ["candidatas", "notas"] and num(v) not in CALIFICA: sys.exit(f"La calificación «{v}» no se usó. Escribe un número entero del 1 al 5." if i == "es" else f"The score “{v}” was not used. Enter a whole number from 1 to 5.")
            if cifra: avisa(v); v = num(v)
            elif v and camino and (camino[-1] in (*NUMEROS.get(camino[0], ()), "tarde", "maximo") or camino[-1] == "avance" and mal_avance(v)): sys.exit(f"No pudimos leer «{v}» en «{k}»." if i == "es" else f"We couldn’t read “{v}” in “{k}”.")
            if k in ("precio", "llega", "tarde", "maximo"): op[k] = int(v) if k == "tarde" else v
            else:                                       # razones.2.vale=0, hallazgos.1.monto=5, credito.debes=300, tasa=14
                Q = [int(q) - 1 if q.isdigit() else ES.get(q, q) if q not in EN else q for q in k.split(".")]; o = c
                try:
                    assert all(q != -1 for q in Q)
                    for q in Q[:-1]: o = o[q]
                    assert Q[-1] in EN or isinstance(Q[-1], int) and isinstance(o, list) and o[Q[-1]] is not None
                except (AssertionError, IndexError, KeyError, TypeError): sys.exit(f"Clave desconocida: «{k}»." if i == "es" else f"Unknown key: {k}.")
                o[Q[-1]] = v
                if Q[0] == "razones" and Q[-1] in ("anual", "avance") and isinstance(o, dict): o.pop("vale", None)   # si no, el valor escrito a mano taparía la prueba
                if len(Q) == 1 and Q[0] in ("tasa", "impuesto", "ebitda") and hay(normal(c).get("sola")): print(f"Ojo: escribiste a mano cuánto vale sola, y «{k}» no lo mueve. Deja vacío «sola» y llena «cuenta»." if i == "es" else f"Note: you entered the stand-alone value by hand, and “{k}” does not change it. Leave “stand_alone” empty and fill in “calculation”.")
    if "--html" in A:
        s = A[A.index("--html") + 1]; pathlib.Path(s).exists() and sys.exit(f"Ya existe {s} y no se sobrescribe. Indica otro nombre." if i == "es" else f"{s} already exists and will not be overwritten. Choose another name.")
        pathlib.Path(s).write_text(hoja(c, i, **op), encoding="utf-8"); print(s)
    elif "--revisar" in A: [print(f"[{dict(falta='falta', ojo='no cuadra')[r['tipo']] if i == 'es' else dict(falta='missing', ojo='does not add up')[r['tipo']]}] {PASOS.index(r['paso']) + 1}. {NOM[i][r['paso']]}: {r['texto']}") for r in revisa(c, i, **op)] or print("Todo cuadra." if i == "es" else "Everything adds up.")
    else:
        V = ve(c, i, **op); d = V["decision"]; print(d["s"], d["d"], "\n"); [print(f"{n + 1:>2}. {NOM[i][k]}: {' / '.join(dict.fromkeys(V['frases'][k]))}") for n, k in enumerate(PASOS)]
        for k in ("planb", "pago"):
            if V["tablas"][k] and not V["hueco"]["tesis"][0]: print(f"\n{NOM[i][k]}"); [print(f"   {a:<46}{b:>12}") for a, b, _ in V["tablas"][k]]
