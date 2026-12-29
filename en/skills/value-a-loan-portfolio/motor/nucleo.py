# -*- coding: utf-8 -*-
"""La cuenta: del historial a la matriz, y de la matriz al precio.

Precio = sum_t  pi0 · P^(t-1) · c / (1+i)^t

  pi0   pesos de mensualidad en cada estado hoy. El estado es la pareja (atraso, mensualidades por pagar).
  P     matriz de transición de un mes al siguiente.
  c     lo que se espera cobrar en el mes, menos lo que cuesta cobrarlo, desde cada estado.
  i     tasa mensual que equivale al rendimiento anual exigido: (1 + anual)^(1/12) - 1.

En una recesión P cambia de un mes a otro, y P^(t-1) es el producto de las matrices de cada mes.

La regla del dinero. Entre estados de atraso y contando mensualidades completas acumuladas:
  mensualidades pagadas = las que debía + 1 - las que debe ahora.
No vale para vencido, prórroga ni liquidado, que llevan su propia cuenta.
"""
import numpy as np

AC, D30, D60, D90, VEN, PRO, LIQ, CAS = range(8)
QMAX = 72                                   # mensualidades por pagar, tope
HORIZONTE = 96                              # meses que corre la cuenta
MALOS = {AC: (D30,), D30: (D60, PRO), D60: (D90, PRO), D90: (VEN, PRO), PRO: (VEN,)}   # lo que empeora con la economía

SUPUESTOS = dict(
    tasa=0.24,                              # rendimiento anual que exige el comprador
    costo=[40.0, 85.0, 150.0, 220.0, 70.0, 95.0],   # pesos al mes por crédito vivo, según su estado
    comision=0.25,                          # comisión sobre lo que se recupera de un vencido
    administra=0.0,                         # parte de toda la cobranza que se queda quien cobra, con su IVA
    recupera=0.35,                          # parte del capital que paga un vencido al arreglarse, si el historial no la dice
    sensibilidad=0.35,                      # cuánto mueve la economía los atrasos (desviación del logaritmo de los momios)
    memoria=0.92,                           # cuánto se parece la economía de un mes a la del anterior
    recesion_golpe=2.0,                     # tamaño de la recesión, en desviaciones de la economía
    recesion_meses=[4, 15],                 # del mes 4 al 15 después de la compra
    traspaso=0.0,                           # parte de las mejoras que se pierde mientras la cobranza cambia de manos
    traspaso_meses=4,
    sanos=0.0,                              # parte de los clientes al corriente que falla cada mes porque cambió la cuenta o la forma de pagar
    sanos_meses=2,
)


def capital(q, r):
    """Capital que falta, medido en mensualidades, cuando quedan q por pagar a la tasa mensual r."""
    q = np.asarray(q, float); r = np.asarray(r, float)
    return np.where(r > 1e-9, (1 - (1 + r) ** -q) / np.where(r > 1e-9, r, 1), q)


def con_iva(c):
    """La tasa con la que se calculó cada mensualidad: la del contrato, o esa más IVA si la mensualidad lo trae."""
    return np.asarray(c.get("pide", c["tasa"]), float)


def mia(c):
    """Qué parte de cada mensualidad le queda al dueño del crédito. Es toda, salvo que traiga IVA de los intereses, que se entrega al SAT."""
    if "pide" not in c: return 1.0
    q = np.where(np.asarray(c["pendientes"], float) > 0, c["pendientes"], np.maximum(1, np.asarray(c["plazo"], float))); return capital(q, con_iva(c) / 12) / capital(q, np.asarray(c["tasa"], float) / 12)


def mensual(anual):
    return (1 + anual) ** (1 / 12) - 1


