#!/usr/bin/env python3
"""Arma la página del consejero, lista para abrir en el navegador, imprimir o guardar como PDF.

  python3 pagina.py pagina.json        deja pagina_del_consejero.html en la misma carpeta que pagina.json

El formato está en plantillas/pagina.json. Las cifras del proyecto salen de motor/motor.py; no se escriben a mano.
"""
import html, json, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "motor"))
IDIOMA = 'es'
LANG = 'es-MX'
K = {'empresa': 'empresa',
 'moneda': 'moneda',
 'junta': 'junta',
 'decision': 'decision',
 'postura': 'postura',
 'por_que': 'por_que',
 'riesgo': 'riesgo',
 'cambiaria': 'cambiaria',
 'falta': 'falta',
 'no_cuadra': 'no_cuadra',
 'casos': 'casos',
 'cuenta': 'cuenta',
 'origen': 'origen',
 'supuestos': 'supuestos',
 'nombre': 'nombre',
 'archivo': 'archivo',
 'dato': 'dato',
 'quien': 'quien',
 'peso': 'peso',
 'titulo': 'titulo',
 'renglones': 'renglones',
 'columnas': 'columnas'}
M = {'consejero': 'Consejero con IA',
 'postura': 'Postura del consejero',
 'riesgo': 'El mayor riesgo',
 'cambiaria': 'Qué me haría cambiar de opinión',
 'falta': 'Qué falta por saber',
 'no_cuadra': 'Papeles que se contradicen',
 'pie': 'El consejo decide y firma. Esta página es una opinión.',
 'la_cuenta': 'La cuenta',
 'titulo_cuenta': 'Caja con el promedio de tus proyectos anteriores ({})',
 'titulo_barras': 'Caja más baja ({})',
 'queda': 'Quedan',
 'pagos': 'Mensualidades del crédito',
 'escenarios': ['Según el plan', 'Con tu promedio', 'Si se repite lo peor'],
 'escenarios_uno': ['Según el plan', 'Si se repite'],
 'minimo': 'La línea punteada marca el mínimo de {}.',
 'minimos': 'Mínimo: {} como viene y {} con los cambios.',
 'no_cabe': 'No cabe en una hoja: quita unas {} palabras. Saca una idea completa en vez de recortar las oraciones.',
 'titulo_fecha': 'Fecha y costo según tu historial',
 'opera': 'Empieza a operar',
 'cuesta': 'Cuesta',
 'mes': 'Mes {}',
 'pide': 'Ver con {}.',
 'nada_falta': 'Nada que cambie la decisión.',
 'atras': 'De dónde salen las cifras',
 'origen': 'Dato y papel',
 'supuestos': 'Supuestos de la cuenta',
 'sale': 'pagina_del_consejero.html',
 'lista': 'Lista: {}',
 'sueltas': 'Revisa estos montos que aparecen en tus textos, pero no en los datos ni en la cuenta: {}.',
 'corrige': 'Corrige pagina.json:',
 'falta_campo': 'Falta «{}».',
 'largo': '«{}» tiene {} palabras y caben {}.',
 'cuantos': '«{}» lleva entre {} y {} renglones, y tiene {}.',
 'sin_cuenta': 'Falta la cuenta: pon «casos» o «cuenta».',
 'no_suma': 'Los renglones de la cuenta suman {} y el último dice {}. Si llevan subtotales está bien; si no, corrígela.',
 'sobra': 'Estos campos de pagina.json no existen en la plantilla y no salen en la hoja: {}.',
 'sin_archivo': 'No encuentro {}. Si no lo usas, quítalo de «casos».'}
UNIDAD = {'millones': 'millones de {}', 'miles': 'miles de {}', 'pesos': '{}'}
SUJETO = [('No dijiste cuánto', 'Los papeles no dicen cuánto'),
 ('No pusiste un mínimo de caja', 'Los papeles no traen un mínimo de caja'),
 ('No pusiste cuántos pagos son', 'Los papeles no dicen cuántos pagos son'),
 ('No indicaste cuándo', 'Los papeles no dicen cuándo'),
 ('que escribiste', 'que vienen en los papeles')]
