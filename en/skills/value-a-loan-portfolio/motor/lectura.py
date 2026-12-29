# -*- coding: utf-8 -*-
"""Lee los archivos de una cartera, en CSV o Excel, con los nombres de columna que suelen traer.

Tres tablas, juntas en un Excel o en archivos separados:
  créditos    un renglón por crédito: folio, cliente, fecha de apertura, plazo, mensualidad, tasa anual, saldo, atraso y, si hay, segmento o patrón
  historial   un renglón por crédito y una columna por mes (2025-01, 2025-02, ...) con los días de atraso, o L si se liquidó y C si se castigó
  pagos       un renglón por depósito: folio, fecha y monto. Los depósitos sin folio se quedan como dinero sin identificar.
              Si trae quién ordenó cada depósito, se revisa que no sea la misma persona pagando por muchos clientes
  expedientes (si se revisaron)  un renglón por crédito revisado y una columna por documento: bien, leve si se puede arreglar, grave si impide cobrar

La tabla de créditos también puede decir cómo se aprobó cada uno (canal y excepción a la política) y cuántas veces se le ha llamado al cliente (llamadas y contactos).

Con solo la primera se valúa con una matriz de referencia. Con historial se estima la del vendedor. Con pagos se comprueba.
"""
import csv
import datetime
import io
import os
import re
import unicodedata
from collections import Counter

import numpy as np

from nucleo import AC, CAS, D30, D60, D90, LIQ, PRO, QMAX, VEN

ALIAS = dict(
    folio=("folio", "credito", "idcredito", "numerodecredito", "nocredito", "contrato", "cuenta", "loanid", "loan", "id", "account", "loannumber", "referencia"),
    cliente=("cliente", "idcliente", "acreditado", "nocliente", "numerodecliente", "customer", "customerid", "borrower", "borrowerid", "client"),
    abre=("apertura", "fechaapertura", "fechadeapertura", "fechaotorgamiento", "otorgamiento", "originacion", "fechadeoriginacion", "originationdate", "opendate", "origination", "disposicion"),
    plazo=("plazo", "plazomeses", "plazooriginal", "mensualidades", "term", "originalterm", "termmonths"),
    mensualidad=("mensualidad", "pagomensual", "cuota", "montomensualidad", "installment", "monthlypayment", "payment"),
    tasa=("tasa", "tasaanual", "tasadeinteres", "interes", "rate", "interestrate", "apr", "annualrate"),
    saldo=("saldo", "saldoinsoluto", "saldocapital", "capital", "capitalinsoluto", "saldodecapital", "balance", "principalbalance", "outstandingbalance", "principal", "outstanding", "outstandingprincipal", "unpaidbalance", "unpaidprincipalbalance", "upb"),
    pendientes=("pendientes", "mensualidadespendientes", "pagospendientes", "porpagar", "remainingterm", "remainingpayments"),
    atraso=("atraso", "diasatraso", "diasdeatraso", "diasmora", "diasdemora", "mora", "dpd", "dayspastdue", "status", "estatus", "situacion"),
    segmento=("segmento", "tipodecliente", "ocupacion", "tipoempleo", "tipodeempleo", "empleo", "tipocliente", "segment", "employment", "employmenttype", "jobtype", "occupation", "producto", "product"),
    patron=("patron", "empresa", "empleador", "nombrepatron", "centrodetrabajo", "dependencia", "employer", "company"),
    lugar=("lugar", "entidad", "estado", "municipio", "ciudad", "plaza", "region", "state", "city"),
    canal=("canal", "canaldeventa", "canaldeoriginacion", "canalventa", "canaloriginacion", "channel", "saleschannel", "originationchannel"),
    excepcion=("excepcion", "excepciones", "excepcionapolitica", "excepcionalapolitica", "excepciondecredito", "fueradepolitica", "exception", "exceptions", "policyexception"),
    llamadas=("llamadas", "llamadashechas", "marcaciones", "gestiones", "gestionesdecobranza", "intentos", "intentosdecontacto", "calls", "callattempts", "attempts", "contactattempts"),
    contactos=("contactos", "contestadas", "llamadascontestadas", "contactosefectivos", "contacts", "answered", "callsanswered", "answeredcalls", "rightpartycontacts"),
    ine=("ine", "identificacion", "ineife", "governmentid", "photoid", "identification"), contrato=("contratofirmado", "firmacontrato", "firmadelcontrato", "signedcontract", "signedagreement"), pagare=("pagare", "pagareoriginal", "note", "promissorynote", "originalnote"),
    transferencia=("transferencia", "depositoalcliente", "dispersion", "comprobantedetransferencia", "disbursement", "fundstransfer", "proofoftransfer"), domicilio=("domicilio", "comprobantededomicilio", "comprobantedomicilio", "proofofaddress", "address"),
    fecha=("fecha", "fechapago", "fechadepago", "fechadeposito", "fechadedeposito", "date", "paymentdate", "depositdate", "postingdate", "fechaoperacion", "fechadeoperacion", "fechavalor", "transactiondate", "valuedate"),
    ordenante=("ordenante", "depositante", "quienpaga", "origen", "cuentaorigen", "titular", "payer", "sender", "paidby", "originator"),
    otorgado=("otorgado", "montootorgado", "importeotorgado", "montooriginal", "importeoriginal", "montodelcredito", "montocredito", "importedelcredito", "importecredito", "montoprestado", "originalamount", "loanamount", "originalbalance", "originalprincipal", "amountfinanced"),
    monto=("monto", "importe", "pago", "deposito", "montopagado", "cantidad", "abono", "amount", "paymentamount", "depositamount", "credit"))