# ------------------------------------------------------------------ del historial a los estados
def cotejar(d, revisa=(AC, D30, D60, D90), cae=VEN):
    """Vuelve a correr el atraso de cada crédito con el dinero que entró al banco.

    d: creditos (cliente, abre, mensualidad), reporte [crédito, mes] con el atraso que dijo el vendedor,
       pagos [crédito, mes] en pesos y sueltos [(mes, monto)] sin referencia.
    revisa: desde qué atraso se comprueban las mejoras. Con () se le cree todo al vendedor.
    cae: a dónde va quien tiene prórroga y falla un pago. Vencido, salvo que se quiera medir cuánto pesa esa regla. Con None no hay prórrogas y el atraso sale solo del dinero.
    Regresa los estados comprobados y la lista de mejoras sin dinero."""
    r, p, c = d["reporte"], d["pagos"], d["creditos"]
    n, M = r.shape; m_ = np.asarray(c["mensualidad"], float); revisa = tuple(revisa)
    if not revisa: return r.copy(), []
    cubre = d.get("cubre"); cubre = np.ones(M, bool) if cubre is None else cubre
    v = np.full((n, M), -1, np.int8); v[:, 0] = r[:, 0]; cuenta = np.zeros(n); marcas = []; seguidas = np.zeros(n, int)
    # crédito nuevo que liquida otro atrasado del mismo cliente, el mismo mes
    renueva = np.zeros((n, M), bool); nace = np.zeros((n, M), bool); cli = np.asarray(c["cliente"]).astype(np.int64); abre = np.asarray(c["abre"])
    for m in range(1, M):
        sale = (r[:, m] == LIQ) & (r[:, m - 1] >= D30) & (r[:, m - 1] <= VEN) & np.isin(r[:, m - 1], revisa + ((VEN,) if D90 in revisa else ()))
        nuevo = (abre == m) & np.isin(cli, cli[sale]); renueva[:, m] = sale & np.isin(cli, cli[nuevo]); nace[:, m] = nuevo
    hay = "pendientes" in c and "tasa" in c; debe = m_ * capital(c["pendientes"], con_iva(c) / 12) if hay else np.zeros(n); dudoso = np.broadcast_to(np.asarray(c.get("dudoso", not hay), bool), (n,))
    pozo = {}; cerca = lambda x, y: y - 1 < x < y * (1 + d.get("iva", 0)) + 1      # el depósito sin folio que completa lo que falta
    for m, x in d.get("sueltos", []): pozo.setdefault(int(m), []).append(float(x))
    for m in range(1, M):
        a, b, i, j = r[:, m - 1], r[:, m], v[:, m - 1], np.full(n, -1)
        recien = (a < 0) & (b >= 0); j[recien] = np.where(nace[recien, m], PRO, b[recien])
        vivo = (i >= 0) & (i < LIQ) & (b >= 0)
        junto = cuenta + p[:, m]; pagadas = np.floor(junto / m_ + 0.05).astype(int); cuenta = np.where(vivo, np.maximum(0, junto - pagadas * m_), 0)
        if not cubre[m]:                          # sin estado de cuenta de ese mes no hay con qué comprobar: vale lo que dice el vendedor
            cuenta[:] = 0; j = np.where(vivo, np.where((i == PRO) & (b == AC), PRO, b), j); j = np.where(vivo & (i == VEN) & (b <= D90), VEN, j); x = vivo & renueva[:, m] & (i < LIQ); j[x] = PRO
            marcas += [(int(k), m, int(a[k]), "renovacion", 0.0) for k in np.flatnonzero(x)]; v[:, m] = j; v[renueva[:, m], m] = PRO + 10; continue
        fila = vivo & (i <= D90); dinero = np.clip(i + 1 - pagadas, 0, VEN); j[fila] = dinero[fila]
        # el vendedor reporta menos atraso del que explica el dinero
        falta = fila & (b < j) & (b <= D90)
        for k in np.flatnonzero(falta):
            pide = (int(i[k]) + 1 - int(b[k])) * m_[k] - junto[k]; L = pozo.get(m, [])
            h = next((x for x in L if cerca(x, pide)), None)
            if h is not None: L.remove(h); j[k] = b[k]; cuenta[k] = 0; marcas.append((int(k), m, int(a[k]), "referencia", pide)); continue
            if int(a[k]) in revisa and cae is None: continue
            if int(a[k]) in revisa: j[k] = PRO; marcas.append((int(k), m, int(a[k]), "prorroga", pide))
            else: j[k] = b[k]; cuenta[k] = 0
        x = vivo & (i == PRO); j[x] = np.where(pagadas[x] >= 1, PRO, D30 if cae is None else cae)
        for k in np.flatnonzero(x & (pagadas < 1)):
            L = pozo.get(m, []); h = next((y for y in L if cerca(y, m_[k] - junto[k])), None)
            if h is not None: L.remove(h); j[k] = PRO; marcas.append((int(k), m, int(a[k]), "referencia", m_[k] - junto[k])); cuenta[k] = 0
        x = vivo & (i == VEN); j[x] = np.where((b[x] <= D90) & (pagadas[x] >= 2), b[x], VEN)
        seguidas = np.where(x & (pagadas >= 1), seguidas + 1, 0); j[x & (j == VEN) & (seguidas >= 3)] = PRO      # tres pagos seguidos: volvió a pagar
        j = np.where(vivo & (b >= LIQ), b, j); x = vivo & renueva[:, m] & (i < LIQ); j[x] = PRO
        # un crédito liquidado también tiene que traer su dinero, en el mes o en el siguiente
        w = junto + (p[:, m + 1] if m + 1 < M else 0); final = debe <= 0; lim = np.where(final | dudoso, np.where(i == VEN, 0.15, 0.5) * m_, 0.15 * np.minimum(m_, debe)); otro = np.isin(cli, cli[abre == m])
        for k in np.flatnonzero(vivo & (b == LIQ) & ~x & (w < lim)) if AC in revisa else []:
            pide = m_[k] * (min(int(i[k]), 3) + 1 if final[k] or dudoso[k] or i[k] == VEN else 1) if final[k] or dudoso[k] or i[k] == VEN else debe[k]; L = pozo.get(m, []); h = next((y for y in L if cerca(y, pide - junto[k])), None)
            if h is not None: L.remove(h); marcas.append((int(k), m, int(a[k]), "referencia", pide - junto[k])); continue
            if otro[k]: j[k] = AC + 10 if i[k] == AC else PRO + 10; continue            # se pagó con otro crédito del mismo cliente
            j[k] = i[k] + 1 if final[k] and i[k] <= D90 else CAS; marcas.append((int(k), m, int(a[k]), "liquida", float(pide)))
        marcas += [(int(k), m, int(a[k]), "renovacion", 0.0) for k in np.flatnonzero(x)]
        v[:, m] = j; w = renueva[:, m]; v[w, m] = PRO + 10          # sale de este folio y sigue en el nuevo
    return v, marcas


