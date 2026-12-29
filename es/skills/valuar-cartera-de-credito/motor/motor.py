# -*- coding: utf-8 -*-
"""Motor para valuar una cartera de crédito. Es el mismo archivo que usan la página, la app y la skill.

  abrir(rutas=None)          carga la cartera de ejemplo, o los archivos del visitante, o un caso.json
  valuar(...)                precio, rendimiento, revisión por atraso, recesión, expedientes y contraoferta
  economias(...)             mil economías posibles y qué le deja al comprador cada una de dos ofertas
  cotejo(...)                mejoras de atraso que el banco no respalda, de mayor a menor
  expediente(folio)          la historia de un crédito: lo que dijo el vendedor y lo que entró al banco
  puntos()                   los créditos vivos, uno por punto, para dibujarlos
  futuro(meses, golpe)       los mismos créditos, mes por mes después de la compra
  ordenantes(), excluir(...) quién deposita por muchos clientes, y la cuenta sin su dinero
  que_cuesta()               cuánto quita al valor cada cosa que puede salir mal
  cosechas()                 cuántos créditos de cada semestre se atrasaron en su primer año
  creer(precio, ...)         qué tendría que ser cierto para que ese precio dé el rendimiento exigido
  destinos(meses)            de mil clientes al corriente, cuántos dejarán de pagar, con las mensualidades que les quedan
  perdida_esperada(revisa)   de todos los créditos, cuántos no terminarán de pagar y cuánto capital se pierde
  originacion()              cómo se aprobaron los créditos: por canal, y con o sin excepción a la política
  cobrabilidad()             qué tan recuperables son los vencidos, según las llamadas que ya se les hicieron
  papeles()                  qué salió en los expedientes revisados y cuánto dinero representa
  saltos()                   créditos que empeoran más de un escalón en un mes, algo que el calendario no permite
  recaidas()                 qué pasó con quienes fallaron después de una prórroga
  comprobar(...)             fuera de muestra, error de estimación, suerte de los clientes y pruebas de la matriz
  caso()                     todo lo anterior resumido, sin datos de clientes, para guardarlo o pasarlo a la skill
  muestra(carpeta)           escribe la cartera de ejemplo como la entregaría un vendedor, en CSV, y los expedientes revisados

Desde la terminal:  python3 motor.py creditos.csv historial.csv pagos.csv --precio 90000000 --caso caso.json
Los nombres de columna y los formatos que entiende están en lectura.py. La cuenta está en nucleo.py.
"""
import functools
import json
import math
import sys

try: import numpy as np
except ImportError: sys.exit("Falta la librería numpy. Con permiso de la persona, instálala con este comando:\n  \"" + sys.executable + "\" -m pip install numpy openpyxl\nSi no se puede instalar, sigue las instrucciones de SKILL.md para cuando no hay Python.\n\nThe numpy library is missing. With the person's permission, install it using the command above. If it cannot be installed, follow the instructions in SKILL.md for when there is no Python.")

import ejemplo
import lectura
import nucleo as nu
from nucleo import AC, CAS, D30, D60, D90, LIQ, PRO, VEN

VERSION = 1
PRECIO = 90e6
SIN_PATRON = ("0", "", "nan", "None", "NA", "N/A")
ESTADOS = ["al_corriente", "30", "60", "90", "vencido", "prorroga"]
_D = {}                                      # la cartera abierta
VENTANA = 12                                 # meses con los que se estima la matriz


# ------------------------------------------------------------------ abrir
def _lee_json(ruta):
    """Abre un JSON aunque PowerShell o el Bloc de notas lo hayan guardado con otra codificación."""
    b = open(ruta, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return json.loads(b.decode("utf-16"))
    try: return json.loads(b.decode("utf-8-sig"))
    except UnicodeDecodeError: return json.loads(b.decode("cp1252"))


def abrir(rutas=None, caso=None):
    """Sin argumentos abre el ejemplo. rutas: lista de archivos CSV o Excel. caso: el contenido de un caso.json."""
    antes = dict(_D)
    try: return _abrir(rutas, caso)
    except Exception: _D.clear(); _D.update(antes); _limpia(); raise          # si el archivo no se puede leer, sigue la cartera que ya estaba


def _abrir(rutas, caso):
    _D.clear(); _limpia()
    if caso is not None: return _abrir_caso(caso)
    if rutas:
        d, avisos = lectura.leer(rutas); _D.update(d=d, nombre=d.pop("nombre", ""), precio=d.pop("precio", None), avisos=avisos, propio=True)
    else:
        d, _ = ejemplo.genera(); _D.update(d=d, nombre="", precio=PRECIO, avisos=[], propio=False)
    _D["corte"] = d.get("corte", "2026-11"); _D["supuestos"] = {}; _D["expedientes"] = dict(revisados=0, graves=0)
    return resumen()


def _dato():
    if not _D: abrir()
    return _D


def resumen():
    D = _dato(); K = _cartera(()); K2 = _cartera(None); r = dict(
        nombre=D["nombre"], precio=D["precio"], corte=D["corte"], propio=D["propio"], avisos=D["avisos"], creditos=int(round(K["creditos"].sum())), saldo=nu.saldo(K),
        hoy=dict(vendedor=K["creditos"].sum(1).tolist(), comprobado=K2["creditos"].sum(1).tolist()), con_historial="sin_historial" not in D["avisos"] if "movimientos" in D else D["d"]["reporte"].shape[1] > 1, con_pagos=_con_pagos())
    if D.get("excluidos"): k = sum(not q["excluido"] for q in ordenantes()); D = dict(D, avisos=[x for x in D["avisos"] if not x.startswith("mismo_ordenante")] + ([f"mismo_ordenante:{k}"] if k else [])); r["avisos"] = D["avisos"]
    if "d" in D and D["propio"]:
        M = D["d"]["reporte"].shape[1] - 1; mk = _estados(_rev(None))[1]; q = {x[0] for x in mk if x[3] == "liquida"}
        r["avisos"] = D["avisos"] + ([f"historial_corto:{M + 1}"] if 1 <= M < 23 else []) + ([f"liquidados_sin_deposito:{len(q)}"] if len(q) > max(2, 0.0025 * (D["d"]["reporte"] == LIQ).any(1).sum()) else [])
        g = saltos(); r["avisos"] = r["avisos"] + ([f"saltos_de_atraso:{g['creditos']}"] if g and g["creditos"] > max(5, 0.005 * len(D["d"]["reporte"])) else [])
        g = calendario(); r["avisos"] = r["avisos"] + ([f"saldo_de_mas:{g['de_mas'] * 100:.1f}"] if g and g["de_mas"] > 0.015 else [])
    r["falta"] = "sin_historial" if not r["con_historial"] else "solo_sobrevivientes" if "solo_sobrevivientes" in r["avisos"] else "sin_pagos" if not r["con_pagos"] else None      # sin esto no hay precio
    if "d" in D: r["meses"] = int(D["d"]["reporte"].shape[1] - 1); r["historicos"] = int(len(D["d"]["reporte"])); r["depositos"] = int((D["d"]["pagos"] > 0).sum())
    return r


def _con_pagos():
    D = _dato(); return bool(D.get("movimientos", {}).get("comprobado")) if "movimientos" in D else bool((D["d"]["pagos"] > 0).any())


# ------------------------------------------------------------------ del historial a la matriz, una vez por revisión
def _limpia():
    for f in (_estados, _cartera, _conteo, _recupera, _economias, _lista): f.cache_clear()


def _rev(revisa):
    """None = todas las revisiones. () = se le cree al vendedor. (60,) = solo las mejoras desde 60 días."""
    if revisa is None: return (0, 30, 60, 90)
    return tuple(sorted(int(x) for x in revisa))


def _del(rev):
    """Los archivos con los que se hace la cuenta. La del vendedor lleva todos los depósitos, también los que se excluyeron."""
    d = _dato()["d"]; return d if rev or "todos" not in d else dict(d, pagos=d["todos"])


@functools.lru_cache(None)
def _estados(rev):
    d = _del(rev); return nu.cotejar(d, tuple(x // 30 for x in rev)) if rev and _con_pagos() else (d["reporte"], [])


@functools.lru_cache(None)
def _cartera(revisa):
    D = _dato(); rev = _rev(revisa)
    if "movimientos" in D: return D["carteras"]["comprobado" if rev and _con_pagos() else "vendedor"]
    return nu.cartera(D["d"], _estados(rev)[0][:, -1])


@functools.lru_cache(None)
def _conteo(revisa):
    D = _dato(); rev = _rev(revisa)
    if "movimientos" in D: return np.array(D["movimientos"]["comprobado" if rev and _con_pagos() else "vendedor"], float)
    v = _estados(rev)[0]; M = v.shape[1] - 1
    return nu.contar(v, _del(rev), max(1, M - VENTANA + 1), fe=0 not in rev) if M else np.array(REFERENCIA, float)


@functools.lru_cache(None)
def _recupera(revisa):
    D = _dato(); x = (D["recupera"] or {}).get("comprobado" if _rev(revisa) and _con_pagos() else "vendedor") if "movimientos" in D else nu.recuperacion(_estados(_rev(revisa))[0], _del(_rev(revisa))) if D["d"]["reporte"].shape[1] > 1 else None
    return x if x else nu.SUPUESTOS["recupera"]


def _sup(revisa=None, **k):
    S = dict(nu.SUPUESTOS, recupera=_recupera(revisa)); S.update(_dato()["supuestos"]); S.update({a: b for a, b in k.items() if b is not None and a in S})
    if isinstance(S["costo"], (int, float)): S["costo"] = [x * S["costo"] for x in nu.SUPUESTOS["costo"]]      # un número es cuántas veces el costo de base
    return S


def _piezas(revisa, **k):
    t = None if revisa is None else tuple(revisa); return _cartera(t), nu.matriz(_conteo(t)), _sup(t, **k)


def _neto(F, i=0): return F["cobro"][i] - F["costo"][i]


# ------------------------------------------------------------------ expedientes
def limite(revisados, graves, confianza=0.95):
    """Hasta qué porcentaje de fallas graves podría tener toda la cartera, con esa confianza (Clopper-Pearson, un lado)."""
    n, k = int(revisados), int(graves)
    if n <= 0 or k >= n: return 1.0 if n > 0 else 0.0
    def cola(p):                             # probabilidad de ver k o menos
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p)) for i in range(k + 1))
    a, b = 1e-9, 1 - 1e-9
    for _ in range(60):
        m = (a + b) / 2
        if cola(m) > 1 - confianza: a = m
        else: b = m
    return (a + b) / 2


