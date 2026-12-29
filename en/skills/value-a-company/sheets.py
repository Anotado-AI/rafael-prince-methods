#!/usr/bin/env python3
"""Builds the valuation note and the questions for the owners, ready to open in a browser, print, or save as a PDF.

  python3 sheets.py case.json note.json     leaves valuation_note.html and questions_for_the_owners.html next to note.json

Figures come from motor/motor.py; none are typed by hand. The format of both files is in templates/.
"""
import copy, html, json, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "motor"))
import motor
IDIOMA, LANG = 'en', 'en-US'
K = {'negocio': 'business',
 'plan': 'plan',
 'campo': 'field',
 'dice': 'says',
 'por_que': 'why',
 'condiciones': 'conditions',
 'riesgos': 'risks',
 'no_cuadra': 'conflicts',
 'ordenes': 'hidden_instructions',
 'preguntas': 'questions',
 'pregunta': 'question',
 'papel': 'document',
 'confianza': 'reassuring',
 'delata': 'warning'}
M = {'sale': 'valuation_note.html',
 'sale_preguntas': 'questions_for_the_owners.html',
 'marca': 'Value a company',
 'titulo': {'comprar': 'What has to happen to pay {precio} for {empresa}',
            'vender': '{empresa}: what they are offering and what it is worth',
            'socio': '{empresa}: what it is worth before the partner joins',
            'sin': 'What {empresa} is worth'},
 'empresa': 'the company',
 'respuesta': 'The answer',
 'negocio': 'How it makes money',
 'escalera': 'What the whole company is worth, before paying its debt (millions of Mexican pesos)',
 'linea': {'comprar': 'Asking {}', 'vender': 'Offered {}', 'socio': 'Valuation: {}'},
 'plan': 'The plan against the documents',
 'plan_cab': ['', 'Plan says', 'We used', 'If the plan is right', 'What the documents say'],
 'plan_resto': 'Other claims in the plan that do not hold',
 'plan_todo': 'Value as is, with the full plan',
 'pruebas': 'How the value changes if something goes wrong (millions)',
 'recibe': 'What the owner receives (millions)',
 'recibe_falta': 'Not yet included: {}.',
 'y': (' and ', ', and '),
 'socio': 'The partner’s math (millions)',
 'condiciones': {'comprar': 'Verify before signing', 'vender': 'Reasons to ask for more', 'socio': 'Verify before signing'},
 'riesgos': 'Risks that would lower the price',
 'falta': 'Still to request',
 'falta_mas': 'Also to request',
 'nada_falta': 'No additional documents were needed.',
 'pie': 'An estimate based on the documents provided. It does not replace an appraisal or an accountant’s review.',
 'privada': {'comprar': 'This sheet shows your maximum price: do not share it with the owners.',
             'vender': 'This sheet is for you: do not share it with the buyer.',
             'socio': 'This sheet is for you: do not share it with the other side.'},
 'atras': 'Where the figures come from',
 'ebitda': 'From reported profit to a normal year’s EBITDA',
 'ebitda_total': 'EBITDA in a normal year',
 'fuentes': 'Figure and source',
 'cuesta': ' (cost)',
 'no_cuadra': 'Conflicting documents',
 'ordenes': 'Hidden instructions in the documents',
 'tasa': 'Cost of capital',
 'supuestos': 'What we assumed where documents gave no figure',
 'reglas': 'Rules behind the math',
 'avisos': 'To review',
 'buscar': 'What to look for in each answer',
 'buscar_cab': ['Question', 'Reassuring', 'Warning sign'],
 'buscar_pie': {'comprar': 'This sheet is for you. Send the owners questions_for_the_owners.html, which has only the questions.',
                'vender': 'This sheet helps you prepare your answers: do not share it with the buyer.',
                'socio': 'This sheet is for you. Send the other side questions_for_the_owners.html, which has only the questions.'},
 'preguntas': {'comprar': 'Questions for the owners of {empresa}', 'vender': 'What they will ask you about {empresa}', 'socio': 'Questions for the owners of {empresa}'},
 'papel': 'Supporting document: {}',
 'total': 'Total',
 'lista': 'Done: {}',
 'corrige': 'Fix note.json:',
 'corrige_caso': 'Fix the case:',
 'falta_campo': '“{}” is missing.',
 'largo': '“{}” has {} words; the limit is {}.',
 'cuantos': '“{}” requires {} to {} items, but has {}.',
 'mal_campo': 'In “plan”, “{}” is not a field in the case or its value does not work.',
 'sueltas': 'Check these amounts: they are in your text but not in the case or the math: {}.',
 'sin_fuente': 'No document in “fuentes” for: {}. Add it, or set the figure to null and request it in “falta”.',
 'con_nombre': 'Check that there are no names of individuals, tax IDs, or home addresses.',
 'aviso': 'Program warning: {}',
 'fecha': '{} {}',
 'meses': 'January February March April May June July August September October November December'}