def contar(v, d, desde=1, hasta=None, fe=False):
    """Cuenta los movimientos de un estado a otro, mes por mes. El último pago del calendario cuenta como estar al corriente, salvo que haya cerrado con descuento.
    Quien liquida antes con menos de lo que debe cuenta como liquidado solo en la parte que pagó. fe: creerle al vendedor sin ver el depósito."""
    p, m_ = d["pagos"], np.asarray(d["creditos"]["mensualidad"], float); C = np.zeros((6, 8)); M = v.shape[1]; hasta = M - 1 if hasta is None else hasta
    c = d["creditos"]; sabe = "pendientes" in c and "tasa" in c; hay = sabe and not fe; debe = m_ * capital(c["pendientes"], con_iva(c) / 12) * ~np.asarray(c.get("dudoso", False), bool) if sabe else np.zeros(len(m_)); cubre = d.get("cubre")
    for m in range(desde, hasta + 1):
        i, j = v[:, m - 1], np.where(v[:, m] >= 10, v[:, m] - 10, v[:, m]); k = (i >= 0) & (i < LIQ) & (j >= 0)
        quita = (debe > 0) & (p[:, m] > 0) & (p[:, m] < 0.9 * debe); ultimo = (j == LIQ) & (i <= D90) & (p[:, m] <= (i + 1.05) * m_) & ~quita; j = np.where(ultimo, AC, j); x = (j == LIQ) & (i == PRO) & (p[:, m] <= 1.6 * m_) & ~quita; j = np.where(x, PRO, j)
        np.add.at(C, (i[k], j[k]), 1)
        if hay and (cubre is None or cubre[m]):
            q = np.flatnonzero(k & (j == LIQ) & (i != VEN) & (debe > 0) & (p[:, m] > 0) & (p[:, m] < 0.9 * debe)); w = 1 - p[q, m] / debe[q]; np.add.at(C, (i[q], np.full(len(q), LIQ)), -w); np.add.at(C, (i[q], np.full(len(q), CAS)), w)
    return C


