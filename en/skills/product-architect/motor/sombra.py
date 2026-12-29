"""Un día que el banco ya resolvió, corrido otra vez en el sistema nuevo. Compara las dos decisiones, solicitud por solicitud."""
import csv, io, math, random, re, unicodedata
import prestamo as p

NOMBRES = dict(extra="pagos_extra extra_payments", folio="folio solicitud id_solicitud application_id application id expediente", hora="hora hour fecha_hora fecha timestamp datetime date time created_at", monto_app="monto_app importe_app pago_app monto_nuevo importe_nuevo app_amount new_amount", monto="monto importe amount monto_banco monto_actual bank_amount current_amount monto_solicitado loan_amount",
               banco="banco decision_banco decision_actual decision_agente decision_persona decision_humano bank_decision current_decision agent_decision actual hoy current decision_banco bank baseline humano", app="app decision_app decision_nueva app_decision new_decision nueva nuevo new sistema_nuevo sombra shadow model", sin="sin_respuesta no_contesto no_answer conexion_caida falla timeout unanswered", despues="despues resultado outcome fraude fraud resulto known_outcome")
AJENAS = set("monto importe amount hora hour time fecha date folio id".split())      # una columna monto_app no es la decisión de la app
SI = "pagar pagada pagado paga paid pay aprobada aprobado aprueba approved approve si yes 1 true autorizada autorizado ok accept accepted".split(); NO = "no_pagar negar deny rechazada rechazado rechaza rejected reject declined denied no 0 false negada negado".split()
ESPERA = "ajustador persona analista agente person agent espera en_espera pendiente pending waiting revision en_revision review manual referred".split(); FRAUDE = "fraude fraud fraudulenta fraudulento suplantacion si yes 1 true".split()
LIMITE = 200_000
_llano = lambda s: re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()).strip("_")


def _tabla(ruta):
    """Los renglones y con qué se separan las celdas, si es de texto."""
    b = open(ruta, "rb").read(); lleno = lambda f: [r for r in f if any(str(v).strip() for v in r)]
    if b[:2] == b"PK":
        try: import openpyxl
        except ImportError: raise ValueError("SIN_OPENPYXL")
        try: w = openpyxl.load_workbook(io.BytesIO(b), data_only=True, read_only=True); h = [lleno([["" if v is None else v for v in r] for r in h.iter_rows(values_only=True)]) for h in w.worksheets]
        except Exception: raise ValueError("NO_TABLA")
        return max(h, key=len) if h else [], ""
    if b[:4] in (b"\xd0\xcf\x11\xe0", b"%PDF") or b.lstrip()[:1] == b"<": raise ValueError("NO_TABLA")
    for cod in ("utf-16",) if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252", "latin-1"):
        try: t = b.decode(cod); break
        except UnicodeDecodeError: continue
    else: raise ValueError("NO_TABLA")
    if "\0" in t: raise ValueError("NO_TABLA")
    cab = t.split("\n")[:5]; sep = max(",;\t|", key=lambda s: sum(x.count(s) for x in cab)); return lleno(csv.reader(io.StringIO(t), delimiter=sep)), sep


def _columnas(cab, mapa=None):
    ll = [_llano(c) for c in cab]; usa = {}
    for k, v in (mapa or {}).items():
        if v not in cab: raise ValueError("COLUMNA:" + str(v))
        usa[k] = cab.index(v)
    for exacto in (True, False):
        for k, n in NOMBRES.items():
            if k in usa: continue
            j = next((i for a in n.split() for i, c in enumerate(ll) if i not in usa.values() and not (k in ("banco", "app") and set(c.split("_")) & AJENAS) and (c == a if exacto else a in c.split("_") or len(a) > 4 and a in c)), None)
            if j is not None: usa[k] = j
    otras = [i for i, c in enumerate(ll) if i not in usa.values() and "decision" in c.split("_")]
    if ("app" in usa) != ("banco" in usa) and len(otras) == 1: usa["banco" if "app" in usa else "app"] = otras[0]      # decision_agente contra decision_app
    return usa


def _dice(v):
    x = _llano(v); return "aprobada" if x in SI else "rechazada" if x in NO else "espera" if x in ESPERA else None