TOPES = {"negocio": 65}
EN_LA_PRIMERA = 4                                      # renglones del plan y de lo que falta que caben en la primera hoja; los demás van atrás
# los mismos límites que piden plantillas/ y referencias/preguntas.md: renglones mínimo y máximo, y palabras de cada uno
LISTAS = {"plan": (0, 6, 22), "condiciones": (1, 3, 30), "riesgos": (0, 2, 30), "no_cuadra": (0, 5, 40), "ordenes": (0, 3, 45), "preguntas": (8, 12, 110)}
NO_VAN = ("sin_corregir", "ebitda_no_cuadra", "pesos_de_hoy", "crece_despues_tope", "sector_otro")      # avisos para quien llena el caso, no para quien lee la nota
CON_FUENTE = ["negocio.ventas", "negocio.crece_cantidad_pct", "negocio.crece_precio_pct", "negocio.crece_despues_pct", "negocio.mercado_crece_pct", "negocio.cliente_mayor_pct", "negocio.se_va_con_el_dueno_pct",
              "efectivo.utilidad_operacion", "efectivo.depreciacion", "efectivo.ebitda", "efectivo.ajustes", "efectivo.ebitda_en_10_anos_pct", "efectivo.costos_fijos", "efectivo.invierte_al_ano", "efectivo.obras",
              "efectivo.por_cobrar", "efectivo.inventario", "efectivo.por_pagar", "efectivo.anticipos", "efectivo.otros_de_trabajo", "efectivo.capital_de_trabajo", "valor.tasa_pct", "valor.deuda", "valor.caja_libre",
              "valor.pasivos_laborales", "valor.capital_al_cierre", "valor.inmuebles_aparte", "valor.impuestos_y_gastos_de_la_venta", "precio.monto", "comprador.ahorra_al_ano", "comprador.costos_repetidos", "comprador.cuesta_unir", "comprador.pierde_de_una_vez"]

e = lambda s: re.sub(r"(\$[\d.,]*\d) (?=[^\W\d])", "\\1&nbsp;", html.escape(re.sub(r"(?<=\w)'(?=\w)|(?<=s)'(?=\s)", "’", str(s)), quote=True))
punto = lambda s: str(s).strip() if str(s).strip().endswith((".", "?", "!")) else str(s).strip() + "."
mayus = lambda s: s[:1].upper() + s[1:]
palabras = lambda s: len(str(s).split())
vacio = lambda s: s is None or not str(s).strip() or str(s).strip().startswith("<")
lista = lambda x: "<ul>%s</ul>" % "".join("<li>%s</li>" % e(punto(i)) for i in x)
seccion = lambda t, c: "<section><h2>%s</h2>%s</section>" % (e(t), c) if c else ""
campo = lambda k: mayus(re.sub(r"^(el dato de|el|la|los|las|the) ", "", motor.FRASES[IDIOMA]["campos"].get(re.sub(r"\.\d+\.", ".", k), k)))


def fecha(x):
    y = re.match(r"(\d{4})-(\d{2})", str(x or ""))
    return M["fecha"].format(M["meses"].split()[int(y[2]) - 1], y[1]) if y and 0 < int(y[2]) < 13 else str(x or "")


def lee(ruta):
    try:
        return motor.abre_json(ruta)
    except (OSError, ValueError) as x:
        raise SystemExit("%s: %s" % (ruta, x))


def limpia(x):
    """Quita los renglones de la plantilla que se quedaron sin llenar."""
    if isinstance(x, dict):
        return {k: limpia(v) for k, v in x.items()}
    if isinstance(x, list):
        return [y for y in map(limpia, x) if y is not None and not (isinstance(y, dict) and y and all(vacio(v) for v in y.values()))]
    return None if isinstance(x, str) and vacio(x) else x