def matriz(C):
    """De conteos a probabilidades. Un renglón sin datos se queda donde está."""
    P = np.zeros((8, 8)); s = C.sum(1)
    for i in range(6):
        if s[i] > 0: P[i] = C[i] / s[i]
        else: P[i, i] = 1
    P[LIQ, LIQ] = P[CAS, CAS] = 1
    return P


def recuperacion(v, d):
    """Qué parte del capital pagan los vencidos que se arreglan, según los depósitos."""
    c, p = d["creditos"], d["pagos"]; m_ = np.asarray(c["mensualidad"], float); r = con_iva(c) / 12; num = den = 0.0; todos = 0.0; van = hay = 0
    if "pendientes" not in c: return None
    for m in range(1, v.shape[1]):
        k = (v[:, m - 1] == VEN) & (v[:, m] == LIQ) & (p[:, m] > 0) & ~np.asarray(c.get("dudoso", False)); num += p[k, m].sum(); den += (m_[k] * capital(c["pendientes"][k], r[k])).sum()
        w = (v[:, m - 1] == VEN) & (v[:, m] >= 0) & ~np.asarray(c.get("dudoso", False)); todos += (m_[w] * capital(np.maximum(1, np.asarray(c["pendientes"])[w]), r[w])).sum(); van += k.sum(); hay += w.sum()
    if not den: return None
    return num / den if num <= den else min(1.0, num / todos * hay / van)


# ------------------------------------------------------------------ la cartera de hoy, en pesos de mensualidad
def cartera(d, estado):
    """Agrupa los créditos vivos por tasa, estado y mensualidades por pagar. Regresa pesos de mensualidad y número de créditos."""
    c = d["creditos"]; r = np.round(np.asarray(c["tasa"], float), 3); q = np.clip(np.asarray(c["pendientes"]).astype(int), 0, QMAX); k = (estado >= 0) & (estado < LIQ) & (q > 0); tasas = np.unique(r[k])
    X = np.zeros((len(tasas), 6, QMAX + 1)); N = np.zeros((6, QMAX + 1))
    np.add.at(X, (np.searchsorted(tasas, r[k]), estado[k], q[k]), (np.asarray(c["mensualidad"], float) * mia(c))[k]); np.add.at(N, (estado[k], q[k]), 1)
    return dict(tasas=tasas, pesos=X, creditos=N)


def saldo(K):
    q = np.arange(QMAX + 1); return float(sum((K["pesos"][g] * capital(q, t / 12)).sum() for g, t in enumerate(K["tasas"])))


# ------------------------------------------------------------------ la economía mueve la matriz
def mover(P, golpe, S):
    """Matriz de un mes con la economía en 'golpe' desviaciones. Acepta un número o un arreglo con una economía por renglón."""
    z = np.atleast_1d(np.asarray(golpe, float)); Q = np.repeat(P[None], len(z), 0); f = np.exp(S["sensibilidad"] * z)
    for i, malos in MALOS.items():
        p = P[i, list(malos)].sum()
        if p <= 0 or p >= 1: continue
        o = p / (1 - p) * f; n = o / (1 + o); Q[:, i] *= ((1 - n) / (1 - p))[:, None]; Q[:, i, list(malos)] = P[i, list(malos)] * (n / p)[:, None]
    p = P[VEN, LIQ]
    if 0 < p < 1: o = p / (1 - p) / f; n = o / (1 + o); Q[:, VEN] *= ((1 - n) / (1 - p))[:, None]; Q[:, VEN, LIQ] = n
    return Q