# ------------------------------------------------------------------ valuar
def valuar(precio=None, tasa=None, revisa=None, golpe=None, meses_recesion=None, traspaso=None, sanos=None, costo=None, comision=None, recupera=None, revisados=None, graves=None, quedan=0, gastos=None, administra=None):
    """Todo lo que cambia al mover un control. Montos en pesos; tasas anuales como fracción. quedan: meses que pasan del corte a la firma si el vendedor se queda esa cobranza; el valor es el del día de la firma. gastos: abogados, revisión, avisos y cambio de sistema; se restan de lo que se puede pagar y bajan el rendimiento."""
    D = _dato(); precio = precio or D["precio"]; G = _gastos(gastos); luego = lambda S: (1 + nu.mensual(S["tasa"])) ** float(quedan or 0); ex = D["expedientes"]; revisados = ex["revisados"] if revisados is None else revisados; graves = ex["graves"] if graves is None else graves
    k = dict(tasa=tasa, recesion_golpe=golpe, traspaso=traspaso, sanos=sanos, comision=comision, recupera=recupera, administra=administra); k["costo"] = costo; k["recesion_meses"] = None if meses_recesion is None else [4, 3 + int(meses_recesion)]
    if (graves or 0) > (revisados or 0): raise ValueError("graves_de_mas")
    malo, techo = (graves / revisados, limite(revisados, graves)) if revisados else (0.0, 0.0); out = {}
    for nombre, rv in (("vendedor", ()), ("comprobado", revisa)):
        K, P, S = _piezas(rv, **k); F = nu.proyectar(K, P, S); R = nu.proyectar(K, P, S, golpe=nu.recesion(S)); s = 1 - malo if nombre == "comprobado" else 1.0
        for X in (F, R): X["cobro"], X["costo"] = X["cobro"] * _mios(quedan, X["cobro"].shape[1]), X["costo"] * _mios(quedan, X["cobro"].shape[1])
        entero = float(nu.valor(F, S["tasa"])[0]) * luego(S); v, w = entero * s - G, float(nu.valor(R, S["tasa"])[0]) * luego(S) * s - G; n, m = _neto(F) * s, _neto(R) * s; h = int(np.flatnonzero(n > n.max() * 1e-5).max()) + 1 if n.max() > 0 else 1
        out[nombre] = dict(valor=v, recesion=w, neto=n[:h], neto_recesion=m[:h], cobro=F["cobro"][0][:h] * s, cobro_recesion=R["cobro"][0][:h] * s, incumple=float(F["estados"][0, -1, CAS] / max(1, F["estados"][0, 0].sum())),
                           rinde=nu.rendimiento(n, precio + G, quedan or 0) if precio else None, rinde_recesion=nu.rendimiento(m, precio + G, quedan or 0) if precio else None, matriz=P[:6], movimientos=_conteo(None if rv is None else tuple(rv)))
    c = out["comprobado"]; t = S["tasa"]; b, r = c["valor"], c["recesion"]
    out.update(precio=precio, gastos=G, tasa=t, tasa_mensual=nu.mensual(t), saldo=nu.saldo(K), supuestos=S, sobra=b - precio if precio else None, despues_de_isr=dict(exigido=nu.despues_de_isr(t), rinde=nu.despues_de_isr(c["rinde"]) if precio else None), expedientes=dict(revisados=revisados, graves=graves, falla=malo, limite=techo, descuento=entero * malo, retencion=entero * (techo - malo)),
               oferta=_oferta(min(b, precio) if precio else b, c["cobro"], c["cobro_recesion"], t, quedan or 0))
    return out


def _gastos(gastos):
    """Lo que cuesta comprar, además del precio. Si no se dice, el del caso abierto."""
    return max(0.0, float((_dato().get("gastos") if gastos is None else gastos) or 0))


def _mios(quedan, n):
    """Qué parte de la cobranza de cada mes le toca al comprador si el vendedor se queda la de los primeros meses. 1.7 son un mes completo y 70% del siguiente."""
    return np.clip(np.arange(1, n + 1) - float(quedan or 0), 0, 1)


PARTE, MESES_OFERTA = 0.7, 24            # al vendedor le tocan 70 centavos de cada peso que se cobre de más en dos años


def _oferta(valor, cobro, recesion, t, quedan=0):
    """Dos pagos que juntos valen lo mismo que la cartera comprobada, o lo que piden si es menos. El segundo es una parte de lo que se cobre arriba de lo que daría una recesión.
    La parte es menor a uno para que al comprador siempre le convenga cobrar el siguiente peso."""
    meta, piso = float(cobro[:MESES_OFERTA].sum()), float(recesion[:MESES_OFERTA].sum()); k = PARTE * max(0.0, meta - piso); c = valor - k / (1 + t) ** ((MESES_OFERTA - quedan) / 12)
    return dict(vale=valor, cierre=c, contingente=k, suma=c + k, meta=meta, piso=piso, parte=PARTE, meses=MESES_OFERTA)


def que_cuesta(tasa=None, **k):
    """Cuánto quita al valor cada cosa que puede salir mal, una por una."""
    K, P, S = _piezas(None, tasa=tasa, **k); F = nu.proyectar(K, P, S); n = _neto(F); i = nu.mensual(S["tasa"]); v = float(nu.valor(F, S["tasa"])[0]); T = dict(S, traspaso=0.3, sanos=0.1); g = concentracion(tasa=tasa, columna="patron", maximo=3); g = [x for x in g if x["grupo"] not in SIN_PATRON][:1]
    X = dict(S, sanos=0.1)
    return dict(si_falla_10_por_ciento_de_los_sanos_dos_meses=v - float(nu.valor(nu.proyectar(K, P, X), S["tasa"])[0]), el_vendedor_se_queda_un_mes_de_cobranza=float(n[0] / (1 + i)), dos_meses=float(n[0] / (1 + i) + n[1] / (1 + i) ** 2), al_cambiar_quien_cobra_fallan_10_por_ciento_de_los_sanos_dos_meses_y_se_pierde_30_por_ciento_de_las_mejoras_cuatro=v - float(nu.valor(nu.proyectar(K, P, T), S["tasa"])[0]), recesion=v - float(nu.valor(nu.proyectar(K, P, S, golpe=nu.recesion(S)), S["tasa"])[0]), el_patron_mas_grande_deja_de_pagar=dict(patron=g[0]["grupo"], parte_del_saldo=g[0]["parte"], quita=g[0]["si_deja"]) if g else None)


def salidas(precio=None, tasa=None, gastos=None, **k):
    """Dos maneras de cerrar sin pagar de más, y cuánto rinde cada una con y sin recesión: partir el precio en dos pagos, o dejarle al vendedor los créditos con prórroga y pagar los demás al mismo precio por peso de deuda (igual). de_mas es lo que ese precio pasa del máximo por el resto (valor)."""
    v = valuar(precio=precio, tasa=tasa, gastos=gastos, **k); c, o, G, precio = v["comprobado"], v["oferta"], v["gastos"], v["precio"]; s = 1 - v["expedientes"]["falla"]; g, mr = k.get("golpe"), k.get("meses_recesion"); k = {a: b for a, b in k.items() if a in nu.SUPUESTOS}
    if g is not None: k["recesion_golpe"] = g                                    # valuar() les dice de otro modo a la recesión y a su duración
    if mr is not None: k["recesion_meses"] = [4, 3 + int(mr)]
    def dos(neto, cobro):                    # el segundo pago sale de lo que de verdad se cobró
        x = np.array(neto, float); x = np.append(x, np.zeros(max(0, o["meses"] - len(x)))); y = float(np.clip(o["parte"] * (np.sum(cobro[:o["meses"]]) - o["piso"]), 0, o["contingente"])); x[o["meses"] - 1] -= y; return dict(segundo=y, rinde=nu.rendimiento(x, o["cierre"] + G))
    tope = c["valor"]; r = dict(contado=dict(precio=tope, rinde=nu.rendimiento(c["neto"], tope + G), recesion=nu.rendimiento(c["neto_recesion"], tope + G)), dos_pagos=dict(cierre=o["cierre"], base=dos(c["neto"], c["cobro"]), recesion=dos(c["neto_recesion"], c["cobro_recesion"])))
    K, P, S = _piezas(None, tasa=tasa, **k); t = nu.saldo(K); A = dict(K, pesos=K["pesos"].copy(), creditos=K["creditos"].copy()); A["pesos"][:, PRO] = 0; A["creditos"][PRO] = 0; fuera = int(round(K["creditos"][PRO].sum())); a = nu.saldo(A)
    if not fuera or a <= 0: return dict(r, sin_prorroga=None)
    F, R = nu.proyectar(A, P, S), nu.proyectar(A, P, S, golpe=nu.recesion(S)); w = float(nu.valor(F, S["tasa"])[0]) * s - G; igual = precio * a / t if precio else None
    return dict(r, sin_prorroga=dict(fuera=fuera, debe_fuera=t - a, vale_fuera=tope - w, saldo=a, valor=w, igual=igual, de_mas=max(0.0, igual - w) if precio else None, rinde=nu.rendimiento(_neto(F) * s, igual + G) if precio else None, recesion=nu.rendimiento(_neto(R) * s, igual + G) if precio else None))


def escalera(tasa=None, **k):
    """El valor con cada revisión por separado y con todas, para ver cuál cambia la decisión."""
    o = {}
    for nombre, rv in (("vendedor", ()), ("30", (30,)), ("60", (60,)), ("90", (90,)), ("todas", None)):
        K, P, S = _piezas(rv, tasa=tasa, **k); o[nombre] = float(nu.valor(nu.proyectar(K, P, S), S["tasa"])[0])
    return o