INSTRUCCION = '(?i)\\b(escr[ií]be(lo|la)?|c[aá]mbialo|agr[eé]ga(los|s)?)\\b'
MINUSCULA = '^(Junta|Comité|Sesión|Consejo|Reunión)'
TOPES = {'empresa': 8, 'junta': 8, 'decision': 14, 'postura': 45, 'por_que': 65, 'riesgo': 50}
LISTAS = {'cambiaria': (1, 3, 30), 'falta': (0, 4, 40), 'no_cuadra': (0, 3, 34)}

e = lambda s: re.sub(r"(\$[\d.,]*\d) (?=[^\W\d])", "\\1&nbsp;", html.escape(str(s), quote=True))
punto = lambda s: str(s).strip() if str(s).strip().endswith((".", "?", "!")) else str(s).strip() + "."
palabras = lambda s: len(str(s).split())
vacio = lambda s: not str(s or "").strip() or str(s).strip().startswith("<")


def para_la_hoja(s):
    """Los supuestos del motor le hablan a quien llena el caso; en la hoja los lee el consejo. Quita la instrucción del final y cambia el sujeto."""
    for a, b in SUJETO:
        s = s.replace(a, b)
    f = re.split(r"(?<=[.])\s+", s)
    return " ".join(x for i, x in enumerate(f) if not i or not re.search(INSTRUCCION, x))


AVISOS = []; MONEDA = ["pesos"]
unidad = lambda caso: UNIDAD[caso.get("unidad") or "millones"].format(MONEDA[0])


def lee(ruta):
    """Abre un JSON aunque PowerShell o el Bloc de notas lo hayan guardado con otra codificación."""
    with open(ruta, "rb") as f:
        b = f.read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return json.loads(b.decode("utf-16"))
    try:
        return json.loads(b.decode("utf-8-sig"))
    except UnicodeDecodeError:
        return json.loads(b.decode("cp1252"))


def revisa(p):
    """Lo que falta o no cabe. La página es una sola hoja: los textos largos se recortan, no se achica la letra."""
    malo = []
    for k, tope in TOPES.items():
        if vacio(p.get(K[k])):
            malo.append(M["falta_campo"].format(K[k]))
        elif palabras(p[K[k]]) > tope:
            malo.append(M["largo"].format(K[k], palabras(p[K[k]]), tope))
    for k, (minimo, maximo, tope) in LISTAS.items():
        x = [i for i in p.get(K[k]) or [] if not (isinstance(i, str) and vacio(i))]
        if not minimo <= len(x) <= maximo:
            malo.append(M["cuantos"].format(K[k], minimo, maximo, len(x)))
        for i, y in enumerate(x, 1):
            n = palabras(y if isinstance(y, str) else " ".join(str(v) for v in y.values()))
            if n > tope:
                malo.append(M["largo"].format("%s %d" % (K[k], i), n, tope))
    if not p.get(K["casos"]) and not p.get(K["cuenta"]):
        malo.append(M["sin_cuenta"])
    return malo


def numeros(x):
    if isinstance(x, dict):
        return [n for v in x.values() for n in numeros(v)]
    if isinstance(x, list):
        return [n for v in x for n in numeros(v)]
    if isinstance(x, str):
        return [float(m.replace(",", "")) for m in re.findall(r"\d[\d,]*(?:\.\d+)?", x)]
    return [abs(x)] if isinstance(x, (int, float)) and not isinstance(x, bool) else []


def sueltas(p, conocidos):
    """Los montos escritos en los textos que no están en la cuenta ni en los datos: casi siempre son un error de copiado."""
    t = " ".join([str(p[K[k]]) for k in TOPES] + [str(i) for i in p.get(K["cambiaria"]) or []]); r = []
    for m in re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", t):
        n = float(m.replace(",", "")); paso = 0.5 if "." not in m else 0.5 * 10 ** -len(m.split(".")[1])
        if not any(abs(n - c) <= paso * 1.02 for c in conocidos) and "$" + m not in r:
            r.append("$" + m)
    return r


def con_signo(x, d=1):
    if isinstance(x, str):
        return e(x)
    return ("−" if x < 0 else "") + "$" + format(abs(x), ",.%df" % d)