SOBRA_EN_EL_NOMBRE = {"num", "no", "nro", "numero", "number", "id", "de", "del", "la", "el", "al", "f", "m", "mxn", "mn", "en", "pesos", "meses", "months", "actual", "current", "vigente", "original", "of", "the"}
ACENTO = lambda x: unicodedata.normalize("NFKD", str(x or "")).encode("ascii", "ignore").decode().lower()
MES = re.compile(r"^(\d{4})[-/ ]?(\d{1,2})(?:[-/ ]\d{1,2})?(?:[ T].*)?$")


DOCUMENTOS = ("ine", "contrato", "pagare", "transferencia", "domicilio")
# «no legible», «sin leer», «falta revisar» o «not yet reviewed» no son una falta del documento: nadie lo ha visto. «No está», «sin firma» o «no checan las cifras» sí lo son
SIN_REVISAR = re.compile(r"(nosepudo|ilegible|illegible|pendiente|pending|entramite|inprocess|noaplica|notapplic)|(no|not|sin|un|falta)(se|lo|es|esta|ha|he|fue|por|alcanzaa|yet|been|hasbeen)*(revis|review|verif|checad|checar|check|legib|leer|leid|leyo|lei|lee|read|(ver|ve|vi|vio|visto|seen)$)")


def _papel(x):
    """Cómo salió un documento: 0 bien, 1 falta que se arregla, 2 falta grave y -1 si no se revisó o no se entiende lo que dice."""
    x = "" if x is None else str(int(x) if isinstance(x, float) and x.is_integer() else x).strip(); s = _llano(x)      # el 0 y el 1 de Excel llegan como número
    if s in ("na", "nd") or SIN_REVISAR.match(s) or not x.strip("-–—?./* "): return -1
    if s in ("bien", "bueno", "buena", "ok", "si", "completo", "completa", "correcto", "correcta", "1", "yes", "good", "complete", "x"): return 0
    if s.startswith(("leve", "vencid", "viej", "arregl", "porarregl", "minor", "expired", "fixable", "old")): return 1
    if s.startswith(("grave", "falta", "no", "sin", "0", "serious", "missing", "critical")): return 2
    PAPEL_NO_LEI[x] += 1; return -1


def _llano(x): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(x or "")).encode("ascii", "ignore").decode().lower())


# ------------------------------------------------------------------ cifras
# La app lee igual lo que se escribe a mano: app/app.js, función cifra.
# Con los dos signos, el último es el decimal y el otro separa miles. Solo comas: en grupos de tres son miles, y una sola con otra cantidad de cifras es decimal. Un solo punto es decimal, como se usa en México; dos o más son miles.
SENCILLA, DOS_LECTURAS, MILES = re.compile(r"\d+(\.\d+)?([eE][+-]?\d+)?"), re.compile(r"[1-9]\d{0,2}[.,]\d{3}"), re.compile(r"[1-9]\d{0,2}([.,])\d{3}(\1\d{3})*")
SIN_DATO = {"", "-", "--", "–", "—", "na", "n/a", "nd", "n/d", "s/d", "nan", "null", "none"}      # así dejan muchos sistemas una celda vacía; Excel, en formato de contabilidad, escribe « $-   »


def _decimal(t):
    """Con qué signo separa los decimales esta cifra, o "" si se puede leer de dos maneras: 1,234 y 1.234."""
    c, p = t.count(","), t.count(".")
    if c and p: return "," if t.rfind(",") > t.rfind(".") else "."
    if c > 1 or p > 1: return "." if c else ","
    return "" if DOS_LECTURAS.fullmatch(t) else "," if c else "."


def _limpia(x):
    """(cifra sin signo de pesos, espacios ni unidades, si es negativa, si es porcentaje)."""
    t = re.sub(r"\s", "", str(x)).replace("−", "-").replace("$", ""); t = re.sub(r"(?i)^mxn|mxn$|m\.n\.$|(?<=\d)(meses|mes|mensualidades|months?)$", "", t); por = t.endswith("%"); t = t.rstrip("%"); neg = t[:1] in ("-", "(") or t.endswith("-")
    return re.sub(r"^\((.*)\)$|^[+-](.*)$|^(.*)-$", lambda m: m[1] or m[2] or m[3] or "", t), neg, por


def _lee(t, coma=False):
    """(valor, cómo queda con punto decimal) de una cifra ya limpia: (1250.5, "1,250.50"). Si no se puede leer, (nan, ""). Con coma=True, 1.234 y 1,234 se leen como en una columna que usa coma decimal."""
    if SENCILLA.fullmatch(t) and not coma: return float(t), t
    d = _decimal(t) or ("," if coma else "."); e, _, f = t.partition(d)
    if not re.fullmatch(r"\d*", f) or not e + f or not (re.fullmatch(r"\d*", e) or MILES.fullmatch(e)): return np.nan, ""
    e = re.sub(r"\D", "", e) or "0"; return float(f"{e}.{f or 0}"), f"{int(e):,}" + ("." + f if f else "")


def _num(x, coma=False):
    if x is None or isinstance(x, bool): return np.nan
    if isinstance(x, (int, float)): return float(x)
    t, neg, por = _limpia(x); v = _lee(t, coma)[0] / (100 if por else 1); return -v if neg else v


MONTOS = ("saldo", "mensualidad", "otorgado", "monto"); CIFRAS = MONTOS + ("tasa", "plazo", "pendientes", "llamadas", "contactos")