def _hora(v):
    if hasattr(v, "hour"): return v.hour + v.minute / 60
    m = re.search(r"(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?\s*([ap])?\.?\s*m?", str(v), re.I)
    if not m: return None
    h = int(m[1]) % 12 + (12 if (m[3] or "").lower() == "p" else 0) if m[3] else int(m[1]); return h + int(m[2]) / 60 if h < 24 else None


SIN_CIFRA = ("nan", "na", "n_a", "nd", "n_d", "sd", "s_d", "none", "null")
_CIFRA = re.compile(r"([+-]?)\s*(?:(?:mx|us|ca|r|m\.?\s?n|(?!m(?!x)|bil|bln|bll|tri|trn|tho|thd|ct[sv]|pct)[a-z]{3}|pesos)\.?\s*)?[$€£]?\s*([+-]?)\s*([0-9]{1,3}(?:([ '’])[0-9]{3})(?:\4[0-9]{3})*(?:[.,][0-9]*)?|[0-9.,]*[0-9][0-9.,]*)\s*[$€£]?\s*(?:(?!m(?!x)|bil|bln|bll|tri|trn|tho|thd|ct[sv]|pct)[a-z]{3}\.?|pesos(?: mexicanos)?|dlls\.?|d[oó]lares|dollars|m\.?\s?n\.?)?", re.I)


def _cifra(v):
    """Lo escrito sin moneda ni espacios, o None si no es una cifra: «N/D», «5e2», «12 mil», «2 bil», «50 cts»."""
    m = _CIFRA.fullmatch(unicodedata.normalize("NFKC", str(v)).replace("−", "-").strip()); return ("-" if "-" in m[1] + m[2] else "") + re.sub(r"[ '’]", "", m[3]) if m else None


def _signo(t):
    """Con qué signo separa los decimales. None si no lo dice: 1,234 son miles y 2.400 es decimal, salvo que otra celda de la columna diga lo contrario."""
    c, q = t.count(","), t.count(".")
    if c and q: return max(",.", key=t.rfind)
    if c > 1 or q > 1: return "." if c else ","
    if not c and not q: return None
    a, b = re.split("[,.]", t.lstrip("-")); return None if len(b) == 3 and re.fullmatch("[1-9][0-9]{0,2}", a) else "," if c else "."


def _numero(v, decimal="."):
    """1,250.50 y 1.250,50 son 1250.5; 512,30 es 512.3. Lo que no se puede leer regresa None, nunca cero. fuente/app.src.js lleva la misma cuenta en numero()."""
    if isinstance(v, (int, float)): return float(v)
    t = _cifra(v)
    if t is None: return None
    d = _signo(t) or decimal; miles = "." if d == "," else ","; a, _, b = t.lstrip("-").partition(d)
    if re.search("[,.]", b) or miles in a and not re.fullmatch(r"[0-9]{1,3}(?:[,.][0-9]{3})+", a): return None
    x = float(t.replace(miles, "").replace(d, ".")); return x if math.isfinite(x) else None


def _columna(celdas):
    """El signo decimal de una columna y lo que hay que avisar: que se leyó con coma decimal, o que sus puntos podrían ser de miles. Si 68,000 se leyó 68, el aviso es ese."""
    t = [z for z in (_cifra(v) for v in celdas if isinstance(v, str)) if z and _numero(z) is not None]; d = "," if {_signo(z) for z in t} - {None} == {","} else "."
    usa = sorted((z for z in t if (_signo(z) or d) == "," and ("," in z or z.count(".") == 1)), key=lambda z: ("," not in z, _signo(z) is not None)); punto = [z for z in t if "." in z]
    if usa: z = usa[0]; return d, dict(lee=z, como=f'{_numero(z, d):,.{len(z.partition(",")[2])}f}')
    return d, dict(lee=punto[0], miles=punto[0].replace(".", ",")) if d == "." and punto and not any(map(_signo, punto)) else None


