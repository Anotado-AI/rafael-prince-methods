# -*- coding: utf-8 -*-
"""La cartera de ejemplo. Todo es inventado.

Este archivo fabrica lo que entregaría un vendedor: la lista de créditos, el atraso que reportó cada mes y
los depósitos del banco, con las trampas que aparecen en una compra de verdad. motor.py no sabe qué se sembró
aquí ni dónde: recibe las tres tablas y tiene que encontrarlo. Lo sembrado se guarda aparte, en "verdad",
y solo lo leen las pruebas.

Lo que trae sembrado:
  1. Prórrogas reportadas como si el cliente se hubiera puesto al corriente, casi todas a 60 y 90 días.
  2. Créditos nuevos que liquidan uno atrasado del mismo cliente.
  3. Abonos parciales, que dejan dinero en el banco y no evitan el atraso.
  4. Depósitos sin referencia, que hacen parecer que alguien no pagó.
  5. Dos tipos de cliente, empleado e independiente, que no se atrasan igual.
  6. Créditos aprobados con una excepción a la política, que se atrasan más.
  7. Vencidos que contestan, vencidos a los que casi no se les llamó y vencidos que nadie encuentra. No se recuperan igual.
  8. Expedientes incompletos: unos con faltas graves, que impiden cobrar, y otros con faltas que se arreglan.
"""
import numpy as np

AC, D30, D60, D90, VEN, PRO, LIQ, CAS = range(8)
MESES = 36               # meses de historial que se entregan
PREVIOS = 36             # meses que corren antes, para que la cartera tenga créditos de todas las edades
VIVOS = 4000             # créditos vivos al corte
SALDO = 100e6            # capital que deben los clientes al corte
TASA_MES = 0.03          # 36% anual sobre saldos, sin IVA
SEMILLA = 2064
CORTES = [0.04, 0.12, 0.45]     # 12, 18, 24 y 36 mensualidades

#                    al corr.  30     60     90     venc.  prorr. liq.   cast.
EMPLEADO = np.array([
    [0.959, 0.026, 0, 0, 0, 0, 0.015, 0],
    [0.43, 0.15, 0.42, 0, 0, 0, 0, 0],
    [0.13, 0.06, 0.11, 0.70, 0, 0, 0, 0],
    [0.05, 0.02, 0.03, 0.06, 0.84, 0, 0, 0],
    [0, 0, 0, 0, 0.79, 0, 0.12, 0.09],
    [0, 0, 0, 0, 0.14, 0.86, 0, 0]])
INDEPENDIENTE = np.array([
    [0.941, 0.044, 0, 0, 0, 0, 0.015, 0],
    [0.35, 0.16, 0.49, 0, 0, 0, 0, 0],
    [0.10, 0.06, 0.10, 0.74, 0, 0, 0, 0],
    [0.04, 0.02, 0.03, 0.05, 0.86, 0, 0, 0],
    [0, 0, 0, 0, 0.80, 0, 0.11, 0.09],
    [0, 0, 0, 0, 0.155, 0.845, 0, 0]])
PRORROGA = np.array([0, 0.08, 0.88, 0.55])     # de los que no pagan ese mes, a cuántos les mueven el calendario
RENUEVA = np.array([0, 0, 0.04, 0.04])         # de los que no pagan ese mes, a cuántos les dan otro crédito para liquidar
ABONO = 0.14                                   # de los que no completan la mensualidad, cuántos abonan algo
SIN_REFERENCIA = 0.004                         # depósitos que llegan sin decir de qué crédito son
CANALES = ["Sucursal", "Promotor", "En línea"]; CANAL = [0.40, 0.42, 0.18]
CON_EXCEPCION = [0.08, 0.30, 0.16]             # de cada canal, cuántos créditos se aprobaron fuera de la política
EXCEPCIONES = ["Ingreso sin comprobar", "Mensualidad mayor a su capacidad de pago", "Mal historial en buró"]; TIPO_EXC = [0.52, 0.31, 0.17]
MAS_ATRASO = 1.9                               # cuántas veces más se atrasa quien entró con excepción
CONTACTO = ["contesta", "sin_buscar", "no_contesta"]; TIPO_CON = [0.42, 0.33, 0.25]
ARREGLO = [1.9, 0.55, 0.12]                    # qué tanto se arregla cada tipo de vencido, contra el promedio
DOCUMENTOS = ["ine", "contrato", "pagare", "transferencia", "domicilio"]
FALTA_GRAVE = [0.009, 0.011, 0.005, 0.005, 0.0]     # INE que no coincide, contrato sin firma, pagaré que falta, dinero que no salió a la cuenta del cliente
FALTA_LEVE = [0.030, 0.0, 0.0, 0.0, 0.055]          # INE vencida y comprobante de domicilio viejo
MUESTRA = 200                                       # expedientes que se abrieron, escogidos al azar
ESTADOS_MX = ["Jalisco", "Nuevo León", "Estado de México", "Puebla", "Guanajuato", "Veracruz", "Sinaloa", "Yucatán"]