def _cifras(cols, titulos, filas, avisos):
    """Pasa a número las columnas de cifras de una tabla. Si una celda enseña que la columna usa coma decimal, todas las de esa columna se leen así. Avisa cuando la coma fue decimal o el punto pudo separar miles, y se detiene si una cifra no se puede leer."""
    for c in CIFRAS:
        if c not in cols: continue
        j = cols[c]; titulo = re.sub(r"[|:\s]+", " ", str(titulos[j])).strip(); L = []
        for f in filas:
            if j < len(f) and isinstance(f[j], str):
                if SENCILLA.fullmatch(f[j]): L.append((f, f[j]))
                elif re.sub(r"[\s$]", "", f[j]).lower() in SIN_DATO or _llano(f[j]) == _llano(titulos[j]): f[j] = None      # el encabezado repetido a media tabla no es un dato
                else: L.append((f, _limpia(f[j])[0]))
        coma = any(_decimal(t) == "," for _, t in L if "," in t or t.count(".") > 1) and not any(_decimal(t) == "." for _, t in L if "," in t or "." in t); mal, como = [], {}
        for f, t in L:
            v = float(t) if t == f[j] and not coma and SENCILLA.fullmatch(t) else _num(f[j], coma)
            if np.isnan(v): mal.append(f[j].strip()); f[j] = None; continue
            f[j] = v
            if v and ("," in t or coma and "." in t) and "." != (_decimal(t) or ("," if coma else ".")): como.setdefault(bool(_decimal(t)), f"{t}|{_lee(t, coma)[1]}")
        if mal and len(mal) == len(L) and (c in ("otorgado", "llamadas", "contactos") or c == "monto" and ("saldo" in cols or "fecha" not in cols)): del cols[c]; SOBRAN.append(titulo); continue      # «Pago: nómina» o «Contestadas: sí» no son cifras ni hacen falta: se dice que no se usó
        if mal and c != "tasa": raise ValueError(f"cifra_ilegible:{titulo}|{mal[0].replace('|', ' ')[:40]}|{len(mal)}")      # la tasa que no se lee sale en tasa_rara, que ya avisa
        con = [t for _, t in L if "." in t]; dice = []
        if como: dice.append(f"coma_decimal:{titulo}|" + "|".join(como[k] for k in sorted(como, reverse=True)))
        if c in MONTOS and not coma and con and all(DOS_LECTURAS.fullmatch(t) for t in con): dice.append(f"punto_de_miles:{titulo}|{con[0]}|{_lee(con[0])[0]:g}")
        avisos += [x for x in dice if not any(y.split("|")[0] == x.split("|")[0] for y in avisos)]      # la misma columna en varios archivos avisa una vez


def _mes(x, mes_primero=False):
    """Fecha a número de mes corrido. Acepta fechas de Excel, 2025-03, 2025-03-14, 14/03/2025 y mar-25. Con mes_primero lee 03/14/2025."""
    if isinstance(x, (datetime.datetime, datetime.date)): return x.year * 12 + x.month - 1
    s = str(x or "").strip().lower(); m = MES.match(s)
    if m and 1 <= int(m[2]) <= 12: return int(m[1]) * 12 + int(m[2]) - 1
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})", s)
    if m:
        a, b = int(m[1]), int(m[2]); mm = a if b > 12 or (mes_primero and a <= 12) else b
        return int(m[3]) * 12 + mm - 1 if 1 <= mm <= 12 else None
    m = re.match(r"^(\d{1,2})[-/](\d{4})$", s)
    if m: return int(m[2]) * 12 + int(m[1]) - 1 if 1 <= int(m[1]) <= 12 else None
    m = re.match(r"^([a-z]{3})[a-z]*[-/ .]*(\d{2,4})$", s); N = dict(ene=1, jan=1, feb=2, mar=3, abr=4, apr=4, may=5, jun=6, jul=7, ago=8, aug=8, sep=9, oct=10, nov=11, dic=12, dec=12)
    if m and m[1] in N: a = int(m[2]); return (a + 2000 if a < 100 else a) * 12 + N[m[1]] - 1
    return None


def _estado(x):
    """Días de atraso, o la palabra que use el vendedor, al estado de la cadena."""
    if x is None or (isinstance(x, str) and not x.strip()): return -1
    s = _llano(x)
    if s in ("l", "liq", "liquidado", "pagado", "cerrado", "paid", "paidoff", "closed", "prepaid", "liquid", "payoff", "po", "paidinfull"): return LIQ
    if s in ("c", "cas", "castigado", "castigo", "quebranto", "chargeoff", "chargedoff", "writtenoff", "co", "cast", "castig", "writeoff", "wo"): return CAS
    if s in ("alcorriente", "corriente", "vigente", "current", "ok"): return AC
    if s in ("vencido", "venc", "default", "incumplido", "npl"): return VEN
    if s in ("r", "reest", "reestructurado", "reestructura", "prorroga", "restructured", "modified", "extension", "extended"): return PRO
    d = _num(re.sub(r"(dias|days|\+|mas de|more than)", "", str(x).lower()))
    if np.isnan(d): NO_LEI[str(x).strip()] += 1; return -1
    if d <= 0: return AC
    return next((k for k, x in ((D30, 30), (D60, 61), (D90, 91)) if d <= x), VEN)      # dos meses seguidos llegan a 62 días: con 61 todavía se deben dos mensualidades y con 91, tres