def por_estado(revisa=None, **k):
    """Cuánto vale hoy cada peso de capital, según el atraso del crédito. La cartera es la suma."""
    K, P, S = _piezas(revisa, **k); o = []; S0 = dict(S, costo=[0] * 6)
    for e in range(6):
        x = dict(tasas=K["tasas"], pesos=np.zeros_like(K["pesos"]), creditos=np.zeros_like(K["creditos"])); x["pesos"][:, e] = K["pesos"][:, e]; x["creditos"][e] = K["creditos"][e]; s = nu.saldo(x)
        if s <= 0: o.append(None); continue
        o.append(dict(estado=ESTADOS[e], creditos=float(x["creditos"].sum()), saldo=s, valor=float(nu.valor(nu.proyectar(x, P, S), S["tasa"])[0]), recesion=float(nu.valor(nu.proyectar(x, P, S, golpe=nu.recesion(S)), S["tasa"])[0])))
    return o


# ------------------------------------------------------------------ mil economías
@functools.lru_cache(8)
def _economias(revisa, clave, veces):
    K, P, S = _piezas(revisa, **json.loads(clave)); return nu.economias(K, P, S, veces)


def economias(precio=None, cierre=None, contingente=None, meta=None, piso=None, tasa=None, revisa=None, veces=1000, falla=0.0, quedan=0, gastos=None, **k):
    """Cada economía da un valor. Compara pagar todo hoy con pagar una parte al cierre y el resto al mes 24, según lo cobrado."""
    D = _dato(); precio = precio or D["precio"]; G = _gastos(gastos); k = {a: b for a, b in dict(k, tasa=tasa).items() if b is not None}; rv = None if revisa is None else tuple(revisa); E = _economias(rv, json.dumps(k, sort_keys=True), int(veces)); S = _sup(rv, **k); t = S["tasa"]
    v = E["valor"]; cobro = E["cobro"]
    if quedan: g = _mios(quedan, cobro.shape[1]); v = v - (E["neto"] * (1 - g) * (1 + nu.mensual(t)) ** -np.arange(1.0, len(g) + 1)).sum(1); v = v * (1 + nu.mensual(t)) ** float(quedan); cobro = cobro * g
    neto = E["neto"] * (_mios(quedan, cobro.shape[1]) if quedan else 1) * (1 - falla); v = v * (1 - falla) - G; o = dict(pierde=float((neto.sum(1) < precio + G).mean()) if precio else None, valor=np.sort(v), centro=float(np.median(v)), p5=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)), gana=float((v >= precio).mean()) if precio else None, precio=precio, tasa=t)
    if cierre:
        a = cobro[:, :MESES_OFERTA].sum(1) * (1 - falla); y = np.clip((a - piso) / max(1.0, meta - piso), 0, 1) * contingente; paga = cierre + y / (1 + t) ** ((MESES_OFERTA - (quedan or 0)) / 12); o["oferta"] = dict(gana=float((v >= paga - 1).mean()), pago=float(np.mean(cierre + y)), completo=float((y >= contingente - 1).mean()), p5=float(np.percentile(v - paga, 5)))
        w = float(np.mean(paga)); o["mismo"] = dict(precio=w, gana=float((v >= w).mean()), p5=float(np.percentile(v - w, 5)))        # pagar de contado lo mismo que cuesta en promedio la oferta
        if not precio: return o
        o["contado"] = dict(gana=o["gana"], p5=float(np.percentile(v - precio, 5)), pago=float(precio)); o["sobra_contado"], o["sobra_oferta"] = np.round(np.sort(v - precio)), np.round(np.sort(v - paga))
    return o


# ------------------------------------------------------------------ cotejo con el banco
def _marcas(revisa=None):
    """Las mejoras que el banco no explica. La de un crédito que se liquidó con otro pasa al nuevo, que es el que sigue vivo."""
    d = _dato()["d"]; c = d["creditos"]; o = []; cli, ab = np.asarray(c["cliente"]), np.asarray(c["abre"])
    for i, m, a, t, f in _estados(_rev(revisa))[1]:
        if t == "renovacion": o += [(int(j), m, a, "nace", f) for j in np.flatnonzero((cli == cli[i]) & (ab == m)) if j != i]
        if t != "referencia": o.append((i, m, a, t, f))
    return o


def _vivos(d): u = d["reporte"][:, -1]; return (u >= 0) & (u < LIQ) & (np.asarray(d["creditos"]["saldo"], float) > 0)


def cotejo(revisa=None, maximo=60):
    """Cuántas veces el vendedor reportó una mejora y en cuántas llegó el dinero, en los últimos doce meses."""
    D = _dato(); d = D.get("d")
    if d is None or not _con_pagos(): return dict(renglones=[], casos=[], sin_dinero=0.0)
    r = d["reporte"]; M = r.shape[1] - 1; m0 = max(1, M - VENTANA + 1); v, marcas = _estados(_rev(revisa)); paga = np.isin(v[:, m0:M + 1], (AC, AC + 10)); filas = []; viv = _vivos(d); folio = d["creditos"]["folio"]; s = np.asarray(d["creditos"]["saldo"], float)
    for a in (D30, D60, D90):
        A, B = r[:, m0 - 1:M], r[:, m0:M + 1]; x = [q for q in marcas if q[1] >= m0 and q[2] == a]; mej = (A == a) & (B == AC); con = int((mej & paga).sum()); sin = int(mej.sum()) - con      # también falta el dinero de quien ya contaba como vencido por una prórroga anterior
        filas.append(dict(atraso=a * 30, veces=int((A == a).sum()), mejora=con + sin, sin_dinero=sin, con_dinero=con, credito_nuevo=sum(q[3] == "renovacion" for q in x), pide=float(np.mean([q[4] for q in x if q[3] == "prorroga"] or [0.0])), siguen=[int(((A == a) & (B == j)).sum()) for j in range(8)]))
    casos = sorted(([dict(folio=_txt(folio[i]), mes=int(m - M), atraso=int(a * 30), tipo=t, faltan=float(f), saldo=float(s[i])) for i, m, a, t, f in _marcas(revisa) if a and viv[i] and t != "liquida"]), key=lambda q: -q["saldo"])
    return dict(renglones=filas, casos=casos[:maximo], total=len({q["folio"] for q in casos}), saldo=sum({q["folio"]: q["saldo"] for q in casos}.values()), liquidados=len({q[0] for q in marcas if q[3] == "liquida"}), referencia=sum(q[3] == "referencia" for q in marcas), sueltos=len(d.get("sueltos", [])), sueltos_pesos=float(sum(x for _, x in d.get("sueltos", []))))


def _txt(x): return x.item() if hasattr(x, "item") else x


def expediente(folio, revisa=None):
    """Mes por mes: lo que venció, lo que reportó el vendedor, lo que entró al banco y el atraso que queda al comprobarlo."""
    d = _dato()["d"]; f = np.asarray(d["creditos"]["folio"]); i = int(np.flatnonzero(f.astype(str) == str(folio))[0]); v, marcas = _estados(_rev(revisa)); r, p, c = d["reporte"], d["pagos"], d["creditos"]; M = r.shape[1] - 1
    ms = [dict(mes=m - M, reporte=int(r[i, m]), comprobado=int(v[i, m]) % 10, deposito=float(p[i, m])) for m in range(M + 1) if r[i, m] >= 0]
    return dict(folio=_txt(f[i]), mensualidad=float(c["mensualidad"][i]), saldo=float(c["saldo"][i]), pendientes=int(c["pendientes"][i]), segmento=_txt(c["segmento"][i]) if "segmento" in c else "", meses=ms, marcas=[dict(mes=m - M, atraso=int(a * 30), tipo=t, faltan=float(x)) for k, m, a, t, x in sorted([q for q in _marcas(revisa) if q[0] == i] + [q for q in marcas if q[0] == i and q[3] == "referencia"], key=lambda q: q[1])])


def tipico():
    """El crédito que abre la página: estaba en 60 días, amaneció al corriente sin un peso en el banco, pagó unos meses y volvió a fallar."""
    d = _dato()["d"]; r, p, c = d["reporte"], d["pagos"], d["creditos"]; M = r.shape[1] - 1; m_ = np.asarray(c["mensualidad"], float); mejor = None
    for i, m, a, t, f in _estados(_rev(None))[1]:
        if t != "prorroga" or a != D60 or not M - 9 <= m <= M - 6 or r[i, M] not in (D30, D60) or c["abre"][i] > m - 8 or m < 6: continue
        antes = r[i, m - 5:m + 1].tolist(); luego = (p[i, m + 1:M + 1] > 0).sum()
        if antes[:3] != [0, 0, 0] or antes[3:] != [1, 2, 0] or p[i, m - 1:m + 1].sum() or p[i, m - 2]: continue
        nota = abs(c["saldo"][i] - 25000) / 25000 + abs(luego - 4) * 0.3 + (c["segmento"][i] != "Empleado") * 0.2 + (c["pendientes"][i] < 8) * 0.8 + (r[i, M] != D60) * 0.3
        if mejor is None or nota < mejor[0]: mejor = (nota, i)
    return expediente(c["folio"][mejor[1]]) if mejor else None


# ------------------------------------------------------------------ un punto por crédito
@functools.lru_cache(None)
def _lista(maximo=4000):
    """Los créditos vivos que se dibujan. Si son más de 'maximo' se toma uno de cada tantos."""
    D = _dato(); d = D.get("d")
    if d is None:                            # de un caso.json solo se sabe cuántos hay en cada estado
        N = _cartera(None)["creditos"]; cada = max(1, math.ceil(N.sum() / maximo)); e, q = np.nonzero(np.round(N / cada) >= 1); k = np.round(N / cada)[e, q].astype(int); e, q = np.repeat(e, k), np.repeat(q, k); return dict(i=None, v=e, c=e, q=q, cada=cada)
    v, c = _estados(())[0][:, -1], _estados(_rev(None))[0][:, -1]; i = np.flatnonzero((v >= 0) & (v < LIQ)); cada = max(1, math.ceil(len(i) / maximo)); i = i[::cada]
    return dict(i=i, v=v[i], c=np.where((c[i] >= 0) & (c[i] < LIQ), c[i], v[i]), q=np.clip(np.asarray(d["creditos"]["pendientes"])[i], 1, nu.QMAX), cada=cada)