def sin_cobranza(P, falta, sanos=0.0):
    """Mientras la cobranza cambia de manos se pierde una parte de las mejoras de cada atraso, y al principio también fallan clientes que iban al corriente."""
    Q = P.copy(); x = sanos * Q[AC, AC]; Q[AC, AC] -= x; Q[AC, D30] += x
    for i in (D30, D60, D90):
        x = falta * Q[i, :i].sum(); Q[i, :i] *= 1 - falta; Q[i, i + 1] += x
    return Q


def recesion(S):
    a, b = S["recesion_meses"]; return lambda t: S["recesion_golpe"] if a <= t <= b else 0.0


# ------------------------------------------------------------------ meses de cobranza
def proyectar(K, P, S, golpe=None, meses=HORIZONTE, quien=1):
    """Lleva la cartera mes por mes. golpe(t) da la economía del mes; quien = cuántas economías a la vez.
    Regresa cobro, costo y estados por mes, todos con una fila por economía."""
    tas = K["tasas"]; G = len(tas); Q = QMAX + 1; tope = int(np.flatnonzero(K["creditos"].sum(0)).max()) + 1 if K["creditos"].sum() else 1; Q = min(Q, tope + 1); q = np.arange(Q)
    X = np.zeros((quien, G + 1, 6, Q)); X[:, :G] = K["pesos"][:, :, :Q]; X[:, G] = K["creditos"][:, :Q]
    cap = np.array([capital(q, t / 12) for t in tas]).reshape(G, Q); liq = cap * (1 + np.asarray(tas).reshape(G, 1) / 12); cob = np.zeros((quien, meses)); cos = np.zeros((quien, meses)); est = np.zeros((quien, meses + 1, 8))
    est[:, 0, :6] = X[:, G].sum(2); costo = np.asarray(S["costo"], float); hasta = [np.minimum(k, q) for k in range(6)]; Pf = sin_cobranza(P, S["traspaso"]) if S["traspaso"] else P; Ps = sin_cobranza(P, S["traspaso"], S["sanos"]) if S["sanos"] else None; fijo = None
    for t in range(1, meses + 1):
        base = Ps if Ps is not None and t <= S["sanos_meses"] else Pf if S["traspaso"] and t <= S["traspaso_meses"] else P; z = golpe(t) if golpe else 0.0
        if golpe is None and fijo is not None and base is P: T = fijo
        else:
            T = mover(base, z, S) if golpe else base[None]
            if golpe is None and base is P: fijo = T
        if len(T) == 1 and quien > 1: T = np.repeat(T, quien, 0)
        kap = S["recupera"] * np.exp(-0.12 * np.atleast_1d(np.asarray(z, float))); Y = np.zeros_like(X); entra = np.zeros(quien); est[:, t, LIQ:] = est[:, t - 1, LIQ:]
        cuantos = X[:, G].sum(2); hastaq = X[:, G].cumsum(2); pesos = X[:, :G].sum(1); vive = X.any((0, 1, 3)); pasa = T.any(0); sale = (cuantos * costo).sum(1)      # se suman una vez por mes y no en cada paso
        for i in range(6):
            x = X[:, :, i]
            if not vive[i]: continue
            for j in range(8):
                if not pasa[i, j]: continue
                p = T[:, i, j]
                if j == CAS: est[:, t, CAS] += p * cuantos[:, i]; continue
                if j == LIQ:
                    w = (x[:, :G] * (cap if i == VEN else liq)).sum((1, 2)) * p
                    if i == VEN: w = w * kap; sale = sale + w * S["comision"]
                    entra += w; est[:, t, LIQ] += p * cuantos[:, i]; continue
                k = max(0, i + 1 - j) if i <= VEN and j <= D90 else 1 if i == PRO and j in (PRO, AC) else 0
                if k:
                    entra += p * (pesos[:, i] * hasta[min(k, 5)]).sum(1); Y[:, :, j, 1:max(1, Q - k)] += p[:, None, None] * x[:, :, k + 1:]; est[:, t, LIQ] += p * (hastaq[:, i, min(k, Q - 1)] - hastaq[:, i, 0])
                else: Y[:, :, j] += p[:, None, None] * x
        X = Y; cob[:, t - 1] = entra; cos[:, t - 1] = sale + S.get("administra", 0) * entra; est[:, t, :6] = X[:, G].sum(2)
        if X[:, G].sum() < 1e-3 * quien: est[:, t + 1:] = est[:, t:t + 1]; break
    return dict(cobro=cob, costo=cos, estados=est)