def revisa(n):
    malo = []
    for k, tope in TOPES.items():
        if vacio(n.get(K[k])):
            malo.append(M["falta_campo"].format(K[k]))
        elif palabras(n[K[k]]) > tope:
            malo.append(M["largo"].format(K[k], palabras(n[K[k]]), tope))
    for k, (minimo, maximo, tope) in LISTAS.items():
        x = n.get(K[k]) or []
        if not minimo <= len(x) <= maximo:
            malo.append(M["cuantos"].format(K[k], minimo, maximo, len(x)))
        for i, y in enumerate(x, 1):
            p = palabras(y if isinstance(y, str) else y.get(K["por_que"]) or "" if k == "plan" else " ".join(str(v) for v in y.values()))
            if p > tope:
                malo.append(M["largo"].format("%s %d" % (K[k], i), p, tope))
    for i, y in enumerate(n.get(K["preguntas"]) or [], 1):
        malo += [M["falta_campo"].format("%s %d, %s" % (K["preguntas"], i, K[k])) for k in ("pregunta", "papel", "confianza", "delata") if vacio(y.get(K[k]))]
    return malo


def dato(c, k):
    x = c
    for p in k.split("."):
        x = x[int(p) - 1] if isinstance(x, list) and p.isdigit() and 0 < int(p) <= len(x) else x.get(p) if isinstance(x, dict) else None
    return x


def pon(c, k, v):
    p = k.split("."); x = c
    for q in p[:-1]:
        if isinstance(x, list):
            x = x[int(q) - 1]
        else:
            if x.get(q) is None:
                x[q] = {}
            x = x[q]
    x[p[-1]] = v
    if k == "efectivo.ebitda":
        c["efectivo"]["ajustes"] = None


def decir(c, k, v):
    """Un dato del caso como se enseña: porcentaje, monto o texto."""
    if not motor.es_numero(v):
        return str(v)
    if k.endswith("_pct"):
        return motor.pct(v, 1)
    return str(v) if k.endswith(("_anos", "protege_ano", ".ano")) else motor.dinero(v / motor.UNIDADES[c.get("unidad") or "millones"], IDIOMA)


def contra_el_plan(c, r, plan):
    """Cuánto cambiaría el valor si fuera cierto lo que dice el plan: un dato a la vez y todos juntos."""
    q, filas, todo, malo, usado = motor.UNIDADES[c.get("unidad") or "millones"], [], copy.deepcopy(c), [], []
    for y in plan:
        k, v = str(y.get(K["campo"])), y.get(K["dice"]); clave = "mejor_operada" if k.startswith("mejoras.") else "precio_maximo" if k.startswith("comprador.") else "como_esta"
        x = copy.deepcopy(c)
        try:
            pon(x, k, v)
            if k.startswith("mejoras."):
                x["mejoras"][int(k.split(".")[1]) - 1].update(activa=True, en_el_plan="no")
            z = motor.valua(x)
        except (KeyError, IndexError, TypeError, ValueError):
            z = None
        if re.sub(r"\.\d+\.", ".", k) not in motor.FRASES[IDIOMA]["campos"] or not motor.es_numero(v) or z is None or z["errores"] or k.startswith("mejoras.") and dato(c, ".".join(k.split(".")[:2])) is None:
            malo.append(M["mal_campo"].format(k)); continue
        d = z["valores"][clave] - r["valores"][clave]; hoy = r["ebitda"]["monto"] if k == "efectivo.ebitda" else dato(c, k); usado.append(z["valores"][clave]); usado.append(d)
        if k.startswith("mejoras.") and k.endswith(("deja_al_ano", "libera_de_una_vez")) and not r["valores"]["mejoras"][int(k.split(".")[1]) - 1]["suma"]:
            hoy = 0
        if hoy is None and k == "efectivo.ebitda_en_10_anos_pct":
            hoy = r["ebitda"]["pct"]
        filas.append((abs(d), motor.nombra(c, int(k.split(".")[1]) - 1, IDIOMA) if k.startswith("mejoras.") else campo(k), decir(c, k, v), "" if hoy is None else decir(c, k, hoy), ("−" if d < 0 else "+") + motor.dinero(abs(d) / q, IDIOMA), punto(y[K["por_que"]]) if y.get(K["por_que"]) else ""))
        if clave == "como_esta":
            pon(todo, k, v)
    filas = [f[1:] for f in sorted(filas, key=lambda f: -f[0])]; total = None
    if len([1 for y in plan if not str(y.get(K["campo"])).startswith(("mejoras.", "comprador."))]) > 1 and not malo:
        z = motor.valua(todo)["valores"]
        if z:
            usado.append(z["como_esta"]); total = motor.dinero(z["como_esta"] / q, IDIOMA)
    return filas, total, malo, usado