def puntos(maximo=4000):
    L = _lista(int(maximo)); D = _dato(); d = D.get("d"); o = dict(cada=L["cada"], vendedor="".join(map(str, L["v"].tolist())), comprobado="".join(map(str, L["c"].tolist())), folio=None, grupos={}, mejoras=[])
    if d is None: return o
    i, c = L["i"], d["creditos"]; s = np.asarray(c["saldo"], float)[i]; o.update(folio=[_txt(x) for x in np.asarray(c["folio"])[i]], saldo=np.round(s).astype(int).tolist()); marcas = [q for q in _marcas() if q[3] != "liquida"]; malos = {q[0] for q in marcas}; o["sospecha"] = "".join("1" if x in malos else "0" for x in i.tolist())
    for g in ("segmento", "patron", "lugar", "canal", "excepcion"):
        if g not in c: continue
        x = np.asarray(c[g]).astype(str)[i]; u, inv = np.unique(x, return_inverse=True); p = np.bincount(inv, s); orden = [k for k in np.argsort(-p, kind="stable") if u[k] not in ("", "0")]; tope = orden[:7]; de = {k: a for a, k in enumerate(tope)}; o["grupos"][g] = dict(nombres=[str(u[k]) for k in tope], otros=len(orden) > 7 or any(z in ("", "0") for z in u), de="".join(str(de.get(k, 7)) for k in inv.tolist()))
    if _con_pagos():                         # cada mejora que reportó el vendedor en el último año, con dinero o sin él
        r = d["reporte"]; M = r.shape[1] - 1; m0 = max(1, M - VENTANA + 1); paga = np.isin(_estados(_rev(None))[0], (AC, AC + 10)); f = np.asarray(c["folio"])
        for a in (D30, D60, D90):
            k, m = np.nonzero((r[:, m0 - 1:M] == a) & (r[:, m0:M + 1] == AC)); o["mejoras"] += [[_txt(f[x]), a * 30, int(paga[x, y + m0]), int(y + m0 - M)] for x, y in zip(k.tolist(), m.tolist())]
    return o


def futuro(meses=36, golpe=0.0, maximo=4000, precio=None, **k):
    """La cartera después de comprarla, crédito por crédito, con la matriz comprobada. Cada mes es un texto con el estado de cada punto. La cobranza es la que espera la cuenta."""
    L = _lista(int(maximo)); K, P, S = _piezas(None, recesion_golpe=golpe or None, **k); meses = int(meses); R = nu.recesion(S) if golpe else None; F = nu.proyectar(K, P, S, golpe=R); e, q = L["c"].astype(int).copy(), L["q"].astype(int).copy(); g = np.random.Generator(np.random.PCG64(10)); o = ["".join(map(str, e.tolist()))]
    for t in range(1, meses + 1):
        T = nu.mover(P, R(t), S)[0] if R else P; u = g.random(len(e)); j = np.minimum((u[:, None] >= np.cumsum(T[np.minimum(e, 7)], 1)).sum(1), 7); viv = e < LIQ
        paga = np.where((e <= VEN) & (j <= D90), np.maximum(0, e + 1 - j), np.where((e == PRO) & ((j == PRO) | (j == AC)), 1, 0)); q = np.where(viv, q - paga, q); j = np.where(viv & (paga > 0) & (q <= 0), LIQ, j); e = np.where(viv, j, e); o.append("".join(map(str, e.tolist())))
    return dict(estados=o, cobrado=np.concatenate([[0.0], np.cumsum(_neto(F)[:meses])]), cada=L["cada"])


# ------------------------------------------------------------------ quién hizo el depósito
def ordenantes():
    """Quienes depositaron por diez clientes o más sin ser su patrón. Puede ser el propio vendedor pagando para que un crédito se vea sano."""
    D = _dato(); d = D.get("d"); X = {} if d is None else d.get("ordenantes") or {}
    def tarde(L):
        r = d["reporte"]; z = [(1 <= r[i, m - 1] <= VEN or 1 <= r[i, m] <= VEN) * x for i, m, x in L if m > 0]; return float(sum(z) / max(1.0, sum(x for _, m, x in L if m > 0)))
    M = 0 if d is None else d["reporte"].shape[1]
    return sorted([dict(nombre=o, depositos=len(L), creditos=len({q[0] for q in L}), pesos=float(sum(q[2] for q in L)), desde=_fecha(min(q[1] for q in L) - M + 1), a_atrasados=round(tarde(L), 3), excluido=o in D.get("excluidos", [])) for o, L in X.items()], key=lambda x: -x["pesos"])


def tocados():
    """Cuántos créditos vivos traen dinero que no puso el cliente: los que recibieron depósitos de un ordenante excluido y los que nacieron para liquidar otro atrasado. Un crédito que está en los dos grupos se cuenta una vez."""
    D = _dato(); d = D.get("d")
    if d is None or not _con_pagos(): return None
    s = np.asarray(d["creditos"]["saldo"], float); v = _vivos(d); a = np.zeros(len(s), bool); b = a.copy()
    for o in D.get("excluidos", []): a[[q[0] for q in d["ordenantes"][o]]] = True
    b[[q[0] for q in _marcas() if q[3] == "nace"]] = True; a &= v; b &= v; x = a | b
    return dict(con_depositos_excluidos=int(a.sum()), liquidaron_a_un_atrasado=int(b.sum()), sin_repetir=int(x.sum()), deben=float(s[x].sum()), parte_del_saldo=float(s[x].sum() / s[v].sum()))


def excluir(nombres):
    """Quita de los pagos el dinero de esos ordenantes, o lo regresa, y vuelve a cotejar."""
    D = _dato(); d = D["d"]; d.setdefault("todos", d["pagos"].copy()); antes = set(D.get("excluidos", [])); ahora = {x for x in nombres if x in (d.get("ordenantes") or {})}
    for o, z in [(o, -1) for o in ahora - antes] + [(o, 1) for o in antes - ahora]:
        for i, a, x in d["ordenantes"][o]: d["pagos"][i, a] = max(0.0, d["pagos"][i, a] + z * x)
    D["excluidos"] = sorted(ahora); _limpia(); return resumen()


# ------------------------------------------------------------------ qué habría que creer
def creer(precio=None, tasa=None, gastos=None, **k):
    """Mueve un solo supuesto hasta que el precio dé el rendimiento exigido, y lo compara con lo que se comprobó."""
    D = _dato(); G = _gastos(gastos); precio = (precio or D["precio"]) + G; K, P, S = _piezas(None, tasa=tasa, **k); val = lambda Q, s=S: float(nu.valor(nu.proyectar(K, Q, s), s["tasa"])[0]); o = []

    def busca(f, a, b, hoy):
        """a: el extremo que más sube el valor. Regresa None si ni así alcanza."""
        if f(hoy) >= precio: return hoy
        if f(a) < precio: return None
        x, y, fx, fy = hoy, a, f(hoy) - precio, f(a) - precio        # el valor es casi recto en cada supuesto: bastan unos pasos de secante
        for _ in range(30):
            m = x - fx * (y - x) / (fy - fx); fm = f(m) - precio
            if abs(fm) < 500: return m
            if fm < 0: x, fx, fy = m, fm, fy * 0.6
            else: y, fy, fx = m, fm, fx * 0.6
        return m

    def cura(e):
        def f(x):
            Q = P.copy(); r = [j for j in range(8) if j != AC]; s = Q[e, r].sum()
            if s > 0: Q[e, r] *= (1 - x) / s
            Q[e, AC] = x; return val(Q)
        return f

    def falla(e, j):
        def f(x):
            Q = P.copy(); r = [a for a in range(8) if a != j]; Q[e, r] *= (1 - x) / Q[e, r].sum(); Q[e, j] = x; return val(Q)
        return f
    o.append(dict(que="cura60", hoy=P[D60, AC], pide=busca(cura(D60), 0.98, 0, P[D60, AC]), vendedor=nu.matriz(_conteo(()))[D60, AC]))
    if P[PRO, VEN] > 0: o.append(dict(que="prorroga", hoy=P[PRO, VEN], pide=busca(falla(PRO, VEN), 0.0, 1, P[PRO, VEN]), vendedor=None))
    o.append(dict(que="atraso", hoy=P[AC, D30], pide=busca(falla(AC, D30), 0.0, 1, P[AC, D30]), vendedor=nu.matriz(_conteo(()))[AC, D30]))
    o.append(dict(que="tasa", hoy=S["tasa"], pide=nu.rendimiento(_neto(nu.proyectar(K, P, S)), precio), vendedor=None))
    return dict(precio=precio - G, tasa=S["tasa"], valor=val(P) - G, renglones=o)