def valor(f, tasa):
    """Valor de hoy de los meses de cobranza netos, al rendimiento anual 'tasa'."""
    n = f["cobro"] - f["costo"]; return (n * (1 + mensual(tasa)) ** -np.arange(1, n.shape[1] + 1)).sum(1)


def despues_de_isr(anual, isr=0.30):
    """Lo que queda del rendimiento anual si cada mes se paga ISR sobre lo que ganó el saldo invertido (interés efectivo). La tasa mensual se multiplica por 1 - isr."""
    return (1 + mensual(anual) * (1 - isr)) ** 12 - 1 if anual > 0 else anual


def rendimiento(neto, precio, paga=0):
    """Rendimiento anual que hace que los meses de cobranza valgan lo que se pagó. paga: cuántos meses después del corte se entrega el precio."""
    t = (np.arange(1, len(neto) + 1) - paga) / 12; a, b = -0.95, 9.0
    if precio <= 0: return None
    for _ in range(80):
        m = (a + b) / 2
        if (neto * (1 + m) ** -t).sum() > precio: a = m
        else: b = m
    return (a + b) / 2


# ------------------------------------------------------------------ cuánto se puede equivocar la cuenta
def error_matriz(K, C, S):
    """Error de estimación del precio por haber contado un número limitado de movimientos (método delta sobre cada renglón)."""
    P = matriz(C); v0 = float(valor(proyectar(K, P, S), S["tasa"])[0]); var = 0.0
    for i in range(6):
        n = C[i].sum()
        if n < 1: continue
        js = [j for j in range(8) if P[i, j] > 0]; g = np.zeros(len(js)); h = 0.01
        for a, j in enumerate(js):
            Q = P.copy(); Q[i] *= 1 - h; Q[i, j] += h; g[a] = (float(valor(proyectar(K, Q, S), S["tasa"])[0]) - v0) / h
        p = P[i, js]; var += ((p * g ** 2).sum() - (p * g).sum() ** 2) / n
    return var ** 0.5


def azar_clientes(K, P, S):
    """Desviación del precio por la suerte de cada cliente, con la economía quieta. Es exacta: segundo momento por recursión."""
    r = mensual(S["tasa"]); d = 1 / (1 + r); Q = QMAX + 1; q = np.arange(Q); var = 0.0; costo = np.asarray(S["costo"], float); prom = K["pesos"].sum() / max(1, K["creditos"].sum())
    for g, t in enumerate(K["tasas"]):
        cap = capital(q, t / 12); E = np.zeros((8, Q)); D = np.zeros((8, Q))
        for _ in range(HORIZONTE):
            E2 = np.zeros((8, Q)); D2 = np.zeros((8, Q))
            for i in range(6):
                for j in range(8):
                    p = P[i, j]
                    if p <= 0: continue
                    k = max(0, i + 1 - j) if i <= VEN and j <= D90 else 1 if i == PRO and j in (PRO, AC) else 0
                    din = cap * S["recupera"] * (1 - S["comision"]) if i == VEN and j == LIQ else cap * (1 + t / 12) if j == LIQ else np.minimum(k, q)
                    din = din - costo[i] / prom; qq = np.maximum(q - k, 0); viv = (q - k > 0) & (j < LIQ); e = np.where(viv, E[j, qq], 0); s = np.where(viv, D[j, qq], 0); w = d * (din + e)
                    E2[i] += p * w; D2[i] += p * (d * d * s + w * w)
            D2 = D2 - E2 ** 2; E2[:, 0] = 0; D2[:, 0] = 0
            if np.abs(E2 - E).max() < 1e-9: E, D = E2, D2; break
            E, D = E2, D2
        var += (K["pesos"][g] ** 2 / np.maximum(K["creditos"], 1) * D[:6]).sum() if len(K["tasas"]) == 1 else (K["pesos"][g] * prom * D[:6]).sum()
    return float(var ** 0.5)