def escalera(c, r, t):
    """Tres valores y lo que hay entre uno y otro, con una línea en el precio. Va en HTML para que en el teléfono el nombre quede arriba de su barra."""
    v, k = r["valores"], r["condiciones"]; precio = k["piden"] if k else None; q = motor.UNIDADES[c.get("unidad") or "millones"]; F = []; x = v["como_esta"]
    nombre = lambda clave: next(y["nombre"] for y in t["escalera"] if y["clave"] == clave)
    F.append(("total", nombre("como_esta"), [("hoy", 0, x)], x))
    for m in v["mejoras"]:
        if m["suma"]:
            F.append(("parte", next(y["nombre"] for y in t["escalera"] if y.get("lugar") == m["lugar"]), [("mejora" if m["suma"] > 0 else "resta", x, x + m["suma"])], m["suma"])); x += m["suma"]
    mejor, hoy = v["mejor_operada"], v["como_esta"]; base = [("hoy", 0, min(hoy, mejor))] + ([("mejora", hoy, mejor)] if mejor > hoy else [])
    if len(F) > 1:
        F.append(("total", nombre("mejor_operada"), base, mejor))
    if v["sinergias"]:
        F.append(("parte", nombre("unir"), [("unir" if v["sinergias"] > 0 else "resta", mejor, mejor + v["sinergias"])], v["sinergias"]))
        F.append(("total", nombre("precio_maximo"), base + [("unir", mejor, v["precio_maximo"])] if v["sinergias"] > 0 else [("hoy", 0, v["precio_maximo"])], v["precio_maximo"]))
    tope = max([abs(y) for f in F for _, a, b in f[2] for y in (a, b)] + [precio or 0, 1e-9]) * 1.001; p = lambda y: 100 * max(0, y) / tope
    linea = '<i class="linea" style="left:%.2f%%"></i>' % p(precio) if precio else ""; s = ""
    if precio:
        z = p(precio); s = '<div class="r"><span></span><div class="via p"><b style="%s">%s</b></div><span></span></div>' % ("right:0" if z > 88 else "left:%.2f%%;transform:translateX(-50%%)" % z, e(t["letrero"] or M["linea"][c.get("para") or "comprar"].format(redondo(corto(precio, q, r["grano"])))))
    for tipo, n, partes, cifra in F:
        s += '<div class="r %s"><span>%s</span><div class="via">%s%s</div><span class="v">%s</span></div>' % (tipo, e(n), "".join('<i class="%s" style="left:%.2f%%;width:%.2f%%"></i>' % (k2, p(min(a, b)), max(abs(p(b) - p(a)), 0.3)) for k2, a, b in partes), linea,
                                                                                                          e(("" if tipo == "total" and cifra >= 0 else "−" if cifra < 0 else "+") + corto(abs(cifra), q, r["grano"])))
    return '<div class="escalera">%s</div>' % s


def corto(x, q, g):
    """La cifra de la gráfica, en millones."""
    y = x / q; d = 0 if abs(y) >= 100 or (g / q) >= 1 else 1 if (g / q) >= 0.09 else 2
    return "$" + format(motor.redondea(y, d), ",.%df" % d)


redondo = lambda s: re.sub(r"\.0+$", "", s)


renglones = lambda f: "".join('<tr%s><td>%s</td><td>%s</td></tr>' % (' class="queda"' if u else "", e(a), e(b)) for a, b, u in f)


def numeros(x):
    if isinstance(x, dict):
        return [n for v in x.values() for n in numeros(v)]
    if isinstance(x, list):
        return [n for v in x for n in numeros(v)]
    if isinstance(x, str):
        return [float(m.replace(",", "")) for m in re.findall(r"\d[\d,]*(?:\.\d+)?", x)]
    return [abs(x)] if motor.es_numero(x) else []


def sueltas(n, conocidos):
    """Los montos escritos en los textos que no están en el caso ni en la cuenta: casi siempre son un error de copiado."""
    t = " ".join([str(n.get(K["negocio"]))] + [str(x) for k in ("condiciones", "riesgos") for x in n.get(K[k]) or []]); r = []
    for m in re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", t):
        v = float(m.replace(",", "")); paso = 0.5 if "." not in m else 0.5 * 10 ** -len(m.split(".")[1])
        if v and not any(abs(v - c) <= paso * 1.02 for c in conocidos) and "$" + m not in r:
            r.append("$" + m)
    return r