def cuenta_a_mano(c):
    """La cuenta de una decisión que no es un proyecto: una columna de cifras o varias, para comparar opciones."""
    R = c[K["renglones"]]; col = c.get(K["columnas"]) or []; n = [v for x in R for v in x[1:] if isinstance(v, (int, float))]
    d = 0 if all(float(v).is_integer() for v in n) else 1
    for i in range(1, len(R[-1])):
        v = [x[i] for x in R if len(x) > i]
        if len(v) > 2 and all(isinstance(y, (int, float)) for y in v) and abs(sum(v[:-1]) - v[-1]) > max(0.051, abs(v[-1]) * 0.001):
            AVISOS.append(M["no_suma"].format(con_signo(round(sum(v[:-1]), 2)), con_signo(v[-1])))
    cab = "<tr><th></th>%s</tr>" % "".join("<th>%s</th>" % e(x) for x in col) if col else ""
    f = "".join('<tr%s><td>%s</td>%s</tr>' % (' class="queda"' if i == len(R) - 1 else "", e(x[0]), "".join("<td>%s</td>" % con_signo(v, d) for v in x[1:])) for i, x in enumerate(R))
    return '<div><h2>%s</h2><table class="cuenta">%s%s</table></div>' % (e(c.get(K["titulo"]) or M["la_cuenta"]), cab, f)


def cuenta_del_motor(casos, motor):
    """Una o dos columnas: el proyecto como viene y con los cambios que pide el consejero."""
    col = []; filas = {}; orden = []
    for nombre, caso, r in casos:
        s = r["escenarios"]["promedio"]; caja = s["caja"]; d = {}
        cuenta = []                              # dos pagos con el mismo nombre van en un renglón, con su suma
        for x in caja["cuenta"]:
            igual = [y for y in cuenta if x["clave"] == "salida" and y["clave"] == "salida" and y["nombre"] == x["nombre"]]
            if igual:
                igual[0]["monto"] += x["monto"]
            else:
                cuenta.append(dict(x))
        for x, y in zip(cuenta, motor.renglones(caso, cuenta, IDIOMA)):
            k = ("pagos" if x["clave"].startswith("pagos") else x["clave"]) + ("|" + x["nombre"] if x.get("nombre") else "")
            d[k] = y["cifra"]
            if k not in filas:
                filas[k] = y["texto"]; orden.append(k)
            elif filas[k] != y["texto"]:
                filas[k] = re.sub(r"\s*\([^)]*\)$", "", filas[k]) if x["clave"] == "operacion" else M["queda"] if k == "queda" else M["pagos"] if k == "pagos" else filas[k]
        col.append(d)
    orden = [k for k in orden if k != "queda"] + ["queda"]
    cab = "<tr><th></th>%s</tr>" % "".join("<th>%s</th>" % e(n) for n, _, _ in casos) if len(casos) > 1 else ""
    f = "".join('<tr%s><td>%s</td>%s</tr>' % (' class="queda"' if k == "queda" else "", e(filas[k]), "".join("<td>%s</td>" % e(d.get(k, "$0")) for d in col)) for k in orden)
    return '<h2>%s</h2><table class="cuenta">%s%s</table>' % (e(M["titulo_cuenta"].format(unidad(casos[0][1]))), cab, f)