def economias(K, P, S, veces=1000, semilla=7, meses=60):
    """Mil economías posibles. Cada una arrastra a todos los clientes al mismo tiempo; al valor se le suma la suerte propia de los clientes."""
    g = np.random.Generator(np.random.PCG64(semilla)); u = g.random((veces, meses + 1)); w = g.random((veces, meses + 1)); e = np.sqrt(-2 * np.log(1 - u)) * np.cos(2 * np.pi * w)
    f = S["memoria"]; z = np.zeros((veces, meses + 1))
    for t in range(1, meses + 1): z[:, t] = f * z[:, t - 1] + (1 - f * f) ** 0.5 * e[:, t]
    F = proyectar(K, P, S, golpe=lambda t: z[:, t], meses=meses, quien=veces); return dict(valor=valor(F, S["tasa"]) + azar_clientes(K, P, S) * e[:, 0], neto=F["cobro"] - F["costo"], cobro=F["cobro"], economia=z)


# ------------------------------------------------------------------ en qué termina cada crédito
def destinos(q, P, meses=24):
    """En qué termina un crédito que hoy está al corriente, contando las mensualidades que le quedan. q: cuántos créditos hay con cada número de mensualidades por pagar.
    vence: llegó a vencido o se castigó, aunque después se arregle. por60: los que vencieron después de haber pasado por 60 días. pasa60: todos los que pasaron por ahí."""
    n = len(q); X = np.zeros((2, 6, n)); X[0, AC] = np.asarray(q, float) / np.sum(q); vence = np.zeros(2); termina = np.zeros(2)
    for _ in range(meses):
        Y = np.zeros_like(X)
        for h in (0, 1):                     # h = 1: ya pasó por 60 días
            for i in (AC, D30, D60, D90, PRO):
                for j in range(8):
                    x = X[h, i] * P[i, j]; k = max(0, i + 1 - j) if i <= D90 and j <= D90 else int(i == PRO and j in (PRO, AC)); g = 1 if j == D60 else h
                    if j in (VEN, CAS): vence[h] += x.sum()
                    elif j == LIQ: termina[h] += x.sum()
                    else: termina[h] += x[:k + 1].sum() if k else 0.0; Y[g, j, :n - k] += np.where(np.arange(n - k) > 0, x[k:], 0) if k else x
        X = Y
    return dict(vence=float(vence.sum()), por60=float(vence[1]), pasa60=float(vence[1] + termina[1] + X[1].sum()), termina=float(termina.sum()), sigue=float(X.sum()))