def _capital(q, r=TASA_MES):
    """Capital que falta, en mensualidades, cuando quedan q por pagar."""
    return (1 - (1 + r) ** -np.asarray(q, float)) / r


def _peor(M, f):
    """La misma matriz para quien se atrasa f veces más: cae más seguido y se pone al corriente menos."""
    M = M.copy(); x = M[AC, D30] * (f - 1); M[AC, D30] += x; M[AC, AC] -= x
    for i in (D30, D60): x = M[i, AC] * 0.25; M[i, AC] -= x; M[i, i + 1] += x
    return M


def genera(semilla=SEMILLA):
    g = np.random.Generator(np.random.PCG64(semilla)); g2 = np.random.Generator(np.random.PCG64(semilla + 1))      # g2: lo que no mueve los pagos de los demás
    u = g.random; EX = np.stack([EMPLEADO, INDEPENDIENTE, _peor(EMPLEADO, MAS_ATRASO), _peor(INDEPENDIENTE, MAS_ATRASO)])
    H = PREVIOS + MESES
    cap = VIVOS * 7
    # ficha de cada crédito
    abre = np.full(cap, 999); plazo = np.zeros(cap, int); mens = np.zeros(cap); cliente = np.zeros(cap, int)
    indep = np.zeros(cap, bool); patron = np.zeros(cap, int); lugar = np.zeros(cap, int); canal = np.zeros(cap, int); exc = np.zeros(cap, int); con = np.zeros(cap, int); marca = np.zeros(cap, int); atiende = np.zeros(cap, int)
    # estado verdadero, estado que reporta el vendedor, mensualidades por pagar y abono a cuenta
    ver = np.full(cap, -1); rep = np.full(cap, -1); q = np.zeros(cap, int); cuenta = np.zeros(cap)
    R = np.full((cap, H + 1), -1, np.int8); V = np.full((cap, H + 1), -1, np.int8); P = np.zeros((cap, H + 1))
    sueltos = []; siembra = []; n = 0; sig_cliente = 1

    def alta(k, mes, de=None):
        """Abre k créditos. Con de, son créditos nuevos para liquidar los que traen esos índices."""
        nonlocal n, sig_cliente
        i = np.arange(n, n + k); n += k
        abre[i] = mes; plazo[i] = np.array([12, 18, 24, 36])[np.searchsorted(CORTES, u(k), side="right")]
        monto = np.round(np.exp(10.25 + 0.42 * np.sqrt(-2 * np.log(u(k) + 1e-12)) * np.cos(2 * np.pi * u(k))) / 500) * 500
        monto = np.clip(monto, 8000, 95000)
        if de is None:
            cliente[i] = np.arange(sig_cliente, sig_cliente + k); sig_cliente += k
            indep[i] = u(k) < 0.27
            patron[i] = np.where(indep[i], 0, 1 + np.floor(40 * u(k) ** 2.6).astype(int))
            lugar[i] = np.floor(len(ESTADOS_MX) * u(k) ** 1.5).astype(int); ver[i] = AC
            canal[i] = np.searchsorted(np.cumsum(CANAL)[:-1], g2.random(k), side="right"); exc[i] = np.where(g2.random(k) < np.array(CON_EXCEPCION)[canal[i]], 1 + np.searchsorted(np.cumsum(TIPO_EXC)[:-1], g2.random(k), side="right"), 0)
            con[i] = np.searchsorted(np.cumsum(TIPO_CON)[:-1], g2.random(k), side="right")
        else:
            for a in (cliente, indep, patron, lugar, canal, exc, con): a[i] = a[de]
            monto = np.ceil(mens[de] * _capital(q[de]) * 1.03 * (1 + 0.25 * u(k)) / 100) * 100; ver[i] = PRO
        mens[i] = np.round(monto / _capital(plazo[i]), 2); q[i] = plazo[i]; rep[i] = AC
        return i

    for mes in range(H + 1):
        vivos = np.flatnonzero((ver[:n] >= 0) & (ver[:n] < LIQ))
        if mes:
            i = vivos; s = ver[i]; r = u(len(i))
            F = EX[indep[i] + 2 * (exc[i] > 0), np.minimum(s, 5)]; v_ = s == VEN; x = F[v_, LIQ] * (np.array(ARREGLO)[con[i[v_]]] - 1); F[v_, LIQ] += x; F[v_, VEN] -= x
            j = np.minimum((r[:, None] >= np.cumsum(F, 1)).sum(1), 7)
            # el atraso sube un escalón por mes: nadie se castiga antes de que el vendedor lo reporte vencido, ni se le ofrece descuento antes de 90 días
            j = np.where((s == VEN) & (((j == CAS) & (rep[i] < VEN)) | ((j == LIQ) & (rep[i] < D90))), VEN, j)
            pagos = np.zeros(len(i), int); dinero = np.zeros(len(i)); falla = np.zeros(len(i), bool)
            enatraso = (s <= D90) & (j <= D90)
            pagos[enatraso] = (s + 1 - j)[enatraso]
            pagos[(s == PRO) & (j == PRO)] = 1
            pagos = np.minimum(pagos, q[i])
            falla = ((s <= D90) & (pagos == 0) & (j != LIQ))
            dinero = np.maximum(0, pagos * mens[i] - np.where(pagos > 0, cuenta[i], 0)); cuenta[i] = np.where(pagos > 0, 0, cuenta[i])
            # liquida antes de tiempo, y vencido que llega a un arreglo
            ant = (s == AC) & (j == LIQ); dinero[ant] = np.round((mens[i] * _capital(q[i]) * (1 + TASA_MES))[ant], 2)
            arr = (s == VEN) & (j == LIQ); dinero[arr] = np.round((mens[i] * _capital(q[i]) * (0.28 + 0.24 * u(len(i))))[arr], 2)
            # abonos parciales
            ab = falla & (u(len(i)) < ABONO); x = np.round(mens[i] * (0.25 + 0.4 * u(len(i))) / 10) * 10
            x = np.where(cuenta[i] + x < 0.9 * mens[i], x, 0); dinero = np.where(ab, x, dinero); cuenta[i] += np.where(ab, x, 0)
            # lo que hace el vendedor con quien no pagó
            rr = u(len(i)); s3 = np.minimum(s, 3)
            pro = falla & (rr < PRORROGA[s3]) & (s > 0); ren = falla & ~pro & (rr < PRORROGA[s3] + RENUEVA[s3]) & (s > 0)
            nr = rep[i].copy()
            nr = np.where(pagos > 0, np.maximum(0, rep[i] + 1 - pagos), np.minimum(rep[i] + 1, VEN))
            nr = np.where((s == VEN) & (rep[i] == VEN), VEN, nr)
            nr = np.where(j == LIQ, LIQ, np.where(j == CAS, CAS, nr)); nr[pro] = AC; nr[ren] = LIQ
            nv = j.copy(); nv[pro] = PRO; nv[ren] = LIQ
            # llamadas del mes: a quien reporta atrasado se le busca, menos a los que nadie busca. Contesta quien contesta
            w = i[(rep[i] >= D30) & (rep[i] <= VEN)]; k_ = g2.poisson(np.array([2.6, 0.22, 4.4])[con[w]]); marca[w] += k_; atiende[w] += np.where(con[w] == 2, 0, g2.binomial(k_, 0.38))
            q[i] -= pagos; fin = (q[i] == 0) & (pagos > 0); nv[fin] = LIQ; nr[fin] = LIQ
            viejo = i[ren]; dinero[ren] = np.round((mens[i] * _capital(q[i]) * 1.03)[ren], 2)
            for a, tipo in ((pro, "prorroga"), (ren, "renovacion")):
                siembra += [(int(k), mes, int(rep[k]), tipo) for k in i[a]]
            if len(viejo): alta(len(viejo), mes, viejo)
            ver[i] = nv; rep[i] = nr
            # depósitos que llegan sin referencia
            sin = (dinero > 0) & (pagos > 0) & (u(len(i)) < SIN_REFERENCIA)
            sueltos += [(mes, int(a), float(d)) for a, d in zip(i[sin], dinero[sin])]; P[i, mes] = np.where(sin, 0, dinero)
        # créditos nuevos: los necesarios para que la cartera se mantenga del mismo tamaño
        faltan = VIVOS - int(((ver[:n] >= 0) & (ver[:n] < LIQ)).sum())
        if mes == 0: faltan = 150
        elif mes < PREVIOS: faltan = min(faltan, 260)
        if faltan > 0: alta(faltan, mes)
        R[:n, mes] = rep[:n]; V[:n, mes] = ver[:n]
        ya = (R[:n, mes - 1] >= LIQ) | (R[:n, mes - 1] == -2) if mes else np.zeros(n, bool)
        R[:n, mes][ya] = -2; V[:n, mes][ya] = -2

    # se entrega lo que tocó los últimos 36 meses, incluidos los que se liquidaron o se castigaron
    k = np.flatnonzero(((R[:n, PREVIOS:] >= 0)).any(1)); nuevo = np.full(n, -1); nuevo[k] = np.arange(len(k))
    escala = SALDO / (mens[k] * _capital(q[k]))[ver[k] < LIQ].sum()
    mens2 = np.round(mens[k] * escala, 2); f = mens2 / mens[k]
    r = np.maximum(R[k, PREVIOS:], -1); v = np.maximum(V[k, PREVIOS:], -1); p = np.round(P[k, PREVIOS:] * f[:, None], 2); p[:, 0] = 0
    orden = np.argsort(u(len(k)), kind="stable")                # folios sin orden de fecha
    inv = np.empty(len(k), int); inv[orden] = np.arange(len(k))
    c = dict(folio=np.arange(1, len(k) + 1) + 20000, cliente=cliente[k][orden], abre=(abre[k] - PREVIOS)[orden], plazo=plazo[k][orden], mensualidad=mens2[orden],
             tasa=np.full(len(k), TASA_MES * 12), pendientes=q[k][orden], segmento=np.where(indep[k], "Independiente", "Empleado")[orden],
             patron=patron[k][orden], lugar=np.array(ESTADOS_MX)[lugar[k][orden]], canal=np.array(CANALES)[canal[k][orden]], excepcion=np.array([""] + EXCEPCIONES)[exc[k][orden]], llamadas=marca[k][orden], contactos=atiende[k][orden])
    c["saldo"] = np.where((v[orden][:, -1] >= 0) & (v[orden][:, -1] < LIQ), np.round(mens2[orden] * _capital(q[k][orden]), 2), 0.0)
    # expedientes: se escogen al azar entre los vivos y se abre cada documento. 0 bien, 1 falta que se arregla, 2 falta grave
    viv = np.flatnonzero(c["saldo"] > 0); abre_ = np.sort(g2.choice(viv, MUESTRA, replace=False)); z = g2.random((len(c["folio"]), len(DOCUMENTOS))); pap = np.where(z < FALTA_GRAVE, 2, np.where(z < np.add(FALTA_GRAVE, FALTA_LEVE), 1, 0))
    ex = dict(folio=c["folio"][abre_], **{d: pap[abre_, j] for j, d in enumerate(DOCUMENTOS)})
    verdad = dict(papeles=pap, contacto=con[k][orden], estado=v[orden], siembra=[(int(inv[nuevo[a]]), m - PREVIOS, s, t) for a, m, s, t in siembra if m > PREVIOS and nuevo[a] >= 0])
    return dict(creditos=c, reporte=r[orden], pagos=p[orden], sueltos=[(m - PREVIOS, round(d * f[nuevo[a]], 2)) for m, a, d in sueltos if m > PREVIOS and nuevo[a] >= 0], expedientes=ex), verdad