def leer(ruta, mapa=None):
    f, sep = _tabla(ruta)
    if len(f) < 2: raise ValueError("VACIO")
    if len(f) > LIMITE: raise ValueError("GRANDE")
    t = next((i for i, x in enumerate(f[:8]) if {"banco", "app"} <= set(_columnas([str(z).strip() for z in x]))), 0) if not mapa else next((i for i, x in enumerate(f[:8]) if set(mapa.values()) <= {str(z).strip() for z in x}), 0); f = f[t:]; cab = [str(x).strip() for x in f[0]]; u = _columnas(cab, mapa); faltan = [k for k in ("banco", "app") if k not in u]
    if faltan: raise ValueError("FALTAN:" + ",".join(faltan) + "|" + ", ".join(cab))
    if sep == "," and (r := next((r for r in f[1:] if any(z.strip() for z in r[len(cab):])), None)): raise ValueError("COMAS:" + ",".join(r).replace("|", "/")[:60])      # 512,30 sin comillas se parte en dos celdas y recorre las demás
    d = lambda r, k: r[u[k]] if k in u and u[k] < len(r) else ""; R = []; raros = 0
    signo, lecturas = {}, []
    for k in ("monto", "monto_app"):
        if k in u: signo[k], z = _columna([d(r, k) for r in f[1:]]); lecturas += [dict(z, columna=cab[u[k]])] if z else []
    def cifra(r, k):
        """Una celda vacía, con «N/D» o con «$-» no trae monto. Una que no se puede leer detiene el archivo."""
        v = d(r, k)
        if isinstance(v, str) and (not re.search(r"\w", v) or _llano(v) in SIN_CIFRA): return None
        if (x := _numero(v, signo[k])) is None: raise ValueError("CIFRA:" + " ".join(str(v).replace("|", "/").split())[:40] + "|" + cab[u[k]])
        return x
    for i, r in enumerate(f[1:]):
        b, a = _dice(d(r, "banco")), _dice(d(r, "app"))
        if not b or not a: raros += 1; continue
        z = str(d(r, "sin")).strip(); z = "" if _llano(z) in ("", "no", "ninguna", "none", "0", "false", "na", "nan") else z
        extra = _numero(d(r, "extra") or 0)
        if extra is None or not extra.is_integer() or not 0 <= extra <= 1 or extra and a != "aprobada":
            raros += 1
            continue
        R.append(dict(extra=int(extra), folio=str(d(r, "folio") or i + 2), hora=_hora(d(r, "hora")), monto=cifra(r, "monto") if "monto" in u else None, monto_app=cifra(r, "monto_app") if "monto_app" in u else None, banco=b, app=a, sin=z, fraude=_llano(d(r, "despues")) in FRAUDE if "despues" in u else None))
    if not R: raise ValueError("SIN_DECISION")
    return dict(filas=R, raros=raros, lecturas=lecturas, columnas=cab, mapa={k: cab[i] for k, i in u.items()})