def perdida(K, P, S, meses=HORIZONTE):
    """Todos los créditos vivos, de hoy hasta que se acaban sus mensualidades. Los que están vencidos o llegan a estarlo salen de la cuenta como pérdida, con el capital que debían ese mes.
    pagan: terminan de pagar. pierden: no terminan. siguen: todavía pagan cuando se acaba el plazo. expuesto: capital que debían al dejar de pagar. pierde: lo que de eso no se recupera."""
    q = np.arange(QMAX + 1); N = K["creditos"].copy(); W = K["pesos"].copy(); cap = np.array([capital(q, t / 12) for t in K["tasas"]]); T = np.array([P[VEN, LIQ], P[VEN, CAS]]); arregla = T[0] / T.sum() if T.sum() > 0 else 0.0
    pagan, pierden, expuesto = 0.0, float(N[VEN].sum()), float((W[:, VEN] * cap).sum()); ya = pierden; N[VEN] = 0; W[:, VEN] = 0
    for _ in range(meses):
        N2, W2 = np.zeros_like(N), np.zeros_like(W)
        for i in (AC, D30, D60, D90, PRO):
            for j in range(8):
                x = P[i, j]
                if x <= 0: continue
                if j in (VEN, CAS): pierden += x * N[i].sum(); expuesto += x * float((W[:, i] * cap).sum()); continue
                if j == LIQ: pagan += x * N[i].sum(); continue
                k = max(0, i + 1 - j) if i <= D90 and j <= D90 else int(i == PRO and j in (PRO, AC)); pagan += x * N[i, 1:k + 1].sum(); N2[j, 1:QMAX + 1 - k] += x * N[i, 1 + k:]; W2[:, j, 1:QMAX + 1 - k] += x * W[:, i, 1 + k:]
        N, W = N2, W2
    return dict(creditos=float(K["creditos"].sum()), pagan=float(pagan), pierden=float(pierden), siguen=float(N.sum()), ya_vencidos=ya, expuesto=expuesto, arregla=float(arregla), recupera=float(S["recupera"]), pierde=expuesto * (1 - arregla * S["recupera"]), meses=int(meses))


# ------------------------------------------------------------------ fuera de muestra
def pendientes_en(d, mes, marcas=()):
    """Mensualidades por pagar que tenía cada crédito al cerrar 'mes', a partir de las de hoy y lo que pagó después."""
    r, p, c = d["reporte"], d["pagos"], d["creditos"]; m_ = np.asarray(c["mensualidad"], float); q = np.asarray(c["pendientes"], float).copy(); M = r.shape[1]
    s = np.zeros(len(m_))
    for m in range(mes + 1, M):
        anticipo = (r[:, m] == LIQ) & ((r[:, m - 1] == VEN) | (p[:, m] > (np.clip(r[:, m - 1], 0, 4) + 1.6) * m_)); s += np.where(anticipo, 0, p[:, m])
    for k, m, _, t, x in marcas:
        if t == "referencia" and m > mes: s[k] += x
    return np.clip(np.round(q + np.floor(s / m_ + 0.05)), 0, QMAX).astype(int)


def fuera_de_muestra(d, v, corte, S, ventana=12, marcas=(), fe=False):
    """Estima la matriz con los 'ventana' meses que terminan en 'corte', proyecta la cartera de esa fecha y la compara con lo que llegó al banco después."""
    r, p, c = d["reporte"], d["pagos"], d["creditos"]; M = r.shape[1] - 1; p = p * np.reshape(mia(c), (-1, 1)); C = contar(v, d, max(1, corte - ventana + 1), corte, fe); q = pendientes_en(d, corte, marcas); e = v[:, corte]; viv = (e >= 0) & (e < LIQ)
    K = cartera(dict(creditos=dict(c, pendientes=q)), e); s = dict(S, traspaso=0.0, sanos=0.0); rec = recuperacion(v[:, :corte + 1], d); s["recupera"] = rec if rec else S["recupera"]; F = proyectar(K, matriz(C), s, meses=M - corte)
    # el dinero que puso el propio vendedor para liquidar un crédito viejo no es cobranza
    cli, abre = np.asarray(c["cliente"]), np.asarray(c["abre"]); real = np.zeros(M - corte); sigue = np.zeros(len(cli), bool)
    for m in range(corte + 1, M + 1):
        propio = (r[:, m] == LIQ) & (r[:, m - 1] >= D30) & np.isin(cli, cli[abre == m]); real[m - corte - 1] = p[viv & ~propio, m].sum() + p[sigue, m].sum(); sigue |= (abre == m) & np.isin(cli, cli[(viv | sigue) & propio])      # el que nació para liquidar a otro sigue en la cuenta
    for k, m, _, t, x in marcas:
        if t == "referencia" and m > corte and (viv[k] or sigue[k]): real[m - corte - 1] += x
    return dict(proyecta=F["cobro"][0], cobrado=real)