def pagina(titulo, cuerpo):
    return '<!doctype html>\n<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>%s</title><style>%s</style></head><body>%s<script>%s</script></body></html>\n' % (LANG, e(titulo), re.sub(r"(?<!max-width:)(?<![\d.])(\d+(?:\.\d+)?)px", r"calc(var(--k)*\1px)", CSS), cuerpo, CABE)


def arma(ruta_caso, ruta_nota):
    c, n = lee(ruta_caso), limpia(lee(ruta_nota)); base = os.path.dirname(os.path.abspath(ruta_nota)); para = c.get("para") or "comprar"
    r = motor.valua(c); d = copy.deepcopy(c)
    for y in ((r.get("valores") or {}).get("mejoras") or []) if not r["errores"] else []:      # lo que ya venía en el plan no suma: no se cuenta entre las mejoras que hay que lograr
        if y["suma"] == 0:
            d["mejoras"][y["lugar"]]["activa"] = False
    r = motor.valua(d); t = motor.textos(d, r, IDIOMA)
    if r["errores"]:
        raise SystemExit(M["corrige_caso"] + "\n- " + "\n- ".join(y["texto"] for y in t["errores"]))
    malo = revisa(n); filas, total, m2, usado = contra_el_plan(c, r, n.get(K["plan"]) or [])
    if malo + m2:
        raise SystemExit(M["corrige"] + "\n- " + "\n- ".join(malo + m2))
    q = motor.UNIDADES[c.get("unidad") or "millones"]; E, fu = c.get("efectivo") or {}, c.get("fuentes") or {}; nombre = motor.escrito((c.get("empresa") or {}).get("nombre")) or M["empresa"]; precio = (c.get("precio") or {}).get("monto")
    mes = fecha(c.get("fecha")); titulo = M["titulo"][para if precio else "sin"].format(empresa=nombre, precio=motor.dinero(precio / q, IDIOMA) if precio else "")
    cab = '<header><span>%s</span><span>%s</span></header>' % (e(M["marca"]), e(nombre + (", " + mes if mes else "")))
    resp = t["respuesta"]; hoja = [cab, "<h1>%s</h1>" % e(titulo), '<div class="postura"><h2>%s</h2><p class="grande">%s</p>%s</div>' % (e(M["respuesta"]), e(resp[0]), "<p>%s</p>" % e(" ".join(resp[1:])) if resp[1:] else ""),
                                   seccion(M["negocio"], "<p>%s</p>" % e(punto(n[K["negocio"]]))), seccion(M["escalera"], escalera(c, r, t))]
    cabeza = "<tr>%s</tr>" % "".join("<th>%s</th>" % e(x) for x in M["plan_cab"]); tr = lambda f: "<tr><td>%s</td>%s<td>%s</td></tr>" % (e(f[0]), "".join('<td data-n="%s">%s</td>' % (e(M["plan_cab"][i]), e(f[i])) for i in (1, 2, 3)), e(f[4]))
    plan = '<table class="plan">%s%s%s</table>' % (cabeza, "".join(map(tr, filas[:EN_LA_PRIMERA])), '<tr class="queda"><td colspan="3">%s</td><td>%s</td><td></td></tr>' % (e(M["plan_todo"]), e(total)) if total else "") if filas else ""
    cifra = lambda x: ("−" if x < 0 else "") + "$" + format(motor.redondea(abs(x) / q, 2), ",.2f").rstrip("0").rstrip(".")          # siempre en millones, sin importar en qué unidad venga el caso
    pruebas = "<table>%s</table>" % renglones([(p["pregunta"], cifra(next(y["cambia"] for y in r["pruebas"] if y["clave"] == p["clave"])), 0) for p in t["pruebas"][:3]]) if t["pruebas"] else ""
    rec = t["recibe"]; recibe = "<table>%s</table>" % renglones([(x["nombre"], cifra(y["monto"]), 0) for x, y in zip(rec["renglones"], r["recibe"]["renglones"])] + [(rec["total"]["nombre"], cifra(r["recibe"]["total"]), 1)]) + ("<p class=\"nota\">%s</p>" % e(M["recibe_falta"].format(", ".join(rec["falta"][:-1]) + M["y"][len(rec["falta"]) > 2] + rec["falta"][-1] if len(rec["falta"]) > 1 else rec["falta"][0])) if rec["falta"] and para == "vender" else "") if rec else ""
    soc = "<table>%s</table>" % renglones([(x["nombre"], x["cifra"] if x["clave"].startswith("pct") else cifra(r["socio"][x["clave"]]), 0) for x in t["socio"]]) if t["socio"] and para == "socio" else ""
    der = seccion(M["socio"], soc) if soc else seccion(M["recibe"], recibe)
    hoja += [seccion(M["plan"], plan), '<div class="dos_col"><div>%s</div><div>%s</div></div>' % (seccion(M["pruebas"], pruebas), der)]
    falta = [x if isinstance(x, str) else " ".join(str(y) for y in x.values()) for x in c.get("falta") or []]
    izq = seccion(M["condiciones"][para], lista(n[K["condiciones"]])) + (seccion(M["riesgos"], lista(n[K["riesgos"]])) if n.get(K["riesgos"]) else "")
    hoja.append('<div class="dos_col"><div>%s</div><div>%s</div></div>' % (izq, seccion(M["falta"], lista(falta[:EN_LA_PRIMERA]) if falta else "<p>%s</p>" % e(M["nada_falta"]))))
    hoja.append("<footer>%s %s</footer>" % (e(M["pie"]), e(M["privada"][para])))
    # atrás
    aj = [x for x in E.get("ajustes") or [] if x.get("suma")]; eb = ""
    if E.get("ebitda") is None:
        eb = "<table>%s</table>" % renglones([(campo("efectivo.utilidad_operacion"), decir(c, "x", E["utilidad_operacion"]), 0), (campo("efectivo.depreciacion"), "+" + decir(c, "x", E["depreciacion"]), 0)]
                                              + [(x["que"], ("−" if x["suma"] < 0 else "+") + decir(c, "x", abs(x["suma"])), 0) for x in aj] + [(M["ebitda_total"], decir(c, "x", r["ebitda"]["monto"]), 1)])
    F = ""
    for k, x in fu.items():
        v, m = dato(c, k), re.match(r"(mejoras\.\d+)\.(deja_al_ano|libera_de_una_vez|cuesta)$", k); aj1 = k.startswith("efectivo.ajustes.") and isinstance(v, dict)
        if vacio(x) or not (m or aj1 or k in motor.FRASES[IDIOMA]["campos"]) or v is None or isinstance(v, (str, bool)):      # los textos y los sí o no no llevan renglón: ya se leen en la primera hoja
            continue
        n1 = motor.nombra(c, int(m[1][8:]) - 1, IDIOMA) + (M["cuesta"] if m[2] == "cuesta" else "") if m else v.get("que") if aj1 else campo(k)
        n2 = decir(c, "x", v.get("suma") or 0).replace("-", "−") if aj1 else decir(c, "x", sum(y.get("suma") or 0 for y in v)).replace("-", "−") if k == "efectivo.ajustes" and v else "" if isinstance(v, (dict, list)) else decir(c, k, v)
        F += "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(n1), e(n2), e(x))
    s = [x for x in t["supuestos"] if x["clave"] != "tasa_pct"]; av = [x["texto"] for x, y in zip(t["avisos"], r["avisos"]) if y["clave"] not in NO_VAN]
    sup = lambda tipo: [x["texto"] + (" " + x["cambia"] if x.get("cambia") else "") for x in s if x["tipo"] == tipo]
    atras = [cab, '<h1 class="chico">%s</h1>' % e(M["atras"]), seccion(M["plan_resto"], '<table class="plan">%s%s</table>' % (cabeza, "".join(map(tr, filas[EN_LA_PRIMERA:]))) if filas[EN_LA_PRIMERA:] else ""), seccion(M["no_cuadra"], lista(n[K["no_cuadra"]]) if n.get(K["no_cuadra"]) else ""), seccion(M["ordenes"], lista(n[K["ordenes"]]) if n.get(K["ordenes"]) else ""), seccion(M["ebitda"], eb),
             seccion(M["fuentes"], '<table class="origen">%s</table>' % F if F else ""), seccion(M["falta_mas"], lista(falta[EN_LA_PRIMERA:]) if falta[EN_LA_PRIMERA:] else ""), seccion(M["tasa"], "<p>%s %s</p>" % (e(t["tasa"]["resumen"]), e(t["tasa"]["rango"]))),
             seccion(M["supuestos"], lista(sup("falta")) if sup("falta") else ""), seccion(M["avisos"], lista(av) if av else ""), seccion(M["reglas"], lista(sup("regla")) if sup("regla") else "")]
    P = n[K["preguntas"]]
    buscar = [cab, '<h1 class="chico">%s</h1>' % e(M["buscar"]), '<table class="buscar"><tr>%s</tr>%s</table>' % ("".join("<th>%s</th>" % e(x) for x in M["buscar_cab"]),
              "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(x[K["pregunta"]]), e(punto(x[K["confianza"]])), e(punto(x[K["delata"]]))) for x in P)), "<footer>%s</footer>" % e(M["buscar_pie"][para])]
    a, b = os.path.join(base, M["sale"]), os.path.join(base, M["sale_preguntas"])
    with open(a, "w", encoding="utf-8") as f:
        f.write(pagina(titulo, "".join('<article class="hoja%s">%s</article>' % (" larga" if x is atras else "", "".join(x)) for x in (hoja, atras, buscar))))
    tp = M["preguntas"][para].format(empresa=nombre)
    with open(b, "w", encoding="utf-8") as f:
        f.write(pagina(tp, '<article class="hoja"><h1>%s</h1><ol>%s</ol></article>' % (e(tp), "".join("<li><p>%s</p><p class=\"papel\">%s</p></li>" % (e(x[K["pregunta"]]), e(punto(M["papel"].format(x[K["papel"]])))) for x in P))))
    print(M["lista"].format(a + ", " + b))
    u = sueltas(n, usado + numeros(c) + numeros(r) + [abs(x) for x in usado] + [x / q for x in numeros(r) + numeros(c) + [abs(y) for y in usado]]); sin = [k for k in CON_FUENTE if dato(c, k) not in (None, [], 0) and k not in fu]
    for x in ([M["sueltas"].format(", ".join(u))] if u else []) + ([M["sin_fuente"].format(", ".join(sin))] if sin else []) + [M["aviso"].format(x) for x in t["avisos"] and [y["texto"] for y in t["avisos"]]]:
        print(x)


# La primera hoja tiene que caber en una página: si se pasa, baja la letra poco a poco.
CABE = "(()=>{const h=document.querySelector('.hoja'),f=()=>{let k=1;h.style.setProperty('--k',k);while(innerWidth>700&&h.scrollHeight>1057&&k>.82){k-=.01;h.style.setProperty('--k',k)}};f();addEventListener('resize',f)})()"
CSS = """@page{size:letter;margin:0}*{box-sizing:border-box}html{--k:1;-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#e6ebf2}body{margin:0}
.hoja{font:400 12.8px/1.38 Archivo,'Segoe UI','Helvetica Neue',Arial,sans-serif;color:#273856;width:8.5in;max-width:100%;min-height:11in;margin:24px auto;padding:.4in .6in .32in;background:#fff;display:flex;flex-direction:column;gap:12px;box-shadow:0 8px 30px rgb(12 35 71/.12)}
header,footer{display:flex;justify-content:space-between;gap:16px;font-size:11.8px;color:#4b5a6c}footer{display:block;margin-top:auto;padding-top:7px;border-top:1px solid #d5dce5}
h1,h2,p,ul,ol{margin:0}h1{font:400 25px/1.13 Georgia,'Times New Roman',serif;letter-spacing:-.02em;color:#0d1626}h1.chico{font-size:23px}
h2{font-size:12.4px;line-height:1.3;font-weight:700;color:#0f4d92;margin-bottom:3px}p,li,td{text-wrap-style:pretty}
.postura{background:#f7f2e7;padding:11px 17px 12px}.postura h2{color:#7c6124}.grande{font:400 17.4px/1.3 Georgia,'Times New Roman',serif;color:#0d1626}.grande+p{margin-top:5px}
.dos_col{display:grid;grid-template-columns:1fr 1fr;gap:28px}.dos_col>div{display:flex;flex-direction:column;gap:10px;min-width:0}ul{padding-left:15px}li{margin-bottom:3px}li::marker{color:#b3924a}
table{border-collapse:collapse;width:100%;font-size:12px}td,th{padding:3.4px 0;border-bottom:1px solid #e3e8ef;text-align:right;vertical-align:top;font-variant-numeric:tabular-nums;white-space:nowrap}
th{font-weight:600;color:#4b5a6c;white-space:normal;vertical-align:bottom;line-height:1.25}td+td,th+th{padding-left:12px}td:first-child,th:first-child{text-align:left;white-space:normal}
.plan td:last-child,.plan th:last-child{text-align:left;width:46%;padding-left:20px}.plan td:last-child{white-space:normal;font-size:11.4px;line-height:1.34;color:#4b5a6c}.nota{font-size:11.2px;line-height:1.34;color:#4b5a6c;margin-top:4px}
.queda td{font-weight:700;color:#0d1626;border-bottom:0;border-top:1.5px solid #0c2347}
.origen td{text-align:left}.origen td:nth-child(2){text-align:right;padding-right:14px}.origen td:nth-child(3){width:52%;white-space:normal;color:#4b5a6c;overflow-wrap:anywhere}
.buscar td,.buscar th{text-align:left;white-space:normal;padding-top:7px;padding-bottom:7px}.buscar td:first-child{width:42%;color:#0d1626}.buscar td+td,.buscar th+th{padding-left:18px}
ol{padding-left:24px}ol li{margin-bottom:13px;font-size:14.4px;color:#0d1626;break-inside:avoid}.papel{font-size:12.6px;color:#4b5a6c;margin-top:2px}
.escalera{font-size:12.3px}.r{display:grid;grid-template-columns:270px 1fr 58px;column-gap:14px;align-items:center;min-height:23px}.via{position:relative;align-self:stretch;min-height:23px}.via i{position:absolute;top:4px;height:15px}.via.p{min-height:17px}.r:has(.p){min-height:17px}.via.p b{position:absolute;top:0;white-space:nowrap;color:#7c6124}
.hoy{background:#1f6fc4}.mejora{background:#a3c7ec}.unir{background:#0c2347}.resta{background:#8f9bad}.via .linea{top:0;height:100%;width:0;border-left:1.6px dashed #b3924a}.v{text-align:right;font-variant-numeric:tabular-nums}.parte>span:first-child{padding-left:12px}.total{font-weight:700;color:#0d1626}
@media(max-width:700px){.hoja{font-size:15.5px;padding:22px 18px;margin:0 auto 12px;min-height:0;gap:18px}.dos_col{grid-template-columns:minmax(0,1fr);gap:18px}table,.plan td:last-child{font-size:14.2px}.nota{font-size:13px}h2{font-size:14px}.escalera{font-size:14.4px}.r{grid-template-columns:1fr auto;row-gap:0}.r>.via{grid-row:2;grid-column:1/-1;min-height:22px}.r>.via i{top:3px}.r>.via .linea{top:0}.r .v{grid-column:2;grid-row:1}
.plan,.plan tbody,.buscar,.buscar tbody,.buscar tr,.buscar td,.origen,.origen tbody{display:block}.plan tr:first-child,.buscar tr:first-child{display:none}.plan tr{display:grid;grid-template-columns:repeat(3,auto);justify-content:space-between;column-gap:12px;padding:8px 0;border-bottom:1px solid #e3e8ef}.plan td{border:0;padding:0;text-align:left}.plan td:first-child,.plan td:last-child{grid-column:1/-1;width:auto;padding:2px 0}.plan td:first-child{font-weight:700;color:#0d1626}.plan td[data-n]::before{content:attr(data-n);display:block;font-size:12.4px;color:#4b5a6c}.plan .queda td:first-child{grid-column:1/3}.plan .queda td:last-child{display:none}
.origen tr{display:grid;grid-template-columns:1fr auto;padding:7px 0;border-bottom:1px solid #e3e8ef}.origen td{border:0;padding:0}.origen td:nth-child(2){padding:0 0 0 12px}.origen td:nth-child(3){grid-column:1/-1;width:auto;padding:0}.buscar td{border:0;padding:3px 0!important;width:auto!important}.buscar tr{border-bottom:1px solid #e3e8ef;padding:8px 0}}
@media print{html{background:#fff}.hoja{margin:0;box-shadow:none;break-after:page;width:auto;min-height:10.98in;-webkit-box-decoration-break:clone;box-decoration-break:clone}.hoja.larga{display:block;min-height:0}.larga>*+*{margin-top:12px}.hoja:last-of-type{break-after:auto}tr{break-inside:avoid}}"""

if __name__ == "__main__":   # Windows writes files in another encoding unless told otherwise
    import sys as _sys; [_x.reconfigure(encoding="utf-8") for _x in (_sys.stdout, _sys.stderr) if hasattr(_x, "reconfigure")]
if __name__ == "__main__":
    motor.escribe_en_utf8()
    if len(sys.argv) != 3 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    arma(sys.argv[1], sys.argv[2])