def _perfil(con):
    """Las operaciones que el proceso actual aprobó, minuto por minuto y en un solo texto. Si el archivo redondea la hora, cuenta en tramos de ese tamaño: no entraron todas a las 13:00 en punto."""
    m = [min(1439, int(x["hora"] * 60 + 1e-6)) for x in con if x["banco"] == "aprobada"]; paso = next((z for z in (60, 30, 20, 15, 10, 5) if sum(k % z == 0 for k in m) > .6 * len(m)), 1); c = [0] * (1440 // paso)
    for k in m: c[k // paso] += 1
    return " ".join(map(str, c)) if m else None


def compara(filas, monto=None, firmadas=(), ejemplo=False):
    """Compara las dos decisiones en los dos sentidos. Malas: lo que la app aprobó contra la decisión actual o sin que una conexión contestara, lo que pagó de más y lo que pagó dos veces. De menos: lo que rechazó y el proceso actual aprobó, y lo que pagó de menos. Un monto cuenta como distinto si se separa más de 1%; los que se separan menos, aunque sea un centavo, van aparte en monto_menor. Las que alguien del negocio ya explicó y firmó no cuentan."""
    filas = [dict(z) for z in filas]; fi, vistos = {str(z) for z in firmadas}, set(); n = len(filas); si = lambda x: x["app"] == "aprobada"; m = lambda x: x["monto"] or monto or 0
    for x in filas: x["repite"] = si(x) and x["folio"] in vistos; vistos |= {x["folio"]} if si(x) else set()
    cu = lambda f: [x for x in filas if f(x)]; libre = lambda x: str(x["folio"]) not in fi; pasado = lambda x: si(x) and x.get("monto_app") is not None and x["monto"] is not None and x["monto_app"] > max(x["monto"] * 1.01, x["monto"] * .99) and libre(x); corto = lambda x: si(x) and x["banco"] == "aprobada" and x.get("monto_app") is not None and x["monto"] is not None and x["monto_app"] < min(x["monto"] * .99, x["monto"] * 1.01) and libre(x)
    menor = lambda x: si(x) and x["banco"] == "aprobada" and x.get("monto_app") is not None and x["monto"] is not None and abs(x["monto_app"] - x["monto"]) >= .005 and libre(x) and not pasado(x) and not corto(x); menores = cu(menor)
    salio = lambda x: si(x) and (x["sin"] or x["banco"] != "aprobada") and libre(x); mal = lambda x: bool(salio(x) or pasado(x) or x["repite"] and libre(x)); niega = lambda x: x["banco"] == "aprobada" and x["app"] == "rechazada" and libre(x); menos = cu(lambda x: niega(x) or corto(x))
    horas = [[0, 0, 0] for _ in range(48)]; con = [x for x in filas if x["hora"] is not None]
    for x in con: horas[min(47, int(x["hora"] * 2))][2 if mal(x) else 0 if x["banco"] == "aprobada" else 1] += 1
    por = {}; sabe = any(x["fraude"] is not None for x in filas)
    for x in filas:
        if mal(x): q = por.setdefault(x["sin"], dict(casos=0, monto=0.0, de_mas=0, fraudes=0)); q["casos"] += 1; q["monto"] += m(x); q["de_mas"] += x["banco"] != "aprobada"; q["fraudes"] += bool(x["fraude"])
    # Los reenvíos en la misma fila son órdenes adicionales, no solicitudes.
    extras = cu(lambda x: x.get("extra") and libre(x))
    limite = n if ejemplo else 200
    de_mas = cu(lambda x: si(x) and x["banco"] != "aprobada" and libre(x)); malas = len(cu(mal)); salieron = cu(salio); return dict(
                monto_menor=len(menores), dinero_menor=round(sum(abs(x["monto_app"] - x["monto"]) for x in menores), 2), menores=menores[:200], perfil=_perfil(con),
                sin_monto=len(cu(lambda x: not x["monto"] and (mal(x) or x.get("extra") and libre(x)))), promedio=monto or 0,      # estas entran a «dinero» con el monto promedio
                extras=len(extras), dinero_extra=round(sum(map(m, extras)), 2),
                pagos_app=len(cu(si)) + len(extras),
                dinero_improcedente=sum(map(m, de_mas)), solicitudes=n, aprueba_banco=len(cu(lambda x: x["banco"] == "aprobada")), aprueba_app=len(cu(si)), de_mas=len(de_mas), de_menos=len(cu(niega)), monto_de_menos=len(cu(corto)), dinero_de_menos=round(sum(x["monto"] - x["monto_app"] for x in filas if corto(x)), 2), sin_respuesta=len(cu(lambda x: si(x) and x["sin"] and libre(x))), repetidas=len(cu(lambda x: x["repite"] and libre(x))), firmadas=len({str(x["folio"]) for x in filas} & fi), salieron=len(salieron), monto_de_mas=len(cu(pasado)), dinero_de_mas=round(sum(x["monto_app"] - x["monto"] for x in filas if pasado(x)), 2), dinero=sum(m(x) for x in filas if mal(x)), dinero_salio=sum(map(m, salieron)), malas=malas, fraudes=sum(bool(x["fraude"]) for x in de_mas) if sabe else None,
                en_espera=len(cu(lambda x: x["app"] == "espera")), coinciden=n - len(de_mas) - len(menos), por=por, horas=horas if con else None, pico=max(range(48), key=lambda k: horas[k][2]) if con and malas else None, tope95=techo(malas, n), lista=cu(mal)[:limite], dobles=extras[:limite], esp=cu(lambda x: x["app"] == "espera")[:limite], menos=[dict(x) for x in menos[:200]], menos_folios=[x["folio"] for x in menos])


def techo(k, n, conf=.95):
    """Con k diferencias en n casos, la tasa real no pasa de esto con 95% de confianza (Poisson exacto)."""
    a, b = float(k), k + 10 * math.sqrt(k + 1) + 10
    for _ in range(80):
        m = (a + b) / 2; t = s = math.exp(-m)
        for i in range(1, k + 1): t *= m / i; s += t
        a, b = (m, b) if s > 1 - conf else (a, m)
    return min(1, b / n)


def revision(sembrados, hallados, reales):
    """Cuántos errores reales quedan, si el revisor encuentra los reales con la misma puntería que los que se sembraron a propósito."""
    if not 0 < sembrados or not 0 <= hallados <= sembrados or reales < 0: raise ValueError("REVISION")
    if not hallados: return dict(punteria=0.0, quedan=None, sembrados_sin_ver=sembrados)
    q = hallados / sembrados; return dict(punteria=q, quedan=reales / q - reales, sembrados_sin_ver=sembrados - hallados)


# ---------- El martes del ejemplo ----------
def martes(solicitudes=2_000, semilla=7, caida=(13.0, 13.75), arreglada=False, conexiones=p.CONEXIONES, c=p.CASO):
    """Un martes inventado que el banco ya resolvió. El buró no contesta 45 minutos y, el resto del día, cada conexión se tarda de vez en cuando."""
    a = random.Random(semilla); R = []; forma = p.llegan
    for h in sorted(a.choices(range(288), [forma(i / 12 + 1 / 24) for i in range(288)], k=solicitudes)):
        h = h / 12 + a.random() / 12; motivo = None; u = a.random(); acum = 0
        for x in conexiones:
            acum += x["rechaza"]
            if u < acum: motivo = x["id"]; break
        if motivo is None and u > acum + c["aprueba"]: motivo = "ingreso"
        cae = [x["id"] for x in conexiones if x["id"] != "spei" and (a.random() < (.005 if x["id"] == "buro" else x["falla"]) or (x["id"] == "buro" and caida[0] <= h < caida[1]))]
        banco = "aprobada" if motivo is None else "rechazada"; pasa = motivo in cae; app = ("espera" if cae and (motivo is None or pasa) else banco) if arreglada else ("aprobada" if motivo is None or pasa else "rechazada")
        R.append(dict(hora=h, monto=float(round(a.lognormvariate(math.log(c["monto"]) - .08, .4), -3)), banco=banco, app=app, sin=("buro" if "buro" in cae and not pasa else motivo if pasa else cae[0]) if cae else "", fraude=motivo in ("ine", "renapo", "vida", "antifraude")))
    grupos = {}
    for x in R: grupos.setdefault((x["app"], x["sin"]), []).append(x)
    for g in grupos.values():      # cada grupo promedia el préstamo típico, para que cualquiera rehaga la cuenta con 68,000
        k = c["monto"] * len(g) / sum(x["monto"] for x in g)
        for x in g: x["monto"] = float(round(x["monto"] * k, -2))
        g[0]["monto"] += c["monto"] * len(g) - sum(x["monto"] for x in g)
    for i, x in enumerate(R): x["folio"] = f"S-{i + 1:05d}"
    return R


def a_csv(filas, idioma="es"):
    es = idioma != "en"; s = io.StringIO(); w = csv.writer(s); w.writerow(["folio", "hora", "monto", "decision_banco", "decision_app", "sin_respuesta", "resulto_fraude"] if es else ["application", "time", "amount", "bank_decision", "app_decision", "no_answer", "known_fraud"])
    d = dict(aprobada="aprobada", rechazada="rechazada", espera="espera") if es else dict(aprobada="approved", rechazada="rejected", espera="waiting")
    for x in filas: h = x["hora"]; w.writerow([x["folio"], f"{int(h):02d}:{int(h % 1 * 60 + 1e-8):02d}", int(x["monto"]), d[x["banco"]], d[x["app"]], x["sin"], ("sí" if es else "yes") if x["fraude"] else "no"])
    return s.getvalue()