def barras(casos, motor):
    """La caja más baja en tres situaciones contra el mínimo: según el plan, con el promedio y con lo peor de los proyectos anteriores."""
    un = len(casos[0][2]["historia"]["proyectos"]) == 1
    S = ["plan", "promedio"] if un else ["plan", "promedio", "peor"]
    V = [[r["escenarios"][s]["caja"]["minima"] for _, _, r in casos] for s in S]
    minimos = [c["caja"].get("minimo") or 0 for _, c, _ in casos]; minimo = minimos[0]
    hoy = casos[0][1]
    alto, bajo = max(minimos + [v for g in V for v in g] + [1e-9]), min([0] + [v for g in V for v in g])
    A, B, L, R0 = 22, 168, 4, 336; y = lambda v: A + (alto - v) / (alto - bajo) * (B - A); paso = (R0 - L) / len(S); an = 30 if len(casos) > 1 else 44
    g, T = [], []
    for i, vs in enumerate(V):
        x0 = L + paso * i + paso / 2 - (an * len(vs) + 6 * (len(vs) - 1)) / 2
        for j, v in enumerate(vs):
            x = x0 + j * (an + 6); a, b = sorted((y(v), y(0)))
            g.append('<rect%s x="%.1f" y="%.1f" width="%d" height="%.1f"/>' % (' class="dos"' if j else "", x, a, an, max(b - a, 1.5)))
            t = ("−" if v < 0 else "") + "$" + motor.cifra(abs(v), hoy["proyecto"]["costo"], minimos[j])
            T.append('<text class="v" x="%.1f" y="%.1f">%s</text>' % (x + an / 2, a - 5 if v >= 0 else b + 13, e(t)))
        T.append('<text class="s" x="%.1f" y="%d">%s</text>' % (L + paso * i + paso / 2, B + 30, e(M["escenarios_uno"][i] if un else M["escenarios"][i])))
    m = ["$" + motor.cifra(x, hoy["proyecto"]["costo"], None) for x in minimos]
    t = M["minimo"].format(m[0]) if len(set(m)) == 1 else M["minimos"].format(m[0], m[1])
    for x in sorted(set(minimos)):
        g.append('<line class="m" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (L, R0, y(x), y(x)))
    g.append('<line class="c" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (L, R0, y(0), y(0)))
    clave = ""
    if len(casos) > 1:
        clave = '<p class="clave"><i></i>%s<i class="dos"></i>%s</p>' % (e(casos[0][0]), e(casos[1][0]))
    return '<h2>%s</h2>%s<svg viewBox="0 0 340 204" role="img" aria-label="%s">%s</svg><p class="nota">%s</p>' % (e(M["titulo_barras"].format(unidad(hoy))), clave, e(M["titulo_barras"].format("")), "".join(g + T), e(t))


def fecha_y_costo(casos, motor):
    """Si no hay datos de caja, la cuenta es la fecha y el costo corregidos con lo que pasó antes."""
    n, c, r = casos[0]; f = ""
    for s, t in zip(["plan", "promedio", "peor"], M["escenarios"]):
        x = r["escenarios"][s]; f += "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(t), e(M["mes"].format(int(motor.redondea(x["abre"], 0)))), e(motor.dinero(x["costo"], c, IDIOMA, None)))
    return '<h2>%s</h2><table class="cuenta"><tr><th></th><th>%s</th><th>%s</th></tr>%s</table>' % (e(M["titulo_fecha"]), e(M["opera"]), e(M["cuesta"]), f)


def renglones_de(s, ancho, letra):
    """En cuántos renglones cae un texto, con el ancho aproximado de cada letra en Arial."""
    w = lambda c: 0.27 if c in " iljtfrI.,:;'|()!" else 0.86 if c in "mwMW%" else 0.68 if c.isupper() else 0.55
    n, x = 1, 0.0
    for q in str(s).split():
        z = sum(map(w, q)) * letra
        if x and x + 0.27 * letra + z > ancho:
            n, x = n + 1, z
        else:
            x += z + (0.27 * letra if x else 0)
    return n


def alto(p, cuenta, u):
    """Cuánto mide la primera hoja, en pixeles, con la letra a escala u. Una hoja carta mide 1056."""
    L, T = 13.4 * u, 12.6 * u; r = renglones_de; lin = 1.42 * L; hueco = 14 if u == 1 else 12; h2 = 1.3 * T + 4
    lista = lambda x, ancho: h2 + sum(r(i, ancho, L) * lin + 4 for i in x)
    filas = [(html.unescape(a), b.count("<td>")) for a, b in re.findall(r"<tr[^>]*><td>(.*?)</td>(.*?)</tr>", cuenta)]; dos = any(n > 1 for _, n in filas)
    tabla = 2 * h2 + (2 * 1.42 * T + 8 if dos else 0) + sum(r(a, (165 if dos else 235) if "<svg" in cuenta else 470 if dos else 560, T) * 1.42 * T + 8.2 for a, _ in filas)
    falta = ["%s %s %s" % (i[K["dato"]], M["pide"].format(i[K["quien"]]), i[K["peso"]]) for i in p.get(K["falta"]) or []] or [M["nada_falta"]]
    h = 88 + 17 + 26 + 30.3 * r(p[K["decision"]], 690, 26) + 29 + h2 + 24.7 * u * r(p[K["postura"]], 655, 18.6 * u) + 7 + lin * r(p[K["por_que"]], 655, L) + h2 + lin * r(p[K["riesgo"]], 690, L)
    h += max(tabla, h2 + 268 if "<svg" in cuenta else 0) + max(lista(p[K["cambiaria"]], 312), lista(falta, 306)) + (lista(p[K["no_cuadra"]], 675) + hueco if p.get(K["no_cuadra"]) else 0)
    return h + hueco * 6


def arma(ruta):
    p = lee(ruta); base = os.path.dirname(os.path.abspath(ruta))
    if not isinstance(p.get(K["cuenta"]), dict) or not p[K["cuenta"]].get(K["renglones"]):
        p[K["cuenta"]] = None
    MONEDA[0] = MONEDA[0] if vacio(p.get(K["moneda"])) else p[K["moneda"]]
    malo = revisa(p) + [M["sin_archivo"].format(x[K["archivo"]]) for x in p.get(K["casos"]) or [] if not os.path.exists(os.path.join(base, x[K["archivo"]]))]
    if malo:
        raise SystemExit(M["corrige"] + "\n- " + "\n- ".join(malo))
    casos, supuestos, conocidos = [], [], [n for k in ("cuenta", "origen", "supuestos") for n in numeros(p.get(K[k]) or [])]
    if p.get(K["casos"]):
        import motor
        for x in p[K["casos"]][:2]:
            c = lee(os.path.join(base, x[K["archivo"]])); r = motor.decide(c); t = motor.textos(c, r, IDIOMA)
            if r["errores"]:
                raise SystemExit(x[K["archivo"]] + "\n- " + "\n- ".join(t["errores"]))
            casos.append((x[K["nombre"]], c, r)); conocidos += numeros(c) + numeros(r)
            supuestos += [s for s in map(para_la_hoja, t["supuestos"]) if s not in supuestos]
        hay = all(r["veredicto"] != "sin_caja" for _, _, r in casos)
        cuenta = '<div class="dos_col"><div>%s</div><div>%s</div></div>' % (cuenta_del_motor(casos, motor), barras(casos, motor)) if hay else fecha_y_costo(casos, motor)
    else:
        cuenta = cuenta_a_mano(p[K["cuenta"]])
    u = next((x for x in (1, 0.93) if alto(p, cuenta, x) <= 1024), None)
    if not u:
        raise SystemExit(M["no_cabe"].format(int((alto(p, cuenta, 0.93) - 1024) / 18 * 9) + 10))
    supuestos = [s for s in p.get(K["supuestos"]) or [] if not vacio(s)] + supuestos
    lista = lambda x: "<ul>%s</ul>" % "".join("<li>%s</li>" % e(punto(i)) for i in x)
    falta = "<ul>%s</ul>" % "".join("<li><b>%s</b> %s %s</li>" % (e(punto(i[K["dato"]])), e(M["pide"].format(re.sub(r"^(The|El|La|Los|Las) ", lambda m: m[0].lower(), i[K["quien"]].rstrip(". ")))), e(punto(i[K["peso"]]))) for i in p[K["falta"]]) if p.get(K["falta"]) else "<p>%s</p>" % e(M["nada_falta"])
    choca = '<section><h2>%s</h2>%s</section>' % (e(M["no_cuadra"]), lista(p[K["no_cuadra"]])) if p.get(K["no_cuadra"]) else ""
    origen = "".join("<tr><td>%s</td><td>%s</td></tr>" % (e(a), e(b)) for a, b in p.get(K["origen"]) or [])
    atras = '<article class="hoja"><h1 class="chico">%s</h1>%s%s</article>' % (
        e(M["atras"]), '<section><h2>%s</h2><table class="origen">%s</table></section>' % (e(M["origen"]), origen) if origen else "",
        "<section><h2>%s</h2>%s</section>" % (e(M["supuestos"]), lista(supuestos)) if supuestos else "") if origen or supuestos else ""
    cuerpo = ('<article class="hoja"><header><span>%s</span><span>%s</span></header><h1>%s</h1>'
              '<div class="postura"><h2>%s</h2><p class="grande">%s</p><p>%s</p></div>'
              '<section><h2>%s</h2><p>%s</p></section>%s<div class="dos_col"><section><h2>%s</h2>%s</section><section><h2>%s</h2>%s</section></div>%s<footer>%s</footer></article>%s') % (
        e(M["consejero"]), e(p[K["empresa"]].strip(" ,") + ", " + re.sub(MINUSCULA, lambda m: m[0].lower(), p[K["junta"]])), e(p[K["decision"]]), e(M["postura"]), e(p[K["postura"]]), e(p[K["por_que"]]),
        e(M["riesgo"]), e(p[K["riesgo"]]), cuenta, e(M["cambiaria"]), lista(p[K["cambiaria"]]), e(M["falta"]), falta, choca, e(M["pie"]), atras)
    sale = os.path.join(base, M["sale"])
    with open(sale, "w", encoding="utf-8") as f:
        f.write('<!doctype html>\n<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>%s</title><style>%s</style></head><body%s>%s</body></html>\n' % (LANG, e(p[K["decision"]]), CSS, ' class="junta"' if u < 1 else "", cuerpo))
    print(M["lista"].format(sale)); s = sueltas(p, conocidos)
    raros = [k for k in p if k not in K.values()]
    for x in ([M["sobra"].format(", ".join(raros))] if raros else []) + AVISOS + ([M["sueltas"].format(", ".join(s))] if s else []):
        print(x)


CSS = """@page{size:letter;margin:0}*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#e6ebf2}
body{margin:0;font:400 13.4px/1.42 Archivo,'Segoe UI','Helvetica Neue',Arial,sans-serif;color:#273856}
.hoja{width:8.5in;max-width:100%;min-height:11in;margin:24px auto;padding:.5in .62in .42in;background:#fff;display:flex;flex-direction:column;gap:14px;box-shadow:0 8px 30px rgb(12 35 71/.12)}
header,footer{display:flex;justify-content:space-between;gap:16px;font-size:12px;color:#4b5a6c}footer{margin-top:auto;padding-top:9px;border-top:1px solid #d5dce5}
h1,h2,p,ul{margin:0}h1{font:400 27px/1.12 Georgia,'Times New Roman',serif;letter-spacing:-.02em;color:#0d1626}h1.chico{font-size:23px}
h2{font-size:12.6px;line-height:1.3;font-weight:700;color:#0f4d92;margin-bottom:4px}
.postura{background:#f7f2e7;padding:14px 18px 15px}.postura h2{color:#7c6124}.grande{font:400 19px/1.3 Georgia,'Times New Roman',serif;color:#0d1626;margin-bottom:7px}
.dos_col{display:grid;grid-template-columns:1fr 1fr;gap:26px}ul{padding-left:15px}li{margin-bottom:4px}li::marker{color:#b3924a}
table{border-collapse:collapse;width:100%;font-size:12.6px}td,th{padding:3.6px 0;border-bottom:1px solid #e3e8ef;text-align:right;vertical-align:top;font-variant-numeric:tabular-nums;white-space:nowrap}
th{font-weight:600;color:#4b5a6c;padding-left:10px;white-space:normal;vertical-align:bottom}td+td{padding-left:10px}td:first-child{text-align:left;white-space:normal}.junta{font-size:12.5px}.junta .hoja{gap:12px}.junta .grande{font-size:17.6px}.junta table{font-size:11.7px}.junta h2{font-size:12px}
.queda td{font-weight:700;color:#0d1626;border-bottom:0;border-top:1.5px solid #0c2347}
.origen td{text-align:left;white-space:normal}.origen td+td{width:42%;color:#4b5a6c}
svg{display:block;width:100%;height:auto;font-size:11.5px;fill:#273856}svg text{text-anchor:middle;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}.v{font-weight:700;font-size:12.5px;fill:#0d1626}
rect{fill:#8f9bad}rect.dos{fill:#1f6fc4}.m{stroke:#b3924a;stroke-width:1.6;stroke-dasharray:5 3}.c{stroke:#8f9bad;stroke-width:1}
.nota{font-size:12px;color:#7c6124;font-weight:600}.clave{font-size:12px;display:flex;align-items:center;flex-wrap:wrap;gap:0 6px;margin-bottom:2px}.clave i{width:11px;height:11px;background:#8f9bad}.clave i.dos{background:#1f6fc4;margin-left:10px}
@media(max-width:700px){body,body.junta{font-size:15.5px}.hoja{padding:22px 18px;margin:0 auto 12px}.dos_col{grid-template-columns:1fr;gap:18px}table,.junta table{font-size:14.5px}h2,.junta h2{font-size:14px}}
@media print{html{background:#fff}.hoja{margin:0;box-shadow:none;break-after:page;width:auto;min-height:10.98in}.hoja:last-child{break-after:auto}}"""

if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    arma(sys.argv[1])
