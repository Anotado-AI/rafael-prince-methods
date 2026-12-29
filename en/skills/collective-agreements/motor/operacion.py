"""Costos y beneficios de jornada, vacaciones adicionales y cobertura médica."""
import math

import numpy as np

LEY = {2027: 46, 2028: 44, 2029: 42}
OPERATIVAS = {"jornada", "vacaciones", "servicio"}
COBERTURAS = {"familia", "titular", "sin_familia"}


def horas_ley(año):
    return 48 if año < 2027 else LEY.get(año, 40)


def valor_año(calendario, año):
    if isinstance(calendario, dict):
        cambios = sorted((int(a), float(h)) for a, h in calendario.items() if int(a) <= año)
        return cambios[-1][1] if cambios else horas_ley(año)
    return float(calendario)


def coste(q, pl, S, aplica, alza, año, por_pago):
    """Pesos nominales, efectivo por persona y beneficios en sus propias unidades."""
    tipo = q["tipo"]
    k = año - S["año"]
    carga = 1 + S["carga"]
    sube_sueldo = (1 + S["aumento"]) ** k
    sueldo = pl.sueldo * (1 + alza)
    cero = np.zeros(pl.N)
    if tipo in ("jornada", "vacaciones"):
        cubren = pl.dato("cubre") if tipo == "vacaciones" else pl.dato("cubre", aplica)
        cubren = np.where(aplica, cubren, 0)
        cubre = aplica & (cubren > 0)
        relevo_base = q.get("sueldo_relevo", float(pl.sueldo[cubre].mean()) / 365 if cubre.any() else 0)
        relevo = q.get("sueldo_relevo", float(sueldo[cubre].mean()) / 365 if cubre.any() else 0)
        if "sueldo_relevo" in q and cubre.any():
            relevo *= float((1 + alza[cubre]).mean())
    if tipo == "jornada":
        ley = horas_ley(año)
        acordadas = min(ley, valor_año(q["horas"], año))
        actuales = pl.dato("horas", aplica, default=ley)
        antes, legal, nuevo = actuales, np.minimum(actuales, ley), np.minimum(actuales, acordadas)
        plazas_ley = cubren * (antes / legal - 1)
        plazas = cubren * (antes / nuevo - antes / legal)
        return plazas * relevo * 365 * carga * sube_sueldo, cero, {
            "horas_libres": np.where(aplica, (legal - nuevo) * 52, 0),
            "personas_con_horas": int((aplica & (legal > nuevo)).sum()),
            "personas_sin_cambio": int((aplica & (legal == nuevo)).sum()),
            "personas_relevo": float(plazas.sum()),
            "personas_por_ley": float(plazas_ley.sum()),
            "personas_total": float((plazas_ley + plazas).sum()),
            "aumento_por_ley": float(plazas_ley.sum()) * (relevo - relevo_base) * 365 * carga * sube_sueldo,
            "horas": acordadas, "ley": ley,
        }
    if tipo == "vacaciones":
        dias = q["dias"]
        prima = q.get("prima", .25)
        trabaja = q.get("dias_relevo", 294)
        plazas = cubren * dias / trabaja
        paga, recibe, _ = por_pago(S)
        bruto = aplica * (sueldo / 365) * dias * prima * sube_sueldo
        costo_prima = bruto * paga
        return costo_prima + plazas * relevo * 365 * carga * sube_sueldo, bruto * recibe, {
            "dias_libres": aplica.astype(float) * dias, "personas_relevo": float(plazas.sum()),
            "costo_prima": float(costo_prima.sum()), "trabaja": trabaja,
        }
    cobertura = q.get("cobertura", "familia")
    dependientes = pl.dato("familia", aplica, default=0) if cobertura != "titular" else cero
    unidades = aplica * (1 + dependientes) if cobertura == "familia" else aplica * (dependientes == 0) if cobertura == "sin_familia" else aplica
    costo = unidades * q["prima"] * (1 + q["incremento"]) ** k
    recibe = costo * q.get("neto", por_pago(S)[1]) if q.get("efectivo") else cero
    return costo, recibe, {"asegurados": cero if q.get("efectivo") else unidades.astype(float)}


def errores(q, pl, aplica):
    """Los datos que hacen falta antes de calcular una cláusula operativa."""
    tipo = q["tipo"]
    faltan = []
    if tipo == "jornada":
        horas = q.get("horas")
        if isinstance(horas, dict):
            valido = bool(horas) and all(str(a).isdigit() and _en(h, .01, 48) for a, h in horas.items())
        else:
            valido = _en(horas, .01, 48)
        if not valido:
            faltan.append("horas")
        if pl.faltan_datos("horas", aplica):
            faltan.append("padron.horas")
    if tipo in ("jornada", "vacaciones"):
        if pl.faltan_datos("cubre", aplica):
            faltan.append("padron.cubre")
        if "sueldo_relevo" in q and not _en(q["sueldo_relevo"], 0, math.inf):
            faltan.append("sueldo_relevo")
    if tipo == "vacaciones":
        for k, valor, min_, max_ in (("dias", None, 0, 365), ("prima", .25, 0, 10), ("dias_relevo", 294, 1, 365)):
            if not _en(q.get(k, valor), min_, max_):
                faltan.append(k)
    if tipo == "servicio":
        for k, max_ in (("prima", math.inf), ("incremento", 5)):
            if not _en(q.get(k), 0, max_):
                faltan.append(k)
        cobertura = q.get("cobertura", "familia")
        if cobertura not in COBERTURAS:
            faltan.append("cobertura")
        if cobertura != "titular" and pl.faltan_datos("familia", aplica):
            faltan.append("padron.familia")
        if "neto" in q and not _en(q["neto"], 0, 1):
            faltan.append("neto")
    return faltan


def _en(x, piso, techo):
    return isinstance(x, (int, float)) and math.isfinite(x) and piso <= x <= techo