def _tablas(ruta):
    """Regresa [(nombre, renglones)] con listas de valores."""
    n = os.path.basename(ruta)
    if n.lower().endswith((".xlsx", ".xlsm")):
        try: import openpyxl
        except ImportError: raise SystemExit("Falta openpyxl para leer archivos de Excel. Guarda la hoja como CSV y vuelve a correr el comando.\n\nCannot read Excel files because openpyxl is missing. Save the sheet as CSV and run the command again.")
        w = openpyxl.load_workbook(ruta, data_only=True, read_only=True); return [(h.title, [list(f) for f in h.iter_rows(values_only=True)]) for h in w.worksheets]
    b = open(ruta, "rb").read()
    for cod in ("utf-8-sig", "cp1252", "latin-1"):
        try: t = b.decode(cod); break
        except UnicodeDecodeError: continue
    L = [x for x in t[:20000].split("\n")[:-1] if x.strip()][:40] or t.split("\n")[:1]; sep = max(",;\t|", key=lambda s: (sorted(x.count(s) for x in L)[len(L) // 2], L[0].count(s))); return [(n, [f for f in csv.reader(io.StringIO(t), delimiter=sep)])]


SOBRAN = []; VISTAS = []; NO_LEI = Counter(); PAPEL_NO_LEI = Counter()


def _corto(x):
    """El nombre de una columna sin lo que no dice nada: «Núm. crédito» es crédito y «Plazo (meses)» es plazo."""
    return "".join(p for p in re.findall(r"[a-z0-9]+", re.sub(r"\(.*?\)", " ", ACENTO(x))) if p not in SOBRA_EN_EL_NOMBRE)


def _reconoce(filas):
    """Encuentra el renglón de encabezados y qué es cada columna."""
    corta = None
    for k, f in enumerate(filas[:15]):
        cols, meses, resto = {}, {}, []
        for j, x in enumerate(f):
            m = _mes(x) if x not in (None, "") else None
            if m and 1990 * 12 < m < 2100 * 12 and _llano(x) not in ("",): meses[j] = m; continue
            resto.append((j, x))
        for nombre in (_llano, _corto):          # primero el nombre exacto y luego sin las palabras que sobran
            for j, x in list(resto):
                s = nombre(x); clave = next((c for c, a in ALIAS.items() if s and s in a and c not in cols), None)
                if clave: cols[clave] = j; resto.remove((j, x))
        if k < 6 and sum(x not in (None, "") for x in f) >= 2 and not any(isinstance(x, (int, float)) for x in f): VISTAS.append([str(x) for x in f if x not in (None, "")][:12])
        if ("folio" in cols or "monto" in cols) and len(cols) + len(meses) >= 3: SOBRAN.extend(x for _, x in resto if x not in (None, "")); return k + 1, cols, meses
        if corta is None and "folio" in cols and any(z in cols for z in DOCUMENTOS): corta = (k + 1, cols, meses), resto      # el folio y un solo documento también son expedientes, si no hay un encabezado más completo
    if corta: SOBRAN.extend(x for _, x in corta[1] if x not in (None, "")); return corta[0]
    return None, {}, {}


def _califica(F, j):
    """Si una columna trae calificaciones de un documento, o nada, y no la calle del cliente ni un número de contrato."""
    X = [f[j] for f in F if j < len(f) and f[j] not in (None, "")]; antes = Counter(PAPEL_NO_LEI); n = sum(_papel(x) >= 0 for x in X); PAPEL_NO_LEI.clear(); PAPEL_NO_LEI.update(antes); return 2 * n >= len(X)


def _documentos(titulos, cols, meses, F):
    """Los documentos que trae una tabla de expedientes, o [] si la tabla es otra cosa."""
    if "folio" not in cols or not any(z in cols for z in DOCUMENTOS): return []
    for j, x in enumerate(titulos):          # con el folio ya en otra columna, «Contrato», «Transfer» o «ID» son el documento
        z = dict(contrato="contrato", contract="contrato", transfer="transferencia", id="ine").get(_llano(x))
        if z and z not in cols and j not in cols.values() and _califica(F, j): cols[z] = j; SOBRAN.remove(x)
    hay = [z for z in DOCUMENTOS if z in cols]; otra = {"mensualidad", "pendientes", "monto"} & set(cols) or meses      # el saldo solo no hace una lista de créditos
    return hay if len(hay) > 1 and ("saldo" not in cols or not otra) or not otra and _califica(F, cols[hay[0]]) else []


def _mes_primero(L):
    """Una columna viene en mes/día/año si algún segundo número pasa de 12 y ningún primero."""
    p = [re.match(r"^\s*(\d{1,2})[-/](\d{1,2})[-/]\d{4}", str(x)) for x in L]; p = [(int(q[1]), int(q[2])) for q in p if q]
    return any(b > 12 for _, b in p) and not any(a > 12 for a, _ in p)


def _junta(T, avisos):
    """Une las tablas del mismo tipo cuando el vendedor las manda en varios archivos. Regresa (columnas, meses, renglones)."""
    if len(T) == 1: return T[0]
    claves = list(dict.fromkeys(k for c, _, _ in T for k in c)); meses = sorted({m for _, q, _ in T for m in q.values()}); W = len(claves); cols = {k: j for j, k in enumerate(claves)}; pos = {m: W + j for j, m in enumerate(meses)}; val = lambda f, j: f[j] if j is not None and j < len(f) else None
    if meses:                                # historial partido por años: un renglón por folio
        por = {}
        for c, q, F in T:
            for f in F:
                r = por.setdefault(str(val(f, c.get("folio"))).strip(), [None] * (W + len(meses)))
                for k, j in c.items():
                    if val(f, j) not in (None, ""): r[cols[k]] = val(f, j)
                for j, m in q.items():
                    if val(f, j) not in (None, ""): r[pos[m]] = val(f, j)
        return cols, {j: m for m, j in pos.items()}, list(por.values())
    filas = []; vistos = Counter(); rep = 0
    for c, _, F in T:                        # el mismo depósito en dos archivos se cuenta una vez
        aqui = Counter()
        mp = _mes_primero([val(f, c["fecha"]) for f in F]) if "monto" in c else False
        for f in F:
            r = [val(f, c.get(k)) for k in claves]
            if "monto" in c:
                x = str(r[cols["fecha"]]); q = re.match(r"^\s*(\d{1,2})([-/])(\d{1,2})[-/](\d{4})", x)
                if q: a, b = (q[3], q[1]) if mp else (q[1], q[3]); r[cols["fecha"]] = f"{q[4]}-{int(b):02d}-{int(a):02d}" if int(b) <= 12 else x
                llave = (str(r[cols["folio"]] if "folio" in cols else ""), str(r[cols["fecha"]])[:10], _num(r[cols["monto"]])); aqui[llave] += 1
                if aqui[llave] <= vistos[llave]: rep += 1; continue
            filas.append(r)
        for k, x in aqui.items(): vistos[k] = max(vistos[k], x)
    if rep: avisos.append(f"depositos_repetidos:{rep}")
    return cols, {}, filas


def _iva(mens, tasa, plazo, pend, saldo, otorgado):
    """0.16 si la mensualidad se calculó con la tasa más el IVA de los intereses, y 0 si no. Lo prueba con lo que se prestó y el plazo, o con el saldo y las mensualidades por pagar."""
    from nucleo import capital
    for debe, q in ((otorgado, plazo), (saldo, pend)):
        if mens is None or debe is None or q is None: continue
        k = np.nan_to_num(mens) > 0; k &= (np.nan_to_num(debe) > 0) & (np.nan_to_num(q) >= 3)
        if k.sum() < 10: continue
        mal = lambda t: float(np.median(np.abs(debe[k] / (mens[k] * capital(q[k], t[k] / 12)) - 1)))
        if mal(tasa * 1.16) < 0.005 and mal(tasa) > 0.01: return 0.16
    return 0.0


def leer(rutas):
    if isinstance(rutas, str): rutas = [rutas]
    creds, hists, pags, exps = [], [], [], []; avisos = []; titulos = {}; del SOBRAN[:], VISTAS[:]; NO_LEI.clear(); PAPEL_NO_LEI.clear()
    for ruta in rutas:
        for nombre, filas in _tablas(ruta):
            filas = [f for f in filas if any(x not in (None, "") for x in f)]; k, cols, meses = _reconoce(filas)
            if k is None: continue
            x = (cols, meses, filas[k:]); titulos[id(x[2])] = filas[k - 1]
            if _documentos(filas[k - 1], cols, meses, x[2]): exps.append(x)
            elif len(meses) >= 3 and "folio" in cols: hists.append(x)
            elif "fecha" in cols and "monto" in cols and "saldo" not in cols: pags.append(x)
            elif "saldo" in cols or "mensualidad" in cols:
                creds.append(x)
                if "saldo" in cols and re.search(r"accrued|interest|interes|\biva\b|\bvat\b|\btotal", ACENTO(filas[k - 1][cols["saldo"]])): avisos.append("saldo_con_intereses")
    creds = creds or [x for x in hists if "mensualidad" in x[0] or "saldo" in x[0]][-1:]
    if not creds: raise ValueError("falta_creditos")
    for cols, _, F in creds + pags: _cifras(cols, titulos[id(F)], F, avisos)
    cred, hist, pag = _junta(creds, avisos), _junta(hists, avisos) if hists else None, _junta(pags, avisos) if pags else None
    sobra = [str(x).replace(":", " ").strip() for x in SOBRAN if x and _llano(x) not in ("debe", "owes", "notas", "notes")]; avisos += ["columnas_sin_usar:" + ", ".join(dict.fromkeys(sobra))] if sobra else []
    cols, _, F = cred; g = lambda c, f: np.array([f(r[cols[c]] if cols[c] < len(r) else None) for r in F]) if c in cols else None; txt = lambda x: "" if x is None else re.sub(r"\.0$", "", str(x).strip())
    folio = g("folio", txt)
    if folio is None: raise ValueError("falta_folio")
    corto = lambda x: txt(x).lstrip("0"); llave = corto if len({corto(x) for x in folio}) == len(set(folio)) else txt      # 00001007 y 1007 son el mismo crédito
    n = len(folio); saldo, mens, tasa, plazo, pend = (g(c, _num) for c in ("saldo", "mensualidad", "tasa", "plazo", "pendientes"))
    if tasa is None: tasa = np.full(n, 0.36); avisos.append("sin_tasa")
    tasa = np.where(np.nanmedian(tasa) > 1.5, tasa / 100, tasa); malas = np.isnan(tasa) | (tasa <= 0) | (tasa > 3)
    if malas.all(): tasa = np.full(n, 0.36); malas[:] = False; avisos.append("sin_tasa")      # si ninguna se entiende no hay una típica: es como si no viniera
    if malas.any(): tasa = np.where(malas, np.nanmedian(np.where(malas, np.nan, tasa)), tasa); avisos.append(f"tasa_rara:{int(malas.sum())}")
    pide = tasa * (1 + _iva(mens, tasa, plazo, pend, saldo, next((g(k, _num) for k in ("otorgado", "monto") if k in cols), None))); con_iva = bool((pide != tasa).any()); r = pide / 12      # la tasa con la que se calculó la mensualidad
    if con_iva: avisos.append("iva_en_la_mensualidad")
    if pend is None:
        if saldo is None or mens is None: raise ValueError("falta_saldo_mensualidad")
        with np.errstate(all="ignore"): x = 1 - saldo * r / mens; pend = np.where(x > 0, -np.log(np.where(x > 0, x, 1)) / np.log1p(r), np.nan)
        nunca = np.isnan(pend) & (saldo > 0)
        if nunca.any(): avisos.append(f"mensualidad_no_alcanza:{int(nunca.sum())}"); pend = np.where(nunca, QMAX, pend)
    pend = np.clip(np.nan_to_num(np.round(pend)), 0, QMAX).astype(int); from nucleo import capital
    if mens is None: mens = saldo / np.maximum(capital(np.maximum(pend, 1), r), 1e-9)
    if saldo is None: saldo = mens * capital(pend, r)
    mens = np.nan_to_num(mens); saldo = np.nan_to_num(saldo); rep_f = len(set(folio)) < n
    if rep_f: avisos.append(f"folio_repetido:{n - len(set(folio))}")
    # muchos vendedores mandan la lista solo con los créditos vivos. Los que ya se liquidaron o castigaron están en el historial y sin ellos la matriz sale mejor de lo que es
    nh = 0
    if hist:
        ya = {llave(x) for x in folio}; hf = hist[0]["folio"]; mas = [x for x in dict.fromkeys(llave(f[hf]) for f in hist[2]) if x and x not in ya]; nh = len(mas)
    if nh:
        dep = {}
        if pag and "folio" in pag[0]:
            quiero = set(mas); jf, jm = pag[0]["folio"], pag[0]["monto"]
            for f in pag[2]:
                x = llave(f[jf])
                if x in quiero: dep.setdefault(x, []).append(_num(f[jm]))
        tipica = float(np.median(mens[mens > 0])) if (mens > 0).any() else 1.0; mm = [np.nanmedian(dep[x]) if x in dep else tipica for x in mas]
        folio = np.concatenate([folio, mas]); saldo = np.concatenate([saldo, np.zeros(nh)]); mens = np.concatenate([mens, np.where(np.isfinite(mm) & (np.array(mm) > 0), mm, tipica)]); tasa = np.concatenate([tasa, np.full(nh, np.median(tasa))]); pide = np.concatenate([pide, np.full(nh, np.median(pide))]); r = pide / 12
        pend = np.concatenate([pend, np.ones(nh, int)]); plazo = None if plazo is None else np.concatenate([plazo, np.zeros(nh)]); g0 = g
        def g(c, f): x = g0(c, f); return None if x is None else np.concatenate([x, np.array([f(None)] * nh)])
        n += nh
    fantasma = np.arange(n) >= n - nh
    hoy = g("atraso", _estado); idx = {llave(f): i for i, f in enumerate(folio)}; abre = g("abre", lambda x: _mes(x) or -1)
    if hist:
        hc, hm, HF = hist; js = sorted(hm, key=hm.get); ms = [hm[j] for j in js]; R = np.full((n, len(js)), -1, np.int8)
        if ms != list(range(ms[0], ms[0] + len(ms))): avisos.append("meses_faltantes")
        for f in HF:
            i = idx.get(llave(f[hc["folio"]]))
            if i is None: continue
            for a, j in enumerate(js): R[i, a] = _estado(f[j] if j < len(f) else None)
        for a in range(1, len(js)): ya = R[:, a - 1] >= LIQ; R[ya, a] = -1; R[(R[:, a - 1] == -1) & (R[:, :a].max(1) >= LIQ), a] = -1
        if not (R >= LIQ).any(): avisos.append("solo_sobrevivientes")
        perdidos = int((fantasma & ~(R >= LIQ).any(1) & (R >= 0).any(1)).sum())      # dejaron de aparecer sin que nadie diga qué pasó
        if perdidos: avisos.append(f"historial_sin_credito:{perdidos}")
        if (R == PRO).any(): R = np.where(R == PRO, PRO, R)
    else:
        if hoy is None: raise ValueError("falta_atraso")
        ms = [None]; R = hoy.reshape(-1, 1).astype(np.int8); avisos.append("sin_historial")
    if hist and hoy is not None:
        solo = (R[:, -1] < 0) & ~(R >= LIQ).any(1) & (hoy >= 0) & (hoy < LIQ) & (np.nan_to_num(saldo) > 0)      # vive en la lista y no en el historial: entra con el atraso de la lista
        if solo.any(): R[solo, -1] = hoy[solo]; avisos.append(f"credito_sin_historial:{int(solo.sum())}")
        dif = int(((hoy != R[:, -1]) & (saldo > 0) & (hoy >= 0) & (R[:, -1] >= 0)).sum())
        if dif: avisos.append(f"atraso_no_cuadra:{dif}")
    P = np.zeros((n, R.shape[1])); sueltos = []; de = {}; iva = 0.0; cubre = None
    if pag and hist:
        pc, _, PF = pag; tarde = 0; mp = _mes_primero([f[pc["fecha"]] for f in PF])
        for f in PF:
            m, x = _mes(f[pc["fecha"]], mp), _num(f[pc["monto"]]); i = idx.get(llave(f[pc["folio"]])) if "folio" in pc else None
            if m is None or np.isnan(x): continue
            a = m - ms[0]
            if a > len(ms) - 1: tarde += 1; continue
            if a < 1: continue
            if i is None: sueltos.append((a, float(x)))
            else:
                P[i, a] += x
                if "ordenante" in pc and txt(f[pc["ordenante"]]): de.setdefault(txt(f[pc["ordenante"]]), []).append((i, a, float(x)))
        if tarde: avisos.append(f"pagos_despues_del_corte:{tarde}")
        # los intereses de un crédito personal causan IVA: si el depósito típico pasa un poco de la mensualidad, lo que sobra de cada una no abona al crédito
        k = (R[:, 1:] == AC) & (R[:, :-1] == AC) & (P[:, 1:] > 0); z = float(np.median((P[:, 1:] / np.maximum(mens, 1e-9)[:, None])[k])) if k.any() else 1.0
        if 1.008 < z < 1.17: w = P / np.maximum(mens, 1e-9)[:, None]; e = np.floor(w + 0.05); P = np.where((e >= 1) & (w > e) & (w < e * 1.17), e * mens[:, None], P); iva = 0.17; avisos.append(f"deposito_mayor:{(z - 1) * 100:.1f}")
        # un mes en que casi no entró dinero de los que están al corriente es un mes que falta en el estado de cuenta: ahí no se comprueba nada
        debia = (mens[:, None] * (R == AC)).sum(0); cubre = (P.sum(0) >= 0.35 * debia) | (debia <= 0); cubre[0] = True; faltan = int((~cubre[1:]).sum())
        if faltan == len(cubre) - 1: P[:] = 0; avisos.append("pagos_sin_folio" if sum(x for _, x in sueltos) > debia.max() else "sin_pagos")
        elif faltan: avisos.append(f"meses_sin_deposito:{faltan}")
    elif not pag: avisos.append("sin_pagos")
    cli = g("cliente", txt); cli = folio if cli is None else np.where(fantasma, np.char.add("sin lista ", folio.astype(str)), cli); _, cli = np.unique(cli, return_inverse=True)
    c = dict(folio=folio, cliente=cli, abre=(abre - ms[0]) if abre is not None and hist else np.full(n, -999), plazo=np.nan_to_num(plazo, nan=0).astype(int) if plazo is not None else pend, mensualidad=mens, tasa=tasa, pendientes=pend, saldo=np.where((R[:, -1] < LIQ) & (R[:, -1] >= 0), saldo, 0))
    if con_iva: c["pide"] = pide
    if hist and abre is not None:            # un crédito nuevo aparece en el historial el mes en que se abre
        c["abre"] = np.where(c["abre"] > 0, np.where(R[np.arange(n), np.clip(c["abre"], 0, len(ms) - 1)] >= 0, c["abre"], np.argmax(R >= 0, 1)), c["abre"])
    if hist and pag and plazo is not None and abre is not None:      # de un crédito que ya no existe, las mensualidades que le faltaban salen de su plazo y de lo que pagó
        ido = (R[:, -1] < 0) | (R[:, -1] >= LIQ); ido = ido & (R >= 0).any(1) & (c["abre"] > -900) & (not (pend[ido] > 0).any()); antes = np.clip(np.pad(R, ((0, 0), (1, 0)), constant_values=-1)[:, :-1], 0, 4)
        final = (R == LIQ) & ((antes == 4) | (P > (antes + 1.6) * mens[:, None])); hechas = np.where(final, 0, np.floor(P / np.maximum(mens, 1e-9)[:, None] + 0.05)).sum(1)
        q = c["plazo"] - np.maximum(0, -c["abre"] - np.clip(R[:, 0], 0, 4)) - hechas; c["pendientes"] = np.where(ido, np.clip(q, 0, QMAX), pend).astype(int); c["dudoso"] = ido & (c["abre"] < 0)      # de antes del historial no se sabe cuánto pagó
    if nh:
        c["dudoso"] = np.asarray(c.get("dudoso", np.zeros(n, bool)), bool) | fantasma; c["pendientes"] = np.where(fantasma, 1, c["pendientes"]); c["abre"] = np.where(fantasma, np.where(R[:, 0] >= 0, -1, np.argmax(R >= 0, 1)), c["abre"])
    for k in ("segmento", "patron", "lugar", "canal", "excepcion"):
        x = g(k, txt)
        if x is not None: c[k] = x
    for k in ("llamadas", "contactos"):
        x = g(k, _num)
        if x is not None: c[k] = np.nan_to_num(x).astype(int)
    papeles = sin_terminar = None
    if exps:                                 # solo cuentan los expedientes de créditos que están en la lista
        hay = [z for z in DOCUMENTOS if any(z in ec for ec, _, _ in exps)]; falta = [z for z in DOCUMENTOS if z not in hay]; copias = {}; ajenos = set()
        for ec, _, EF in exps:
            for f in EF:
                q = llave(f[ec["folio"]]) if ec["folio"] < len(f) else ""; i = idx.get(q)
                if i is None and re.search(r"\d", q) and not _llano(q).startswith("total"): ajenos.add(q)
                if i is not None: copias.setdefault(i, []).append([(_papel(f[ec[z]] if ec[z] < len(f) else None) if z in ec else None) for z in hay])      # None: ese archivo no trae la columna
        if falta: avisos.append("falta_documento:" + ", ".join(falta))
        if ajenos: avisos.append(f"expediente_sin_credito:{len(ajenos)}")
        # un folio repetido es un solo expediente. Si las copias no dicen lo mismo de un documento, vale la falla más grave
        distintas = [i for i, X in copias.items() if any(len({x[j] for x in X} - {None}) > 1 for j in range(len(hay)))]; X = {i: [max((x[j] for x in X if x[j] is not None), default=-1) for j in range(len(hay))] for i, X in copias.items()}
        if distintas: avisos.append(f"expediente_repetido:{len(distintas)}")
        # la proporción de fallas sale solo de los expedientes con todos sus documentos revisados. Uno a medias que ya enseña una falla grave se lista aparte: contarlo sin los demás incompletos la subiría
        listos = [i for i, x in X.items() if -1 not in x]; graves = [i for i, x in X.items() if -1 in x and 2 in x]
        if len(listos) < len(X): avisos.append(f"expediente_incompleto:{len(X) - len(listos)}")
        if listos: papeles = dict(folio=np.array([folio[i] for i in listos]), **{z: np.array([X[i][j] for i in listos]) for j, z in enumerate(hay)})
        if graves or distintas: sin_terminar = dict(documentos=hay, graves=[(folio[i], X[i]) for i in graves], distintas=[folio[i] for i in distintas])
    corte = f"{ms[-1] // 12}-{ms[-1] % 12 + 1:02d}" if ms[-1] is not None else ""
    # quien paga por muchos clientes sin ser su patrón puede ser el propio vendedor
    pat = np.array([_llano(x) for x in c["patron"]]) if "patron" in c else np.full(n, ""); varios = {}
    for o, L in de.items():
        k, mas_ = Counter(pat[q[0]] for q in L if not fantasma[q[0]]).most_common(1)[0] if any(not fantasma[q[0]] for q in L) else ("", 0)
        if k and mas_ >= 0.9 * sum(not fantasma[q[0]] for q in L): continue          # casi todos trabajan en la misma empresa: es su patrón con otro nombre
        L = [q for q in L if not pat[q[0]] or _llano(o) not in (pat[q[0]], "patron" + pat[q[0]], "employer" + pat[q[0]])]
        if len({int(cli[q[0]]) for q in L}) >= 10: varios[o] = L
    if varios: avisos.append(f"mismo_ordenante:{len(varios)}")
    if (P > 0).any() and not de: avisos.append("sin_ordenante")
    if PAPEL_NO_LEI: avisos.append("documento_sin_leer:" + ", ".join(k.replace(":", " ") for k, _ in PAPEL_NO_LEI.most_common(5)))
    if NO_LEI: avisos.append("atraso_sin_leer:" + ", ".join(k.replace(":", " ") for k, _ in NO_LEI.most_common(5)))
    return dict(creditos=c, reporte=R, pagos=P, sueltos=sueltos, corte=corte, ordenantes=varios, iva=iva, cubre=cubre, expedientes=papeles, sin_terminar=sin_terminar), avisos


def escribir(d, carpeta, corte=(2026, 11)):
    """La cartera de ejemplo como la mandaría un vendedor, en tres CSV, y los expedientes que ya se revisaron en otro."""
    os.makedirs(carpeta, exist_ok=True); c, R, P = d["creditos"], d["reporte"], d["pagos"]; M = R.shape[1] - 1; fin = corte[0] * 12 + corte[1] - 1; me = lambda a: f"{(fin - M + a) // 12}-{(fin - M + a) % 12 + 1:02d}"; dias = {-1: "", 0: "0", 1: "30", 2: "60", 3: "90", 4: "120", LIQ: "L", CAS: "C"}; rutas = [os.path.join(carpeta, x) for x in ("creditos.csv", "historial.csv", "pagos.csv")]
    with open(rutas[0], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow("folio cliente apertura plazo mensualidad tasa_anual saldo mensualidades_pendientes atraso segmento patron estado canal excepcion llamadas contactos".split())
        for i in range(len(R)): w.writerow([c["folio"][i], c["cliente"][i], me(int(c["abre"][i])), c["plazo"][i], f"{c['mensualidad'][i]:.2f}", f"{c['tasa'][i]:.4f}", f"{c['saldo'][i]:.2f}", c["pendientes"][i], dias[int(R[i, -1])], c["segmento"][i], c["patron"][i], c["lugar"][i], c["canal"][i], c["excepcion"][i], c["llamadas"][i], c["contactos"][i]])
    with open(rutas[1], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["folio"] + [me(a) for a in range(M + 1)])
        for i in range(len(R)): w.writerow([c["folio"][i]] + [dias[int(x)] for x in R[i]])
    with open(rutas[2], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["folio", "fecha", "monto", "ordenante"]); quien = lambda k: f"patron {c['patron'][k]}" if str(c["patron"][k]) not in ("0", "") else f"cliente {c['cliente'][k]}"; i, a = np.nonzero(P); o = np.lexsort((i, a))
        for i_, a_ in zip(i[o], a[o]): w.writerow([c["folio"][i_], f"{me(int(a_))}-{1 + (int(c['folio'][i_]) * 7 + int(a_)) % 28:02d}", f"{P[i_, a_]:.2f}", quien(i_)])
        for a_, x in d["sueltos"]: w.writerow(["", f"{me(int(a_))}-15", f"{x:.2f}", ""])
    e = d.get("expedientes")
    if e:
        rutas.append(os.path.join(carpeta, "expedientes.csv"))
        with open(rutas[-1], "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow("folio ine contrato_firmado pagare transferencia domicilio".split()); [w.writerow([e["folio"][i]] + [("bien", "leve", "grave")[int(e[z][i])] for z in DOCUMENTOS]) for i in range(len(e["folio"]))]
    return rutas