# ------------------------------------------------------------------ qué tan buena es la matriz
def comprobar(tasa=None):
    D = _dato(); K, P, S = _piezas(None, tasa=tasa); C = _conteo(None); o = dict(error=float(nu.error_matriz(K, C, S)), azar=float(nu.azar_clientes(K, P, S)))
    d = D.get("d")
    if d is None: return dict(o, fuera=D.get("fuera"))
    M = d["reporte"].shape[1] - 1
    h = min(12, M // 2); w = min(12, M - h); cubre = d.get("cubre")
    antes = d["reporte"][:, M - h]; antes = (antes >= 0) & (antes < LIQ); dudoso = np.asarray(d["creditos"].get("dudoso", np.zeros(len(antes), bool)), bool)[antes].mean() if antes.any() else 1.0
    if M >= 18 and _con_pagos() and (cubre is None or cubre[M - h - w + 1:].all()) and dudoso <= 0.1:          # si la mitad de los de entonces ya no está en la lista, no se sabe cuánto debían
        f = {}
        for n, rv in (("vendedor", ()), ("comprobado", None)):
            x = nu.fuera_de_muestra(d, _estados(_rev(rv))[0], M - h, _sup(rv), w, _estados(_rev(None))[1], rv == ()); f[n] = x["proyecta"]; f["cobrado"] = x["cobrado"]
        o["fuera"] = f; v = _estados(_rev(None))[0]; o["estable"] = ji_cuadrada([nu.contar(v, d, a, a + 5) for a in range(M - 11, M, 6)])
    o["incumple"] = incumplimiento(nu.matriz(C)); o["memoria"] = memoria()
    g = concentracion(tasa=tasa); o["por_tipo"] = float(sum(x["valor"] for x in g)) if len(g) > 1 and abs(sum(x["parte"] for x in g) - 1) < 1e-6 else None
    return o


def destinos(meses=24, revisa=()):
    """De los clientes que hoy están al corriente, qué parte dejará de pagar, qué parte termina y qué parte sigue pagando. Con () usa el reporte del vendedor."""
    t = None if revisa is None else tuple(revisa); q = _cartera(t)["creditos"][AC]
    if q.sum() <= 0: return None
    return dict(nu.destinos(q, nu.matriz(_conteo(t)), int(meses)), meses=int(meses), creditos=float(q.sum()), mensualidades=float((np.arange(len(q)) * q).sum() / q.sum()), por_estado=nu.matriz(_conteo(t))[:4, AC].tolist())


def perdida_esperada(revisa=None, meses=nu.HORIZONTE, **k):
    """De los créditos vivos, cuántos terminan de pagar, cuántos no y cuánto capital se pierde. Con () usa el reporte del vendedor.
    Cuenta como pérdida todo crédito que está vencido o que llegará a estarlo, aunque después se recupere una parte. 'pierde' ya resta lo que se recupera; no resta el gasto de cobranza ni trae los pesos a valor de hoy."""
    K, P, S = _piezas(revisa, **k); return nu.perdida(K, P, S, int(meses))


# ------------------------------------------------------------------ cómo se aprobaron, cómo se cobran y qué papeles tienen
def originacion(tasa=None):
    """Cómo se aprobaron los créditos. Para cada canal y para los que entraron con excepción: cuántos son, cuántos cayeron a 90 días o más en su primer año y cuánto vale cada peso que deben."""
    d = _dato().get("d")
    if d is None: return _dato().get("originacion")
    c = d["creditos"]
    if "excepcion" not in c and "canal" not in c: return None
    v = _estados(_rev(None))[0]; ab = np.asarray(c["abre"]); M = v.shape[1] - 1; hoy = _vivos(d); s = np.asarray(c["saldo"], float); nuevos = np.isin(np.arange(len(ab)), [q[0] for q in _marcas() if q[3] == "nace"]); k = (ab >= 1) & (ab + 12 <= M) & ~nuevos
    cae = np.zeros(len(ab), bool)
    for m in range(1, 13): i = np.flatnonzero(k); x = v[i, ab[i] + m]; cae[i] |= ((x >= D90) & (x <= PRO)) | (x == CAS) | (x == PRO + 10)
    def grupo(g): return dict(creditos=int((hoy & g).sum()), saldo=float(s[hoy & g].sum()), parte=float((hoy & g).sum() / max(1, hoy.sum())), medidos=int((k & g).sum()), cae=float(cae[k & g].mean()) if (k & g).sum() >= 30 else None)
    o = dict(creditos=int(hoy.sum())); limpio = lambda x: np.array([str(z).strip() if str(z).strip() not in SIN_PATRON else "" for z in np.asarray(x)])
    if "excepcion" in c:
        e = limpio(c["excepcion"]); d2 = dict(d, creditos=dict(c, _exc=np.where(e == "", "politica", "excepcion"))); val = {x["grupo"]: x["por_peso"] for x in _concentra(d2, tasa, "_exc", 2, None)}
        o["politica"] = dict(grupo(e == ""), por_peso=val.get("politica")); o["excepcion"] = dict(grupo(e != ""), por_peso=val.get("excepcion")); o["tipos"] = sorted((dict(grupo(e == t), tipo=t) for t in sorted(set(e[hoy])) if t), key=lambda x: -x["creditos"])
    if "canal" in c:
        n = limpio(c["canal"]); o["canales"] = sorted((dict(grupo(n == t), canal=t, excepciones=float((e[hoy & (n == t)] != "").mean()) if "excepcion" in c else None) for t in sorted(set(n[hoy])) if t), key=lambda x: -x["creditos"])
    return o


POCAS = 10                               # con menos de 10 llamadas y ninguna respuesta todavía no se sabe si se puede cobrar; con 10 o más, no aparece


def _contacto(llamadas, contactos):
    """contesta: ya respondió alguna vez. sin_buscar: casi no le han llamado. no_contesta: lo han buscado y nunca respondió."""
    n, k = np.asarray(llamadas, float), np.asarray(contactos, float); return np.where(k > 0, "contesta", np.where(n < POCAS, "sin_buscar", "no_contesta"))


def cobrabilidad():
    """Los vencidos de hoy según las llamadas que ya se les hicieron, y qué pasó con los vencidos parecidos que ya se cerraron: con arreglo o castigados."""
    d = _dato().get("d")
    if d is None: return _dato().get("cobrabilidad")
    c = d["creditos"]
    if "llamadas" not in c or "contactos" not in c: return None
    r, p = d["reporte"], d["pagos"]; g = _contacto(c["llamadas"], c["contactos"]); s = np.asarray(c["saldo"], float); hoy = _vivos(d) & (r[:, -1] == VEN); m_ = np.asarray(c["mensualidad"], float); debe = m_ * nu.capital(np.maximum(1, np.asarray(c["pendientes"], float)), nu.con_iva(c) / 12); o = []
    i, m = np.nonzero((r[:, :-1] == VEN) & ((r[:, 1:] == LIQ) | (r[:, 1:] == CAS))); arreglo = r[i, m + 1] == LIQ; pago = np.minimum(np.where(arreglo, p[i, m + 1], 0), debe[i])
    for t in ("contesta", "sin_buscar", "no_contesta"):
        a, b = hoy & (g == t), g[i] == t
        if a.any() or b.any(): o.append(dict(grupo=t, creditos=int(a.sum()), saldo=float(s[a].sum()), llamadas=float(np.asarray(c["llamadas"])[a].mean()) if a.any() else 0.0, cerrados=int(b.sum()), arreglo=float(arreglo[b].mean()) if b.sum() >= 20 else None, por_peso=float(pago[b].sum() / debe[i][b].sum()) if b.sum() >= 20 else None))
    return dict(vencidos=int(hoy.sum()), saldo=float(s[hoy].sum()), grupos=o)


def lugares_cobranza():
    """Cada vencido de hoy: cuántas llamadas se le hicieron, cuántas contestó y cuánto debe. Para dibujarlos."""
    d = _dato().get("d")
    if d is None or not {"llamadas", "contactos"} <= set(d["creditos"]): return []
    c = d["creditos"]
    i = np.flatnonzero(_vivos(d) & (d["reporte"][:, -1] == VEN)); g = _contacto(c["llamadas"], c["contactos"]); return [dict(folio=_txt(c["folio"][j]), llamadas=int(c["llamadas"][j]), contactos=int(c["contactos"][j]), saldo=float(c["saldo"][j]), grupo=str(g[j])) for j in i]


def papeles(tasa=None, **k):
    """Los expedientes que se abrieron. grave: con esa falta no se puede cobrar en un juicio, o el crédito no existe. leve: se arregla antes del cierre.
    descuento es lo que valen los créditos con falta grave si toda la cartera falla igual que la muestra; limite, hasta dónde podría llegar con 95% de confianza.
    graves_incompletos son los que ya tienen una falta grave y les falta revisar algún documento: no entran en la proporción, y su recompra se pide igual."""
    d = _dato().get("d"); e = d.get("expedientes") if d else None
    if d is None: return _dato().get("papeles")
    s = d.get("sin_terminar") or dict(graves=[], distintas=[]); aparte = {}      # las dos listas salen solo si hay algo que decir
    if s["graves"]: aparte.update(graves_incompletos=len(s["graves"]), folios_graves_incompletos=[_txt(f) for f, _ in s["graves"]], incompletos=[[_txt(f), [int(y) for y in x]] for f, x in s["graves"]])
    if s["distintas"]: aparte.update(folios_repetidos_distintos=[_txt(f) for f in s["distintas"]])
    if not e: return dict(revisados=0, graves=0, documentos=[dict(documento=x) for x in s["documentos"]], **aparte) if aparte else None
    n = len(e["folio"]); docs = [x for x in e if x != "folio"]; X = np.array([np.asarray(e[x], int) for x in docs]); grave, leve = (X == 2).any(0), (X == 1).any(0) & ~(X == 2).any(0); v = valuar(tasa=tasa, revisados=n, graves=int(grave.sum()), **k)
    return dict(revisados=n, graves=int(grave.sum()), leves=int(leve.sum()), completos=int(n - grave.sum() - leve.sum()), documentos=[dict(documento=x, bien=int((X[j] == 0).sum()), leve=int((X[j] == 1).sum()), grave=int((X[j] == 2).sum())) for j, x in enumerate(docs)], folios=[_txt(x) for x in e["folio"]], folios_graves=[_txt(e["folio"][i]) for i in np.flatnonzero(grave)], malos=[[_txt(e["folio"][i]), X[:, i].tolist()] for i in [*np.flatnonzero(grave), *np.flatnonzero(leve)]], falla=v["expedientes"]["falla"], limite=v["expedientes"]["limite"], descuento=v["expedientes"]["descuento"], retencion=v["expedientes"]["retencion"], tope=v["comprobado"]["valor"], creditos=int(round(grave.mean() * _cartera(None)["creditos"].sum())), **aparte)


def saltos():
    """El atraso sube un escalón por mes. Un crédito que pasa de 30 días a vencido, o que se castiga sin haber vencido, delata un historial mal armado o fechas movidas."""
    d = _dato().get("d")
    if d is None: return _dato().get("saltos")
    if d["reporte"].shape[1] < 2: return None
    r = d["reporte"]; a, b = r[:, :-1], r[:, 1:]; viv = (a >= 0) & (a <= VEN); brinca = viv & (b >= 0) & (b <= VEN) & (b > a + 1); antes = viv & (b == CAS) & (a < VEN); i = np.flatnonzero((brinca | antes).any(1)); return dict(creditos=int(len(i)), brincan=int(brinca.sum()), castigados_antes=int(antes.sum()), movimientos=int((viv & (b >= 0)).sum()), folios=[_txt(d["creditos"]["folio"][j]) for j in i[:15]])


def sin_regla(tasa=None, gastos=None, **k):
    """Lo que valdría la cartera si fallar después de una prórroga contara como un atraso de 30 días cualquiera. Mide cuánto pesa esa regla. Si se quitaron los depósitos de un tercero no hay prórrogas: el atraso es el de las mensualidades que pagó cada cliente."""
    D = _dato(); d = D.get("d")
    if d is None: return D.get("sin_regla")
    if not _con_pagos() or d["reporte"].shape[1] < 2: return None
    v, _ = nu.cotejar(d, cae=None if D.get("excluidos") else D30); M = v.shape[1] - 1; S = _sup(None, tasa=tasa, **k); S["recupera"] = nu.recuperacion(v, d) or S["recupera"]
    return dict(valor=float(nu.valor(nu.proyectar(nu.cartera(d, v[:, -1]), nu.matriz(nu.contar(v, d, max(1, M - VENTANA + 1))), S), S["tasa"])[0]) - (D.get("gastos", 0) if gastos is None else gastos))


def recaidas(espera=6):
    """La regla que más pesa: quien falla después de una prórroga cuenta como vencido. Aquí está qué hicieron después los que fallaron hace 'espera' meses o más."""
    d = _dato().get("d")
    if d is None: return _dato().get("recaidas")
    if not _con_pagos(): return None
    v = _estados(_rev(None))[0]; v = np.where(v >= 10, v - 10, v); M = v.shape[1] - 1; o = dict(fallaron=0, retomaron=0, liquidaron=0, castigados=0, siguen_vencidos=0)
    for i in np.flatnonzero(((v[:, :-1] == PRO) & (v[:, 1:] == VEN)).any(1)):
        m = int(np.flatnonzero((v[i, :-1] == PRO) & (v[i, 1:] == VEN))[0]) + 1; x = v[i, m + 1:]; x = x[x >= 0]
        if m > M - espera: continue
        o["fallaron"] += 1; o["retomaron" if np.isin(x, (AC, D30, D60, D90, PRO)).any() else "liquidaron" if (x == LIQ).any() else "castigados" if (x == CAS).any() else "siguen_vencidos"] += 1
    return o


def incumplimiento(P, meses=12):
    """Probabilidad de caer en vencido dentro de doce meses desde cada atraso. Sirve para comparar la matriz con la fórmula pública de la CNBV."""
    Q = P.copy(); Q[VEN] = 0; Q[VEN, VEN] = 1; o = []
    for i in (AC, D30, D60, D90, PRO):
        x = np.zeros(8); x[i] = 1
        for _ in range(meses): x = x @ Q
        o.append(float(x[VEN]))
    return o


def memoria():
    """La cadena supone que solo importa el atraso de hoy. Compara cada cuánto se atrasa quien acaba de ponerse al corriente y quien lleva seis meses o más pagando."""
    D = _dato(); d = D.get("d")
    if d is None or d["reporte"].shape[1] < 13: return None
    v = _estados(_rev(None))[0]; M = v.shape[1] - 1; n = np.zeros((2, 2))
    for m in range(max(7, M - VENTANA + 1), M + 1):
        i = (v[:, m - 1] == AC) & (v[:, m] >= 0) & (v[:, m] < LIQ); h = v[:, m - 7:m - 1]; malo = ((h >= D30) & (h < LIQ)); recien = i & malo[:, -3:].any(1); sano = i & (h == AC).all(1); b = v[:, m] == D30
        n += [[(recien & b).sum(), recien.sum()], [(sano & b).sum(), sano.sum()]]
    return dict(recien=float(n[0, 0] / max(1, n[0, 1])), sano=float(n[1, 0] / max(1, n[1, 1])), casos=[int(n[0, 1]), int(n[1, 1])])


def ji_cuadrada(tablas):
    """¿Es la misma matriz en los dos semestres? Compara los conteos renglón por renglón. Regresa el estadístico y sus grados de libertad."""
    A = np.array(tablas); T = A.sum(0); x = g = 0
    for i in range(6):
        js = np.flatnonzero(T[i] >= 10)
        if len(js) < 2: continue
        n = A[:, i, js].sum(1); p = T[i, js] / T[i, js].sum(); e = n[:, None] * p; x += ((A[:, i, js] - e) ** 2 / np.maximum(e, 1e-9)).sum(); g += (len(js) - 1) * (len(A) - 1)
    return dict(ji2=float(x), grados=int(g), normal=float((x - g) / max(1, 2 * g) ** 0.5))


# ------------------------------------------------------------------ quién debe
def concentracion(tasa=None, columna="segmento", maximo=6, revisa=None):
    """Parte del saldo y valor por cada peso de capital, con la matriz propia de cada grupo cuando tiene movimientos suficientes."""
    D = _dato(); d = D.get("d")
    if d is None and columna == "patron": return D.get("patrones") or []
    if d is None or columna not in d["creditos"]: return []
    return _concentra(d, tasa, columna, maximo, revisa)


def _concentra(d, tasa, columna, maximo, revisa):
    v = _estados(_rev(revisa))[0]; c = d["creditos"]; g = np.asarray(c[columna]).astype(str); hoy = (v[:, -1] >= 0) & (v[:, -1] < LIQ); s = np.asarray(c["saldo"], float); S = _sup(None, tasa=tasa); M = v.shape[1] - 1; T = s[hoy].sum(); o = []; Pt = nu.matriz(_conteo(None if revisa is None else tuple(revisa)))
    for k in sorted(set(g[hoy]), key=lambda x: -s[hoy & (g == x)].sum())[:maximo]:
        i = g == k; dd = dict(d, creditos={a: np.asarray(b)[i] for a, b in c.items()}, reporte=d["reporte"][i], pagos=d["pagos"][i]); C = nu.contar(v[i], dd, max(1, M - VENTANA + 1)); K = nu.cartera(dd, v[i, -1]); sal = nu.saldo(K); propia = C[D60].sum() >= 100; P = nu.matriz(C) if propia else Pt
        val = float(nu.valor(nu.proyectar(K, P, S), S["tasa"])[0]); rec = float(nu.valor(nu.proyectar(K, P, S, golpe=nu.recesion(S)), S["tasa"])[0]); caido = dict(tasas=K["tasas"], pesos=np.zeros_like(K["pesos"]), creditos=np.zeros_like(K["creditos"])); caido["pesos"][:, VEN] = K["pesos"].sum(1); caido["creditos"][VEN] = K["creditos"].sum(0); o.append(dict(si_deja=val - float(nu.valor(nu.proyectar(caido, P, S), S["tasa"])[0]), saldo=sal, grupo=k, parte=float(s[hoy & i].sum() / T), creditos=int((hoy & i).sum()), por_peso=val / sal, valor=val, pierde=val - rec, propia=bool(propia), atraso=float(P[AC, D30])))
    return o


def cosechas(meses=12):
    """De los créditos que se otorgaron en cada semestre, cuántos debían 90 días o más antes de cumplir un año. Si los nuevos caen más, el historial no los describe."""
    d = _dato().get("d")
    if d is None: return _dato().get("cosechas") or []
    r, ab = d["reporte"], np.asarray(d["creditos"]["abre"]); M = r.shape[1] - 1; v = _estados(_rev(None))[0]; o = []
    if M < meses + 1: return []
    fin = _fecha(-M); y0, m0 = map(int, fin.split("-")); mes = y0 * 12 + m0 - 1 + ab; sem = mes // 6; k = (ab >= 1) & (ab + meses <= M)
    nuevos = np.isin(np.arange(len(ab)), [q[0] for q in _marcas() if q[3] == "nace"]); k &= ~nuevos
    for s in sorted(set(sem[k].tolist())):
        i = np.flatnonzero(k & (sem == s))
        if len(i) < 30: continue
        j = ab[i][:, None] + np.arange(1, meses + 1); A, B = r[i[:, None], j], v[i[:, None], j]; mal = lambda X: float((((X >= D90) & (X <= VEN)) | (X == CAS)).any(1).mean())
        o.append(dict(desde=f"{s * 6 // 12}-{s * 6 % 12 + 1:02d}", creditos=int(len(i)), vendedor=mal(A), comprobado=float((((B >= D90) & (B <= PRO)) | (B == CAS) | (B == PRO + 10)).any(1).mean()) if _con_pagos() else None))
    return o


def calendario(maximo=15):
    """Créditos que hoy aparecen al corriente y deben más mensualidades de las que tocan por su apertura y su plazo. Encuentra prórrogas sin ver un solo depósito.
    'de_mas' es cuánto sobra en el saldo del crédito típico: si pasa de 1 o 2%, la columna trae algo más que capital."""
    d = _dato().get("d")
    if d is None or d["reporte"].shape[1] < 2: return None
    c = d["creditos"]; ab, pl, s, m_, r = (np.asarray(x, float) for x in (c["abre"], c["plazo"], c["saldo"], c["mensualidad"], nu.con_iva(c))); r = r / 12; q = pl - (d["reporte"].shape[1] - 1 - ab)
    if (pl == np.asarray(c["pendientes"], float)).all(): return None             # la lista no trae el plazo original
    i = np.flatnonzero(_vivos(d) & (d["reporte"][:, -1] == AC) & (ab > -900) & (pl > 0) & (m_ > 0) & (r > 0)); j = i[q[i] >= 1]
    if len(j) < 30: return None
    sobra = float(np.median(s[j] / (m_[j] * nu.capital(q[j], r[j])))); x = 1 - s[i] / sobra * r[i] / m_[i]; debe = np.where(x > 0, -np.log(np.maximum(x, 1e-9)) / np.log1p(r[i]), pl[i]); mas = np.round(debe - np.maximum(q[i], 0)).astype(int); k = np.flatnonzero(mas >= 1); k = k[np.argsort(-s[i[k]], kind="stable")]
    return dict(al_corriente=int(len(i)), deben_mensualidades_de_mas=int(len(k)), saldo=float(s[i[k]].sum()), de_mas=sobra - 1, los_mayores=[dict(folio=_txt(c["folio"][i[j]]), mensualidades_de_mas=int(mas[j]), saldo=float(s[i[j]])) for j in k[:maximo]])


# ------------------------------------------------------------------ caso.json
def caso(precio=None, **k):
    """Resumen sin datos de clientes. La app lo abre y vuelve a hacer la cuenta con él; la skill lo llena y agrega lo que encontró en los documentos."""
    D = _dato(); v = valuar(precio=precio, **k); lista = lambda K: [[float(t), e, q, round(float(K["pesos"][g, e, q]), 2), float(K["creditos"][e, q]) if g == int(np.argmax(K["pesos"][:, e, q] > 0)) else 0.0] for g, t in enumerate(K["tasas"]) for e in range(6) for q in range(nu.QMAX + 1) if K["pesos"][g, e, q] > 0]
    co = cotejo(maximo=200); pr = comprobar() if "d" in D else dict(fuera=D.get("fuera"))
    if pr.get("fuera"): pr["fuera"] = {a: [round(float(x)) for x in b] for a, b in pr["fuera"].items()}
    KV, KC = _cartera(()), _cartera(None); r = resumen(); hay = not r["falta"]
    return dict(version=VERSION, nombre=D["nombre"], corte=D["corte"], avisos=r["avisos"], moneda="MXN", precio_pedido=v["precio"], gastos=v["gastos"], sin_regla=sin_regla(gastos=v["gastos"], **{a: b for a, b in k.items() if a in nu.SUPUESTOS}), recaidas=recaidas(), supuestos={a: b for a, b in v["supuestos"].items()}, cartera=dict(vendedor=lista(KV), comprobado=lista(KC) if _con_pagos() else None),
                creditos=dict(vendedor=[float(x) for x in KV["creditos"].sum(1)], comprobado=[float(x) for x in KC["creditos"].sum(1)]), movimientos=dict(vendedor=_conteo(()).tolist(), comprobado=_conteo(None).tolist() if _con_pagos() else None), recupera=dict(vendedor=float(_recupera(())), comprobado=float(_recupera(None))), expedientes=dict(revisados=v["expedientes"]["revisados"], graves=v["expedientes"]["graves"]),
                cotejo=dict(renglones=co["renglones"], casos=co["casos"]), fuera=pr.get("fuera"), patrones=concentracion(tasa=k.get("tasa"), columna="patron", maximo=4), cosechas=cosechas(), originacion=originacion(k.get("tasa")), cobrabilidad=cobrabilidad(), papeles=_sin_folios(papeles(**{a: b for a, b in k.items() if a not in ("revisados", "graves")})), saltos=saltos(), perdida_esperada=dict(vendedor=perdida_esperada(()), comprobado=perdida_esperada(None) if _con_pagos() else None), entrevistas=D.get("entrevistas", []), hallazgos=D.get("hallazgos", []), peticiones=D.get("peticiones", []),
                resultado=dict(valor_vendedor=v["vendedor"]["valor"], valor=v["comprobado"]["valor"], valor_recesion=v["comprobado"]["recesion"], rinde=v["comprobado"]["rinde"], rinde_recesion=v["comprobado"]["rinde_recesion"], oferta=v["oferta"]) if hay else None)


def _sin_folios(x):
    """Los expedientes revisados sin decir de quién son."""
    return {k: y for k, y in x.items() if k not in ("folios", "folios_graves", "malos", "folios_graves_incompletos", "incompletos", "folios_repetidos_distintos")} if x else x


def _sin_valor(x, quita=True):
    """Lo mismo sin lo que vale cada peso, para cuando todavía no hay precio."""
    if not quita: return x
    return {k: _sin_valor(y) for k, y in x.items() if k != "por_peso"} if isinstance(x, dict) else [_sin_valor(y) for y in x] if isinstance(x, list) else x


def _abrir_caso(c):
    if isinstance(c, str): c = json.loads(c)
    if c.get("version") != VERSION: raise ValueError("caso.json de otra versión")
    def arma(L, n):
        t = sorted({x[0] for x in L}); X = np.zeros((len(t), 6, nu.QMAX + 1)); N = np.zeros((6, nu.QMAX + 1))
        for a, e, q, p, k in L: X[t.index(a), int(e), int(q)] += p; N[int(e), int(q)] += k
        if N.sum() == 0:                     # varias tasas: el número de créditos se reparte según los pesos de cada estado
            W = X.sum(0); N = W / np.maximum(W.sum(1, keepdims=True), 1e-9) * np.array(n)[:, None]
        return dict(tasas=np.array(t), pesos=X, creditos=N)
    m = c["movimientos"]; k = c["cartera"]; _D.update(nombre=c.get("nombre", ""), precio=c.get("precio_pedido"), gastos=c.get("gastos") or 0, sin_regla=c.get("sin_regla"), recaidas=c.get("recaidas"), avisos=list(c.get("avisos", [])), propio=True, corte=c.get("corte", ""), movimientos=dict(vendedor=m["vendedor"], comprobado=m.get("comprobado") or None), recupera=c.get("recupera"), fuera=c.get("fuera"), patrones=c.get("patrones"), cosechas=c.get("cosechas"), renglones=c.get("cotejo", {}),
              carteras=dict(vendedor=arma(k["vendedor"], c["creditos"]["vendedor"]), comprobado=arma(k.get("comprobado") or k["vendedor"], c["creditos"]["comprobado"])), supuestos={a: b for a, b in c.get("supuestos", {}).items() if a in nu.SUPUESTOS and a != "recupera"}, expedientes=dict(dict(revisados=0, graves=0), **c.get("expedientes", {})))
    for a in ("entrevistas", "hallazgos", "peticiones"): _D[a] = c.get(a, [])
    for a in ("originacion", "cobrabilidad", "papeles", "saltos"): _D[a] = c.get(a)
    return dict(resumen(), gastos=_D["gastos"], entrevistas=_D["entrevistas"], hallazgos=_D["hallazgos"], peticiones=_D["peticiones"], cotejo=_D["renglones"], fuera=_D["fuera"], supuestos=_D["supuestos"], expedientes=_D["expedientes"])


# Matriz de referencia, para quien solo trae la foto de hoy y ningún historial: la del ejemplo, ya comprobada. Se avisa en pantalla.
REFERENCIA = [[35539, 1388, 0, 0, 0, 2, 543, 0], [628, 256, 753, 0, 0, 56, 0, 0], [88, 53, 101, 64, 0, 537, 0, 0], [3, 1, 3, 2, 22, 30, 0, 1], [0, 0, 0, 0, 3697, 2, 261, 248], [0, 0, 0, 0, 500, 3222, 0, 0]]


def _fecha(k):
    """El mes que está k meses antes del corte, como 2026-06."""
    a, m = map(int, (_dato()["corte"] or "2026-11").split("-")); x = a * 12 + m - 1 + int(k); return f"{x // 12}-{x % 12 + 1:02d}"


def muestra(carpeta):
    abrir(); return lectura.escribir(_dato()["d"], carpeta)


def muestra_texto():
    """Los CSV de ejemplo, para bajarlos desde la app y ver qué columnas hacen falta."""
    import os, tempfile
    d, _ = ejemplo.genera(); t = tempfile.mkdtemp(); return {os.path.basename(x): open(x, encoding="utf-8").read() for x in lectura.escribir(d, t)}


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    import argparse
    p = argparse.ArgumentParser(description="Valúa una cartera de crédito. Sin archivos usa la de ejemplo."); p.add_argument("archivos", nargs="*"); p.add_argument("--precio", type=float); p.add_argument("--tasa", type=float); p.add_argument("--revisados", type=int); p.add_argument("--graves", type=int); p.add_argument("--caso"); p.add_argument("--muestra"); p.add_argument("--sortea", type=int); p.add_argument("--semilla", type=int); p.add_argument("--por-atraso", action="store_true", help="cuánto vale cada $100 según el atraso"); p.add_argument("--muestra-vencida", action="store_true", help="cuáles de los expedientes revisados son de créditos ya vencidos"); p.add_argument("--firma", help="día en que se firma, si el vendedor se queda lo cobrado desde el corte: 2027-01-22"); p.add_argument("--gastos", type=float, default=None, help="lo que cuesta comprar además del precio: abogados, revisión, avisos, cambio de sistema"); p.add_argument("--costo", type=float, help="pesos al mes por cada crédito al corriente; los atrasados suben en la misma proporción"); p.add_argument("--comision", type=float, help="parte de lo que se recupera de un vencido que se queda quien cobra: 0.18"); p.add_argument("--administra", type=float, help="parte de toda la cobranza que se queda quien cobra, con su IVA: 0.1624"); p.add_argument("--traspaso", type=float); p.add_argument("--sanos", type=float); p.add_argument("--expediente"); p.add_argument("--excluir", action="append", help="no cuenta los depósitos de ese ordenante; se puede repetir"); p.add_argument("--detalle", action="store_true")
    a = p.parse_args()
    if a.muestra: print("\n".join(muestra(a.muestra))); raise SystemExit
    if len(a.archivos) == 1 and a.archivos[0].endswith(".json"): r = abrir(caso=_lee_json(a.archivos[0]))
    else:
        try: r = abrir(a.archivos or None)
        except ValueError as x:
            que = dict(falta_creditos="No encontré la tabla de créditos. Necesita folio, saldo o mensualidad, y días de atraso", falta_folio="La tabla de créditos no trae folio", falta_saldo_mensualidad="La tabla de créditos necesita saldo y mensualidad, o las mensualidades que faltan", falta_atraso="Falta el atraso de hoy o el historial").get(str(x))
            if not que and str(x).startswith("cifra_ilegible:"): c_, a_, n_ = str(x)[15:].split("|"); raise SystemExit(f"En la columna «{c_}» no se pudo leer {'una cifra' if n_ == '1' else n_ + ' cifras'}, como «{a_}». Corrige el archivo en una copia y vuelve a correr el comando.\n\nCould not read {'one figure' if n_ == '1' else n_ + ' figures'} in the “{c_}” column, such as “{a_}”. Fix it in a copy of the file and run the command again.")
            if not que: raise
            raise SystemExit(que + ". Cambia los encabezados en una copia y vuelve a correr. Estas son las columnas que vi:\n" + "\n".join("  " + " | ".join(q) for q in lectura.VISTAS))
    for x, y in (("tasa", a.tasa), ("costo", a.costo and [round(z * a.costo / nu.SUPUESTOS["costo"][0], 2) for z in nu.SUPUESTOS["costo"]]), ("comision", a.comision), ("administra", a.administra)):
        if y is not None: _D["supuestos"][x] = y
    if a.excluir:
        hay = [q["nombre"] for q in ordenantes()]; mal = [x for x in a.excluir if x not in hay]
        if mal: raise SystemExit(f"No encontré a {', '.join(mal)} entre quienes pagan por diez clientes o más: {', '.join(hay) or 'nadie. Revisa que haya leído el historial y que los pagos traigan el ordenante'}")
        r = excluir(a.excluir); print("Sin los depósitos de", ", ".join(a.excluir))
    a.quedan = 0
    if a.firma:
        import calendar
        y, w, dia = map(int, a.firma.split("-")); c0 = r["corte"].split("-"); a.quedan = max(0.0, (y - int(c0[0])) * 12 + w - int(c0[1]) - 1 + dia / calendar.monthrange(y, w)[1])
    if (a.graves or 0) > (a.revisados or 0): raise SystemExit("Hay más expedientes graves que revisados. Corrige --revisados y --graves")
    v = valuar(precio=a.precio, tasa=a.tasa, revisados=a.revisados, graves=a.graves, quedan=a.quedan, traspaso=a.traspaso, sanos=a.sanos, gastos=a.gastos); m = lambda x: "-" if x is None else f"${x / 1e6:,.2f} M"; q = lambda x: "-" if x is None else f"{x * 100:.1f}%"
    print(f"Créditos {r['creditos']:,}  capital {m(r['saldo'])}  precio pedido {m(v['precio'])}"); [print("AVISO", x) for x in r["avisos"]]
    previo = r["falta"]
    if previo: print("TODAVÍA NO HAY UN PRECIO. " + dict(sin_historial="Falta el historial: sin él la cuenta usaría los porcentajes de una cartera inventada", solo_sobrevivientes="El historial solo trae créditos vivos y esconde a los que dejaron de pagar. Pide la base completa", sin_pagos="Faltan los depósitos con su folio: sin ellos la cuenta le creería todo al vendedor")[previo])
    else:
        dia = f"el día de la firma, {a.firma}" if a.quedan else "a la fecha de corte"
        print(f"Vale con lo que reporta el vendedor {m(v['vendedor']['valor'])}\nVale con los depósitos              {m(v['comprobado']['valor'])}\nVale con recesión                   {m(v['comprobado']['recesion'])}")
        if v["precio"]: print(f"A ese precio rinde {q(v['comprobado']['rinde'])}; con recesión {q(v['comprobado']['rinde_recesion'])}")
        i_ = v["despues_de_isr"]; ec = economias(precio=v["precio"], tasa=a.tasa, quedan=a.quedan, gastos=a.gastos, traspaso=a.traspaso, sanos=a.sanos, falla=v["expedientes"]["falla"]); al = economias(precio=v["comprobado"]["valor"], tasa=a.tasa, quedan=a.quedan, gastos=a.gastos, traspaso=a.traspaso, sanos=a.sanos, falla=v["expedientes"]["falla"])
        if v["gastos"]: print(f"Los tres ya restan {m(v['gastos'])} de gastos de la compra")
        if v["precio"]: print(f"De mil economías, a ese precio pierde dinero en {ec['pierde'] * 1000:.0f} y gana menos de {q(v['tasa'])} en {1000 - ec['gana'] * 1000:.0f}")
        print(f"Si paga el precio máximo, {m(v['comprobado']['valor'])}, gana menos de {q(v['tasa'])} en {1000 - al['gana'] * 1000:.0f} de mil. Es lo más que puede pagar, no la primera oferta")
        print(f"Con ISR de 30%, {q(v['tasa'])} al año queda en {q(i_['exigido'])}" + (f" y {q(v['comprobado']['rinde'])}, en {q(i_['rinde'])}" if v["precio"] else ""))
        print(f"Contraoferta: {m(v['oferta']['cierre'])} al cierre y, en {_fecha(24)}, {v['oferta']['parte']:.0%} de lo que se haya cobrado arriba de {m(v['oferta']['piso'])} de {_fecha(1)} a {_fecha(24)}, hasta {m(v['oferta']['contingente'])}. Los dos pagos juntos valen {m(v['oferta']['vale'])} {dia}")
        if a.quedan: print(f"Son valores del {a.firma}, día de la firma, y ya quitan {a.quedan:.1f} meses de cobranza que el vendedor se queda desde el corte")
    if a.expediente: x = expediente(a.expediente); print(json.dumps(dict(x, meses=[dict(q, mes=_fecha(q["mes"])) for q in x["meses"]], marcas=[dict(q, mes=_fecha(q["mes"])) for q in x["marcas"]]), ensure_ascii=False, default=float))
    if "d" in _dato() and not a.quedan and not previo: print(f"Si el vendedor se queda un mes de cobranza después del corte, vale {m(v['comprobado']['valor'] - que_cuesta(tasa=a.tasa)['el_vendedor_se_queda_un_mes_de_cobranza'])}")
    if a.por_atraso and not previo: [print(x["estado"], round(100 * x["valor"] / x["saldo"])) for x in por_estado(tasa=a.tasa) if x]
    if a.muestra_vencida: print("Ya vencidos en la muestra:", " ".join(str(_txt(f)) for f in ((_dato().get("d") or {}).get("expedientes") or {}).get("folio", []) if expediente(f)["meses"][-1]["comprobado"] == VEN) or "ninguno")
    if a.sortea and "d" not in _dato(): print("Para sortear hacen falta los archivos: el caso guardado no trae la lista de folios")
    elif a.sortea:
        import random
        z = random.SystemRandom().randrange(10 ** 6) if a.semilla is None else a.semilla; F = [_txt(x) for x in np.asarray(_dato()["d"]["creditos"]["folio"])[_vivos(_dato()["d"])]]; print("Folios al azar, con --semilla", z, "salen los mismos:", " ".join(map(str, random.Random(z).sample(F, min(a.sortea, len(F))))))
    if a.detalle:
        o, pr, ec = v["oferta"], comprobar(), None; ec = economias(gastos=a.gastos, traspaso=a.traspaso, sanos=a.sanos, falla=v["expedientes"]["falla"], precio=v["precio"], cierre=o["cierre"], contingente=o["contingente"], meta=o["meta"], piso=o["piso"], tasa=a.tasa, quedan=a.quedan); co = cotejo(maximo=15); s12 = lambda x: round(float(np.sum(x))); limpio = lambda L: [{k: x[k] for k in x if k in ("grupo", "parte", "creditos")} for x in L] if previo else L      # sin precio no se enseña ningún valor
        print(json.dumps(dict(creditos_por_estado=dict(estados=["al corriente", "30", "60", "90", "vencido", "prorroga"], vendedor=r["hoy"]["vendedor"], comprobado=r["hoy"]["comprobado"]), cotejo_doce_meses=co["renglones"], depositos_sin_folio=dict(cuantos=co.get("sueltos"), pesos=co.get("sueltos_pesos"), completan_una_mensualidad=co.get("referencia")), liquidados_sin_deposito=[dict(folio=_txt(_dato()["d"]["creditos"]["folio"][x[0]]), mes=_fecha(x[1] - _dato()["d"]["reporte"].shape[1] + 1)) for x in _estados(_rev(None))[1] if x[3] == "liquida"] if "d" in _dato() and r["con_pagos"] else None, calendario=calendario(), creditos_por_revisar=dict(total=co.get("total"), saldo=co.get("saldo"), los_mayores=[dict(q, mes=_fecha(q["mes"])) for q in co["casos"]]), mismo_ordenante="sin dato" if "sin_ordenante" in r["avisos"] or not r["con_pagos"] else ordenantes(), creditos_tocados=tocados(), patrones=[dict(x, grupo="sin patrón" if x["grupo"] in SIN_PATRON else x["grupo"]) for x in limpio(concentracion(columna="patron", maximo=4))], tipos_de_cliente=limpio(concentracion()), cosechas=cosechas(), cosechas_a_seis_meses=cosechas(6), que_puede_salir_mal=que_cuesta(tasa=a.tasa) if "d" in _dato() and not previo else None,
            perdida_esperada=None if previo else dict(segun_el_vendedor=perdida_esperada(()), con_los_depositos=perdida_esperada(None)), saltos_en_el_historial=saltos(), como_se_aprobaron=_sin_valor(originacion(a.tasa), previo), vencidos_por_llamadas=_sin_valor(cobrabilidad(), previo), expedientes_revisados=None if previo else papeles(tasa=a.tasa, gastos=a.gastos, quedan=a.quedan, traspaso=a.traspaso, sanos=a.sanos),
            recaidas=recaidas(), sin_la_regla_de_prorroga=None if previo else sin_regla(tasa=a.tasa, gastos=a.gastos, traspaso=a.traspaso, sanos=a.sanos), de_los_que_hoy_estan_al_corriente=None if previo else dict(segun_el_vendedor=destinos(), con_los_depositos=destinos(revisa=None)), margen_del_valor=None if previo else dict(historial=round(pr["error"], -4), azar=round(pr["azar"], -4), junto=round((pr["error"] ** 2 + pr["azar"] ** 2) ** .5, -4)), despues_de_isr=None if previo else v["despues_de_isr"], gastos_de_la_compra=v["gastos"],
            prueba_doce_meses={k: s12(x) for k, x in pr["fuera"].items()} if pr.get("fuera") and not previo else None, que_tendrias_que_creer=creer(precio=v["precio"], tasa=a.tasa, gastos=a.gastos)["renglones"] if v["precio"] and not previo else None, de_mil_economias=None if previo else dict(ganan_de_contado=None if ec["gana"] is None else round(ec["gana"] * 1000), pierden_dinero=None if ec["pierde"] is None else round(ec["pierde"] * 1000), ganan_menos_si_pagas_el_tope=round(1000 - al["gana"] * 1000), ganan_con_oferta=round(ec["oferta"]["gana"] * 1000), p5=round(ec["p5"]), p95=round(ec["p95"])), maneras_de_cerrar=None if previo or a.quedan else salidas(precio=v["precio"], tasa=a.tasa, gastos=a.gastos, revisados=a.revisados, graves=a.graves, traspaso=a.traspaso, sanos=a.sanos), expedientes={k: x for k, x in v["expedientes"].items() if not previo or k in ("revisados", "graves", "falla", "limite")}, oferta=None if previo else o), ensure_ascii=False, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else float(x)))
    if a.caso:
        json.dump(caso(precio=a.precio, tasa=a.tasa, gastos=a.gastos, revisados=a.revisados, graves=a.graves, traspaso=a.traspaso, sanos=a.sanos), open(a.caso, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o)); print("Escribí", a.caso)
