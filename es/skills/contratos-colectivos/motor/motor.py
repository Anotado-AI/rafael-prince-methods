"""Compara dos propuestas de contrato colectivo, persona por persona: cuánto le cuestan a la empresa y cuánto le llega a cada quien.

La cuenta de un año es una sola para todas las cláusulas:

    Costo = Σ personas   pago(persona) × cuotas

personas  a quién cubre la cláusula hoy, según su antigüedad o su edad
pago      lo que la cláusula le paga en un año completo
cuotas    lo que la empresa paga además del sueldo; del otro lado, a la persona le llega su pago menos impuestos

A diez años se agregan las salidas, las altas y los aumentos de cada año. Lo que se paga al salir (jubilación, pago único al jubilarse, fallecimiento)
se valúa hasta que se extingue la última pensión, con permanencia(p, t) y descuento, y entra al año como lo que habría que apartar.

Es el mismo archivo que corren la página (sus cifras salen de aquí), la app y la skill.

    python3 motor.py padron nomina.csv 2027-01-01     qué columnas reconoce, qué renglones no puede usar y qué hay que revisar
    python3 motor.py caso.json                        compara las propuestas; si falta algo indispensable, no calcula y dice qué
    python3 motor.py caso.json busca                  prueba las combinaciones de la segunda propuesta donde un dato trae una lista de valores
    python3 motor.py caso.json valor                  valor presente, para jubilaciones y otros pagos al salir
    python3 motor.py caso.json mapa faltan            los acuerdos de jubilación y fondo que caben y juntan mayoría (faltan, antiguedad o elige)
    python3 motor.py                                  comprueba con el ejemplo de la página que el motor funciona
"""
import collections, csv, datetime, itertools, json, math, re, sys, unicodedata
try:
    import numpy as np
except ImportError:
    sys.exit("Falta la librería numpy. Con permiso de la persona, instálala con este comando:\n  \"" + sys.executable + "\" -m pip install numpy openpyxl\nSi no se puede instalar, sigue las instrucciones de SKILL.md para cuando no hay Python.\n\nThe numpy library is missing. With the person's permission, install it using the command above. If it cannot be installed, follow the instructions in SKILL.md for when there is no Python.")
sys.dont_write_bytecode = True  # la skill corre el motor sin dejar archivos
from tablas import BASE, HOMBRES, MUJERES, MEJORA_H, MEJORA_M, INVALIDEZ
from ejemplo import CASO, PADRON
import empresas
from operacion import OPERATIVAS, coste, errores, horas_ley

np.seterr(divide="ignore", over="ignore", invalid="ignore")  # avisos falsos de la multiplicación de matrices en Mac; un resultado que no sea número truena al convertirlo a JSON
HORIZONTE = 90  # hasta que se extingue la última pensión de quien trabaja hoy
VACACIONES = [12, 14, 16, 18, 20] + [22] * 5 + [24] * 5 + [26] * 5 + [28] * 5 + [30] * 5 + [32] * 60  # LFT, art. 76


ACTIVO = []  # el padrón que cargó el visitante; se guarda aquí para no mandarlo en cada movimiento


def cargar(padron=None):
    """Deja un padrón cargado para las cuentas que siguen y lo revisa. Sin argumentos regresa al del ejemplo."""
    ACTIVO[:] = [list(r) for r in padron] if padron else []
    return revisar_padron(ACTIVO or None)


def caso_ejemplo(empresa="fabrica"):
    """Una de las tres empresas inventadas de la página."""
    c = json.loads(json.dumps(CASO))
    c["padron"] = [list(r) for r in PADRON]
    return empresas.configura(empresa, c)


def completa(caso=None):
    """Rellena con el caso de la página lo que falte en los supuestos. El padrón y las propuestas del visitante no se tocan."""
    if caso is None:
        return caso_ejemplo()
    c = dict(caso)
    c["supuestos"] = {**CASO["supuestos"], **(caso.get("supuestos") or {})}
    c["supuestos"]["_vigente"] = c.get("vigente") or []
    if c.get("fecha") and "año" not in (caso.get("supuestos") or {}):
        c["supuestos"]["año"] = int(str(c["fecha"])[:4])
    c.setdefault("base_antiguedad", "reconocida")
    c.setdefault("autorizado", CASO["autorizado"])
    c.setdefault("propuestas", json.loads(json.dumps(CASO["propuestas"])))
    if not c.get("padron"):
        c["padron"] = ACTIVO or [list(r) for r in PADRON]
    return c


# ---------------------------------------------------------------- probabilidades de salir

def _escalon(tabla, x):
    r = np.zeros_like(x, dtype=float)
    for desde, q in tabla:
        r = np.where(x >= desde - 1e-9, q, r)
    return r


def _tabla(t, x):
    return np.asarray(t)[np.clip(np.floor(x + 1e-9), 0, len(t) - 1).astype(int)]


def mortalidad(edad, k, S):
    """Probabilidad de morir en el año k contado desde la valuación: tabla oficial de hombres y mujeres, con la mejora de cada año desde 2022."""
    t, m = S["año"] - BASE + np.asarray(k), S["mujeres"]
    q = (1 - m) * _tabla(HOMBRES, edad) * (1 - _tabla(MEJORA_H, edad)) ** t + m * _tabla(MUJERES, edad) * (1 - _tabla(MEJORA_M, edad)) ** t
    return np.minimum(1, q * S["factor_mortalidad"])


def salidas(edad, ant, S, k=0):
    """Probabilidad anual de cada salida, según edad y antigüedad."""
    ren = np.minimum(1, _escalon(S["renuncia"], ant) * S["factor_rotacion"])
    des = _escalon(S["despido"], ant)
    inv = _tabla(INVALIDEZ, edad) * S["factor_invalidez"]
    return ren, des, inv, mortalidad(edad, k, S)


def permanencia(edad, ant, S, años=HORIZONTE):
    """Para cada grupo de personas (edad y antigüedad de hoy) da, año por año:
    activo    parte del año que se espera que trabaje
    jubila    probabilidad de jubilarse en el año; ocurre en promedio a la mitad, porque la gente cumple años en cualquier mes
    muere     probabilidad de morir trabajando en el año
    qj, qm    probabilidad de morir ya jubilado: en un año completo y en lo que resta del año en que se jubila"""
    k = np.arange(años)
    x, s = edad[:, None] + k, ant[:, None] + k
    año = np.floor(s + 1e-9)  # en el año cada quien pasa de una antigüedad a la siguiente y cumple años, en promedio a la mitad: cada tasa pesa por el tiempo que le toca
    (r0, d0, i0, m0), (r1, d1, i1, m1), f = salidas(x, año, S, k), salidas(x + 1, año + 1, S, k), s - año
    ren, des, inv, mue = r0 + f * (r1 - r0), d0 + f * (d1 - d0), (i0 + i1) / 2, (m0 + m1) / 2
    q = np.minimum(1, ren + des + inv + mue)
    ultima = x + 1 >= S["edad_obligada"] - 1e-9  # x es la edad cumplida al empezar el año: durante el año cumple x + 1
    puede = (x + 1 >= S["edad_retiro"] - 1e-9) & (s + 0.5 >= S["servicio_retiro"] - 1e-9)
    j = np.where(ultima, 1.0, np.where(puede, S["se_jubila"], 0.0))
    vivo = np.cumprod(np.concatenate([np.ones((len(edad), 1)), (1 - j) * (1 - q)], 1), 1)[:, :-1]
    jubila, sale = vivo * j * (1 - q / 2), vivo * q * (1 - j / 2)
    return dict(k=k, x=x, s=s, activo=vivo - (sale + jubila) / 2, queda=vivo, jubila=jubila, muere=vivo * mue * (1 - j / 2), sale=sale, qj=mue, qm=mue / 2)


# ---------------------------------------------------------------- cláusulas

def faltan(edad, ant, S):
    """Años que le faltan a cada persona para cumplir la edad y el servicio que pide la jubilación."""
    return np.maximum(0, np.maximum(S["edad_retiro"] - edad, S["servicio_retiro"] - ant))


def con_pension(P, S):
    """Probabilidad de jubilarse con el servicio cumplido; a la edad obligada también se va quien no lo tiene."""
    return P["jubila"] * (P["s"] + 0.5 >= S["servicio_retiro"] - 1e-9)


def _aplica(c, edad, ant, S):
    """A quién cubre la cláusula: por años que le faltan para jubilarse, por antigüedad o por edad."""
    w = c.get("quien") or {}
    f = faltan(edad, ant, S)
    return ((edad >= w.get("edad_min", 0)) & (edad < w.get("edad_max", 999)) & (ant >= w.get("ant_min", 0)) & (ant < w.get("ant_max", 999)) &
            (f <= w.get("falta_max", 999) + 1e-9) & (f > w.get("falta_min", -1) + 1e-9)).astype(float)


def _cubre(c, x, s, P, S, prop):
    """A quién cubre la cláusula cada año. Quien cumple la edad o la antigüedad que pide empieza a recibirla.
    El corte se queda en quienes hoy cumplen cuando es un aumento ya firmado, cuando la cláusula es solo para los actuales o cuando reparte a la gente entre una jubilación y otra cosa."""
    fijo = c["tipo"] == "sueldo" or c["tipo"] in AL_SALIR or c.get("solo_actuales") or any(z.startswith("falta") for z in c.get("quien") or {}) or any(q["tipo"] in AL_SALIR and q.get("quien") for q in prop["clausulas"])
    return _aplica(c, x, s, S)[:, None] if fijo or not c.get("quien") else _aplica(c, P["x"], P["s"], S)


def por_pago(S):
    """Por cada peso de un pago que no es sueldo, como un bono: lo que gasta la empresa, lo que recibe la persona y lo que entra a su Afore e Infonavit.
    Lleva cuotas e impuestos, pero no hace crecer el aguinaldo ni la prima vacacional, que son la parte del aumento que no llega en el recibo."""
    k = S["en_el_recibo"]
    return max(1.0, (1 + S["carga"]) * k), S["neto_sueldo"] * k, S["al_ahorro"] * k


def flujo(c, P, ant, S):
    """Los pagos de la cláusula. «salario» dice cuántas veces el sueldo del padrón usa para pagar: 1.22 si paga con el integrado y el padrón trae el tabulado."""
    r, k = _flujo(c, P, ant, S), c.get("salario", 1.0) if c["tipo"] not in ("monto", "pago_unico") else 1.0
    if c.get("grava"):  # el pago lleva cuotas e impuestos: la empresa paga más y a la persona le llega menos
        cuesta, llega, _ = por_pago(S)
        r = (r[0] * cuesta, r[1] * cuesta, r[2] * llega)
    return r if k == 1 else tuple(z * k for z in r)


def _flujo(c, P, ant, S):
    """Pagos esperados de una cláusula por cada $1 de sueldo anual de hoy: (grupo, año).
    Devuelve el pago, la parte ya ganada con los años trabajados y lo que recibe la persona."""
    k, s, act = P["k"], P["s"], P["activo"]
    sueldo = ((1 + S["aumento"]) * (1 + S["merito"])) ** k
    dia, t, cero = 1 / 365, c["tipo"], np.zeros_like(act)
    if t == "sueldo":
        f = act * sueldo * c["puntos"]
        return f * (1 + S["carga"]), cero, f * S["neto_sueldo"]
    if t == "aguinaldo":
        f = act * sueldo * dia * c["dias"]
        return f, cero, f
    if t == "prima_vacacional":
        v = np.asarray(VACACIONES)[np.clip(np.floor(s + 1e-9), 0, len(VACACIONES) - 1).astype(int)]
        f = act * sueldo * dia * v * c["puntos"]
        return f, cero, f
    if t == "fondo_ahorro":  # la empresa aporta todo el año y la persona lo recibe en diciembre, medio año después en promedio
        f = act * sueldo * c["puntos"]
        return f, cero, (f + np.concatenate([np.zeros((len(f), 1)), f[:, :-1]], 1)) / 2
    if t == "monto":  # pesos fijos al mes para cada persona, como vales o apoyos; suben con la inflación
        f = act * (1 + c.get("incremento", S["inflacion"])) ** k * (12 * c["pesos"] / P["media"])[:, None]
        return f, cero, f
    if t == "pago_unico":  # pesos por persona, una sola vez, al firmar
        f = np.ones_like(act) * (k == 0) * (c["pesos"] / P["media"])[:, None]  # lo cobran todos, también quien se vaya después
        return f, cero, f
    if t == "pago_antiguedad":  # días de sueldo al cumplir N años, o cada año a partir de N
        completos = np.floor(s + 1 + 1e-9)
        toca = (completos >= c["cumple"]) & ((completos - c["cumple"]) % c.get("cada", 1) == 0) if c.get("repite") else (completos >= c["cumple"]) & (np.floor(s + 1e-9) < c["cumple"])
        f = act * toca * sueldo * dia * c["dias"]
        ganado = np.clip(ant[:, None] / np.where(c.get("repite"), np.maximum(completos, 1), c["cumple"]), 0, 1)
        return f, f * ganado, f
    if t == "defuncion":
        f = P["muere"] * sueldo * c["meses"] / 12
        return f, cero, f
    servicio = s + 0.5  # al jubilarse a mitad del año
    cumple, parte = servicio >= c.get("servicio", 0) - 1e-9, np.minimum(1, ant[:, None] / np.maximum(servicio, 1e-9))
    if t == "retiro_unico":  # días de sueldo por año de servicio, en un solo pago al jubilarse
        f = P["jubila"] * cumple * sueldo * dia * c["dias"] * servicio
        return f, f * parte, f
    if t == "jubilacion":  # pensión vitalicia: puntos del último sueldo por cada año de servicio
        nueva, sube = P["jubila"] * cumple * np.minimum(c["puntos"] * servicio, c.get("tope", 1.0)) * sueldo, 1 + c.get("incremento", S["inflacion"])
        r = []
        for n in (nueva, nueva * parte):
            f, a = np.zeros_like(act), np.zeros(len(ant))
            for i in range(act.shape[1]):  # a son las pensiones que ya venían; las nuevas cobran medio año
                f[:, i] = a * (1 - P["qj"][:, i] / 2) + n[:, i] * (1 - P["qm"][:, i] / 2) / 2
                a = (a * (1 - P["qj"][:, i]) + n[:, i] * (1 - P["qm"][:, i])) * sube
            r.append(f)
        return r[0], r[1], r[0]
    raise ValueError("No conozco la cláusula " + str(t))


LIGADAS_AL_SUELDO = {"aguinaldo", "prima_vacacional", "fondo_ahorro", "pago_antiguedad", "defuncion", "retiro_unico", "jubilacion"}
AL_SALIR = {"jubilacion", "retiro_unico", "defuncion"}  # no se pagan cada año: su costo anual es lo que habría que apartar


def descuento(tasa, años=HORIZONTE):
    return (1 + tasa) ** -(np.arange(años) + 0.5)


# ---------------------------------------------------------------- padrón

class Plantilla:
    """El padrón, agrupado por edad y antigüedad para que 50,000 personas tarden lo mismo que mil."""

    def __init__(self, padron, base="reconocida"):
        a = np.asarray([[float(r[0]), float(r[1]), float(r[2]), float(r[3])] for r in padron])
        self.edad, self.sueldo = a[:, 0], a[:, 3] * 365
        self.reconocida, self.nomina = a[:, 1], a[:, 2]
        self.ant = self.nomina if base == "nomina" else self.reconocida
        fino = 1e4 if len(a) <= 10000 else 10  # al día exacto; con más de 10,000 personas, por décimas de año, para que quepa en la memoria del navegador. Los años cumplidos son los mismos
        celdas, self.grupo = np.unique(np.stack([self.edad, np.floor(self.ant * fino + 1e-6) / fino], 1), axis=0, return_inverse=True)
        self.grupo = self.grupo.reshape(-1)
        self.x, self.s = celdas[:, 0], celdas[:, 1]
        self.w = np.bincount(self.grupo, self.sueldo, len(celdas))
        self.n = np.bincount(self.grupo, minlength=len(celdas))
        self.N = len(a)
        self.datos = [r[4] if len(r) > 4 and isinstance(r[4], dict) else {} for r in padron]

    def dato(self, clave, aplica=None, default=0):
        aplica = np.ones(self.N, dtype=bool) if aplica is None else aplica
        return np.asarray([d.get(clave, default) if usa else default for d, usa in zip(self.datos, aplica)], dtype=float)

    def faltan_datos(self, clave, aplica):
        def valido(n):
            if not isinstance(n, (int, float)) or not math.isfinite(n):
                return False
            if clave == "horas":
                return 0 < n <= 48
            if clave == "cubre":
                return n in (0, 1)
            return n >= 0 and int(n) == n
        return any(usa and not valido(fila.get(clave)) for fila, usa in zip(self.datos, aplica))

    def vida(self, S):
        return {**permanencia(self.x, self.s, S), "media": self.w / self.n}


def _altas(pl, S, años):
    """Quienes entran a cubrir cada salida en los próximos años: cuántos por año y cómo son al entrar."""
    e = np.asarray(S["entrada"], float)
    x, peso = e[:, 0], e[:, 1] / e[:, 1].sum()
    P, H = pl.vida(S), {**permanencia(x, np.zeros(len(x)), S), "media": np.full(len(x), S["sueldo_entrada"] * 365.0)}
    sale = (P["sale"] + P["jubila"]).T @ pl.n
    sale_h = (H["sale"] + H["jubila"]).T @ peso
    n = np.zeros(años)
    for t in range(años):
        n[t] = sale[t] + sum(n[u] * sale_h[t - u - 1] for u in range(t))
    return n, x, peso, H


# ---------------------------------------------------------------- lo que llama la app

def _pagos(prop, x, s, P, S, vp):
    """Los pagos de cada cláusula para cada grupo: a quién cubre, cuánto le sube el aumento de sueldo y, si cada persona escoge, con qué se queda."""
    vivas = [c for c in prop["clausulas"] if c.get("activa", True)]
    alza = np.zeros(len(x))  # cada persona con el aumento que le toca, aunque la propuesta traiga uno distinto por grupo
    for c in vivas:
        if c["tipo"] == "sueldo":
            alza += c["puntos"] * _aplica(c, x, s, S)
    r = []
    for c in vivas:
        if c["tipo"] in OPERATIVAS:
            continue
        z = [y * _cubre(c, x, s, P, S, prop) for y in flujo(c, P, s, S)]
        r.append((c, z, 1 + alza if c["tipo"] in LIGADAS_AL_SUELDO else np.ones(len(x))))
    opciones = [i for i, (c, _, _) in enumerate(r) if c["tipo"] in ("jubilacion", "fondo_ahorro")]
    if prop.get("elige") and len(opciones) > 1:  # se queda con la que más le vale; si le da lo mismo, con la primera
        vale = np.stack([r[i][1][2] @ vp for i in opciones])
        cual = np.argmax(vale, 0)
        for j, i in enumerate(opciones):
            c, z, a = r[i]
            r[i] = (c, [y * (cual == j)[:, None] for y in z], a)
    return r, alza


def _propuesta(prop, pl, P, S, v, vp):
    """Suma las cláusulas de una propuesta. v descuenta con la tasa de la empresa y vp con la de la persona."""
    pagos, alza = _pagos(prop, pl.x, pl.s, P, S, vp)
    F, G, U, lista, arrastre = 0, 0, 0, [], 0.0
    for c, (f, g, u), a in pagos:
        arrastre += float((pl.w * (a - 1)) @ (f @ v))
        cubre = (f != 0).any(1) if prop.get("elige") else _aplica(c, pl.x, pl.s, S) > 0
        lista.append(dict(tipo=c["tipo"], valor=float(pl.w @ (f @ v)), vale=float((pl.w * a) @ (u @ vp)), caja_inicial=float(pl.w @ f[:, 0]), balance=float((pl.w * a) @ (g @ v)), personas=int(pl.n[cubre].sum())))
        b = a[:, None]
        F, G, U = F + b * f, G + b * g, U + b * u
    for l in lista:
        if l["tipo"] == "sueldo" and l["valor"]:  # lo que el aumento sube a las demás cláusulas se le carga al aumento
            l["arrastre"] = arrastre
            l["valor"] += arrastre
            break
    if isinstance(F, int):
        F = G = U = np.zeros((len(pl.x), HORIZONTE))
    anual = pl.w @ F
    return dict(nombre=prop.get("nombre", ""), clausulas=lista, valor=float(anual @ v), caja_inicial=float(anual[0]), balance=float((pl.w @ G) @ v),
                anual=[float(z) for z in anual[:80]], por_grupo=U @ vp)


def valuar(caso=None):
    """Valúa las propuestas del caso y las compara, para la empresa y para cada persona."""
    c = completa(caso)
    _comprueba_valor(c)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P, v, vp = pl.vida(S), descuento(S["tasa"]), descuento(S["tasa_persona"])
    r = [_propuesta(p, pl, P, S, v, vp) for p in c["propuestas"]]
    nomina = P["activo"] * ((1 + S["aumento"]) * (1 + S["merito"])) ** P["k"]
    vp_nomina = float(pl.w @ (nomina @ v))
    if S.get("altas"):
        n, x, peso, H = _altas(pl, S, int(S["altas"]))
        w0 = S["sueldo_entrada"] * 365
        cero = np.zeros(len(x))
        for p, z in zip(c["propuestas"], r):
            q = _para_nuevos(p)
            z["altas"] = float(sum(n[t] * float((peso * a) @ (y[0] @ v)) * w0 * (_sube(k, S) / (1 + S["tasa"])) ** (t + 1) for k, y, a in _pagos(q, x, cero, H, S, vp)[0] for t in range(len(n))))
    for z in r:
        z["nivelado"] = z["valor"] / vp_nomina if vp_nomina else 0.0  # parte de la nómina que habría que apartar cada año
        z["cabe"] = z["valor"] + z.get("altas", 0.0) <= limite(c)
    out = dict(propuestas=r, autorizado=limite(c), personas=pl.N, nomina=float(pl.sueldo.sum()), edad=float(pl.edad.mean()), antiguedad=float(pl.ant.mean()),
               dia_nomina=float(pl.sueldo.sum() / 365))
    if len(r) > 1:
        a = np.round(r[0]["por_grupo"], 9)
        for z in r[1:]:  # cada propuesta contra la primera: a cuántas personas les vale más, igual o menos, y quiénes son las que pierden
            b = np.round(z["por_grupo"], 9)
            q = b < a - 1e-9
            z["mejor"], z["peor"] = int(pl.n[b > a + 1e-9].sum()), int(pl.n[q].sum())
            z["igual"] = pl.N - z["mejor"] - z["peor"]
            z["a_favor"] = z["mejor"] + z["igual"]
            z["pierden"] = dict(edad=[float(pl.x[q].min()), float(pl.x[q].max())], antiguedad_media=float(pl.n[q] @ pl.s[q] / pl.n[q].sum()), con_15_años=int(pl.n[q & (pl.s >= 15)].sum())) if q.any() else None
        out["mejor"], out["peor"], out["igual"] = (r[1][k] for k in ("mejor", "peor", "igual"))
        out["diferencia"] = r[0]["valor"] - r[1]["valor"]
        out["a_favor"], out["mayoria"] = out["mejor"] + out["igual"], (c.get("cubiertas") or pl.N) // 2 + 1  # LFT 390 Ter: mayoría de los cubiertos, no de los que votan
        if c.get("huelga"):
            out["huelga"] = huelga(c["huelga"], out["diferencia"], float(pl.sueldo.sum()), S)
    for z in r:
        z.pop("por_grupo")
    return out


def _al_salir(c):
    return [q["tipo"] for p in c["propuestas"] for q in p["clausulas"] if q.get("tipo") in AL_SALIR and q.get("activa", True)]


def _comprueba_valor(c):
    if c.get("vigente") or any(q["tipo"] in OPERATIVAS and q.get("activa", True) for p in c["propuestas"] for q in p["clausulas"]):
        raise ValueError("Para jornada, vacaciones adicionales, cobertura médica y prestaciones vigentes, usa el presupuesto y la proyección de diez años. Para el valor de jubilación, usa un caso con sus cláusulas monetarias.")


def limite(c):
    """Para el valor presente: el tope en pesos de hoy, si el caso lo trae; si no, lo autorizado."""
    return c.get("autorizado_valor") or c["autorizado"]


def _sube(c, S):
    """Cuánto crece de un año a otro lo que se le paga a quien entra: los pesos fijos, con su propio incremento; lo demás, con el sueldo."""
    return 1 + (c.get("incremento", S["inflacion"]) if c["tipo"] == "monto" else S["aumento"])


def _para_nuevos(p):
    """Las cláusulas que también cubren a quien entre después de la firma."""
    return {**p, "clausulas": [y for y in p["clausulas"] if not y.get("solo_actuales") and y["tipo"] != "pago_unico"]}


def _alcance(q, pl, S):
    return _aplica(q, pl.edad, pl.ant, S).astype(bool)


def _operativa(q, pl, S, alza, año):
    aplica = _alcance(q, pl, S)
    falta = errores(q, pl, aplica)
    if falta:
        raise ValueError(q["tipo"] + ": " + ", ".join(falta))
    return coste(q, pl, S, aplica, alza, año, por_pago)


def _anual_bruto(prop, pl, P, S):
    """Un año completo con la plantilla de hoy, cláusula por cláusula: lo que paga la empresa por cada persona y lo que le llega.
    Lo que se paga al salir entra como lo que habría que apartar cada año; para la persona, como un pago anual que le vale lo mismo mientras trabaje."""
    v, vp = descuento(S["tasa"]), descuento(S["tasa_persona"])
    lleno, r = {**P, "activo": np.ones_like(P["activo"])}, []
    pagos, alza = _pagos(prop, pl.x, pl.s, P, S, vp)
    nomina = P["activo"] * ((1 + S["aumento"]) * (1 + S["merito"])) ** P["k"]
    for q, (f, _, u), a in pagos:
        if q["tipo"] in AL_SALIR:
            paga = (f @ v) * pl.w.sum() / float(pl.w @ (nomina @ v))
            llega = (u @ vp) / np.maximum(nomina @ vp, 1.0)
        else:
            z = [y * _aplica(q, pl.x, pl.s, S)[:, None] for y in flujo(q, lleno, pl.s, S)]
            if prop.get("elige") and not u.any():
                z = [y * 0 for y in z]
            elif prop.get("elige"):
                z = [y * u.any(1)[:, None] for y in z]
            paga = z[0][:, 0]
            llega = z[2][:, 0]
            if q["tipo"] == "fondo_ahorro":  # el fondo del año se entrega completo en diciembre; si no cumple los requisitos, con impuestos
                llega = paga / por_pago(S)[0] * por_pago(S)[1] if q.get("grava") else paga
        w = (pl.w / pl.n)[pl.grupo] if q["tipo"] in ("monto", "pago_unico") else pl.sueldo  # los pesos fijos son iguales para todos, gane lo que gane cada quien
        r.append((q, (a * paga)[pl.grupo] * w, (a * llega)[pl.grupo] * w))
    for q in prop["clausulas"]:
        if q["tipo"] in OPERATIVAS and q.get("activa", True):
            f, u, _ = _operativa(q, pl, S, alza[pl.grupo], S["año"])
            r.append((q, f, u))
    return r


def _vigentes(prop, S):
    """Prestaciones pagadas hoy. Una cláusula puede reemplazar una por su id."""
    base = [q for q in S.get("_vigente", []) if q.get("activa", True)]
    sustituye = {q["reemplaza"] for q in prop["clausulas"] if q.get("activa", True) and q.get("reemplaza")}
    quedan = [q for q in base if q.get("id") not in sustituye]
    return base, quedan


def _incrementales(prop, S, bruto):
    base, quedan = _vigentes(prop, S)
    if not base:
        return bruto(prop)
    total = bruto({**prop, "clausulas": [*prop["clausulas"], *quedan]})
    actual = bruto({"clausulas": base})
    puestos = {id(q): i for i, (q, _, _) in enumerate(total)}
    reemplazos = {q["reemplaza"]: i for i, (q, _, _) in enumerate(total) if q.get("reemplaza")}
    for q, f, u in actual:
        i = puestos.get(id(q), reemplazos.get(q.get("id")))
        if i is None:
            total.append((q, -f, -u))
        else:
            t, g, v = total[i]
            total[i] = (t if t is not q else {**q, "vigente": True}, g - f, v - u)
    return total


def _anual(prop, pl, P, S):
    return _incrementales(prop, S, lambda p: _anual_bruto(p, pl, P, S))


def presupuesto(caso=None):
    """Lo que cuesta cada propuesta en un año completo, como se presupuesta, y lo que le llega a cada persona."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P, r = pl.vida(S), []
    for p in c["propuestas"]:
        z = _anual(p, pl, P, S)
        paga, llega = (sum((y[k] for y in z), np.zeros(pl.N)) for k in (1, 2))
        cl = [dict(tipo=q["tipo"], costo=float(f.sum()), llega=float(u.sum()), personas=int((f > 0).sum())) for q, f, u in z]
        r.append(dict(nombre=p.get("nombre", ""), clausulas=cl, costo=float(paga.sum()), cabe=bool(paga.sum() <= c["autorizado"] + .5), paga=paga, llega=llega))
    return dict(propuestas=r, autorizado=c["autorizado"], nomina=float(pl.sueldo.sum()), personas=pl.N)


CLASE = dict(sueldo="aumento", monto="vales", fondo_ahorro="fondo", pago_antiguedad="bono")
TOPE_FONDO = 0.13  # LISR, art. 27, fracción XI: más de 13% del sueldo ya no es fondo de ahorro


EXENTAS = {"monto", "fondo_ahorro"}


def _aparte(z, S, N):
    """Lo que no se ve en la suma del año: cuánto sube el pago de cada mes, cuánto entra a la Afore y a la vivienda de cada persona, y el costo después del ISR de la empresa."""
    mes, ahorro, isr, (cuesta, _, aparta) = np.zeros(N), np.zeros(N), 0.0, por_pago(S)
    for q, f, u in z:
        t, exenta = q["tipo"], q["tipo"] in EXENTAS and not q.get("grava")
        if t == "sueldo":
            mes += u * S["en_el_recibo"] / 12  # lo demás del aumento llega con el aguinaldo y la prima vacacional
        elif t == "monto":
            mes += u / 12
        elif t == "fondo_ahorro":
            mes -= (f / cuesta if q.get("grava") else f) / 12  # la persona aporta lo mismo que la empresa
        if t == "sueldo":
            ahorro += f / (1 + S["carga"]) * S["al_ahorro"]
        elif q.get("grava"):
            ahorro += f / cuesta * aparta
        if t == "servicio" and not q.get("efectivo"):
            exenta = True
        isr += float(f.sum()) * (1 - S["isr"] * (S["deducible"] if exenta else 1))
    return mes, ahorro, isr


def _pasan(q, f, pl, S, alza):
    """A cuántas personas les pasa del tope de ley: lo que excede ya paga cuotas o impuestos. Los topes son de todo lo que pone la empresa (fondo: LISR, art. 27, fracción XI; vales: Ley del Seguro Social, art. 27, fracción VI), así que cuentan también lo que ya se daba y no solo lo que sube."""
    if q.get("grava") or q["tipo"] not in EXENTAS:
        return 0
    recibe = (f != 0) & _alcance(q, pl, S)
    if q["tipo"] == "monto":
        return int((recibe & (q["pesos"] + q.get("ya", 0) > S["tope_vales"] + .5)).sum())
    parte = q["puntos"] + q.get("ya", 0)
    return int((recibe & ((parte > TOPE_FONDO + 1e-9) | (parte * q.get("salario", 1.0) * pl.sueldo * (1 + alza) > S["tope_fondo"] + .5))).sum())


def acuerdo(caso=None, figuras=1000, edades=(30, 50)):
    """Lo que enseña la app al mover algo: las dos propuestas en un año, por grupo de edad y por persona, y a cuántas personas les llega menos que con la petición."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P, g = pl.vida(S), np.searchsorted(edades, pl.edad, side="right")
    i = np.lexsort((pl.ant, pl.edad))[_elegidas(pl.N, figuras)]
    n, r, F, total, con = np.bincount(g, minlength=len(edades) + 1), [], [], [], []
    por = lambda y: np.bincount(g, y, len(n)) / np.maximum(n, 1)
    for p in c["propuestas"]:
        z = _anual(p, pl, P, S)
        paga, llega = (sum((y[k] for y in z), np.zeros(pl.N)) for k in (1, 2))
        parte = {k: np.zeros(pl.N) for k in ("aumento", "vales", "fondo", "bono", "otras")}
        for q, _, u in z:
            parte[CLASE.get(q["tipo"], "otras")] += u
        F.append({k: np.round(y[i]) for k, y in parte.items()})
        mes, ahorro, isr = _aparte(z, S, pl.N)
        alza = sum((q["puntos"] * _alcance(q, pl, S) for q in p["clausulas"] if q["tipo"] == "sueldo" and q.get("activa", True)), np.zeros(pl.N))
        total.append(llega)
        con.append(llega + ahorro)
        r.append(dict(nombre=p.get("nombre", ""), clausulas=[dict(tipo=q["tipo"], costo=float(f.sum()), llega=float(u.sum()), personas=int((f > 0).sum()), pasan=_pasan(q, f, pl, S, alza)) for q, f, u in z],
                      despues_isr=isr, mes=float(mes.mean()), ahorro=float(ahorro.mean()), promedio=float(llega.mean()), mes_grupos=por(mes), ahorro_grupos=por(ahorro),
                      costo=float(paga.sum()), llega=float(llega.sum()), cabe=bool(paga.sum() <= c["autorizado"] + .5), grupos=por(llega)))
    out = dict(propuestas=r, autorizado=c["autorizado"], nomina=float(pl.sueldo.sum()), personas=pl.N,
               grupos=[dict(personas=int(n[k]), antiguedad=float(pl.ant[g == k].mean()) if n[k] else 0.0) for k in range(len(n))],
               figuras=dict(renglon=i, edad=pl.edad[i], reconocida=pl.reconocida[i], nomina=pl.nomina[i], sueldo=pl.sueldo[i], grupo=g[i], cada_una=pl.N / len(i), llega=F))
    if len(r) > 1:
        out.update(_contra(total[0], total[1], pl, c), diferencia=r[0]["costo"] - r[1]["costo"], con_ahorro=int((con[1] >= con[0] - 1).sum()))
        if c.get("huelga"):
            h = out["huelga"] = huelga(c["huelga"], out["diferencia"], out["nomina"], S)
            neta = r[0]["despues_isr"] - r[1]["despues_isr"]  # la deducción del paro es completa; la de los vales y el fondo, parcial
            h.update(diferencia_isr=neta, dias_isr=neta / (h["costo_dia"] * (1 - S["isr"])) if h["costo_dia"] > 0 and S["isr"] < 1 else None)
    return out


def _contra(pide, da, pl, c):
    """Persona por persona, la segunda propuesta contra la primera. Un peso al año de diferencia se toma como igual."""
    d = da - pide
    q = d < -1
    return dict(mas=int((d > 1).sum()), igual=int((np.abs(d) <= 1).sum()), menos=int(q.sum()), a_favor=int((~q).sum()), mayoria=(c.get("cubiertas") or pl.N) // 2 + 1,  # LFT 390 Ter: mayoría de los cubiertos
                pierden=dict(promedio=float(-d[q].mean()), antiguedad=float(pl.ant[q].mean()), edad=[float(pl.edad[q].min()), float(pl.edad[q].max())], con_15_años=int((pl.ant[q] >= 15).sum())) if q.any() else None)


def _con(p, alza, fondo):
    """La misma propuesta con otro aumento general y otro fondo de ahorro. Un aumento que es solo para un grupo se queda como está."""
    otras = [q for q in p["clausulas"] if q["tipo"] not in ("sueldo", "fondo_ahorro") or q.get("activa") is False or q["tipo"] == "sueldo" and q.get("quien")]
    del_fondo = next((q for q in p["clausulas"] if q["tipo"] == "fondo_ahorro" and q.get("activa", True)), {})
    return {**p, "clausulas": [dict(tipo="sueldo", puntos=alza), {**del_fondo, "tipo": "fondo_ahorro", "puntos": fondo}, *otras]}


def combina(caso=None, pasos=61):
    """Todas las combinaciones de aumento y fondo de ahorro de la segunda propuesta, sin mover sus demás cláusulas.
    Para cada aumento: hasta qué fondo cabe en lo autorizado, desde qué fondo la mayoría recibe igual o más que con la petición y desde cuál nadie recibe menos.
    El costo y lo que llega son a·b en el aumento y el fondo, así que cuatro cuentas bastan para todo el mapa."""
    c = completa(caso)
    if len(c["propuestas"]) < 2:
        return None
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P, q = pl.vida(S), c["propuestas"][1]

    def cuenta(p):  # lo que cuesta, lo que llega a cada persona y eso mismo con lo que entra a su Afore y a su vivienda
        z = _anual(p, pl, P, S)
        da = sum((y[2] for y in z), np.zeros(pl.N))
        return float(sum(y[1].sum() for y in z)), np.stack([da, da + _aparte(z, S, pl.N)[1]])

    _, pide = cuenta(c["propuestas"][0])
    e = .01
    (k0, l0), (ka, la), (kf, lf), (kx, lx) = (cuenta(_con(q, a, f)) for a, f in ((0, 0), (e, 0), (0, e), (e, e)))
    kx, lx = (kx - ka - kf + k0) / e ** 2, (lx - la - lf + l0) / e ** 2
    ka, kf, la, lf = (ka - k0) / e, (kf - k0) / e, (la - l0) / e, (lf - l0) / e
    mayoria, aut = (c.get("cubiertas") or pl.N) // 2 + 1, c["autorizado"]

    def curvas(a):
        queda, uno = aut - k0 - a * ka, kf + a * kx
        cabe = queda / uno if uno > 1 else TOPE_FONDO if queda >= 0 else -1.0  # un fondo que no cubre a nadie no cuesta
        falta, da = pide - 1 - l0 - a * la, lf + a * lx
        f = np.where(falta <= 0, 0.0, np.where(da > 1e-9, falta / np.maximum(da, 1e-9), np.inf))
        o = np.sort(f[0])
        return cabe, float(o[mayoria - 1]) if mayoria <= pl.N else np.inf, float(o[-1]), float(f[1].max())

    alza = lambda p: sum(z["puntos"] for z in p["clausulas"] if z["tipo"] == "sueldo" and z.get("activa", True) and not z.get("quien"))
    pedido, puesto = alza(c["propuestas"][0]), alza(q)
    hasta = max(.10, math.ceil(100 * max(pedido, puesto) + 1) / 100)
    A = np.linspace(0, hasta, pasos)
    M = [curvas(a) for a in A]
    limpio = lambda z: None if not math.isfinite(z) else max(0.0, z)
    costo = lambda a, f: k0 + a * ka + f * kf + a * f * kx

    def mejor(k):
        """El aumento más alto que cabe y con el que nadie (k=2) o menos de la mitad (k=1) recibe menos; con k=3, nadie recibe menos aun contando su Afore y su vivienda. El fondo se lleva hasta el límite."""
        for m in range(int(round(1000 * max(pedido, puesto))), -1, -1):
            a = m / 1000
            z = curvas(a)
            f = min(TOPE_FONDO, math.floor(1000 * z[0] + 1e-6) / 1000)
            if f >= 0 and f >= z[k] - 1e-12:
                return dict(aumento=a, fondo=f, costo=costo(a, f), a_favor=int((l0 + a * la + f * lf + a * f * lx >= pide - 1)[0].sum()))
        return None

    # sin bajar de la inflación; si la oferta ya trae aumentos por grupo, el general puede quedar en cero
    piso = 0.0 if any(z["tipo"] == "sueldo" and z.get("activa", True) and z.get("quien") for z in q["clausulas"]) else min(S["inflacion"], pedido)
    arriba = lambda z: math.ceil(1000 * z - 1e-6) / 1000 if math.isfinite(z) else z  # a un decimal, hacia arriba, para que al correrla nadie quede abajo
    minimo = [(costo(a, z), a, z) for a in np.round(np.arange(piso, max(pedido, puesto) + 1e-9, .001), 3) for z in [arriba(curvas(a)[2])] if z <= TOPE_FONDO]
    m = min(minimo) if minimo else None
    return dict(aumento=A, cabe=[limpio(z[0]) if z[0] >= 0 else None for z in M], mayoria=[limpio(z[1]) for z in M], todos=[limpio(z[2]) for z in M], hasta=hasta, tope=TOPE_FONDO,
                nadie_pierde=mejor(2), con_mayoria=mejor(1), con_ahorro=mejor(3), minimo=dict(costo=m[0], aumento=m[1], fondo=m[2]) if m else None, fondo_que_cabe=limpio(curvas(puesto)[0]) if curvas(puesto)[0] >= 0 else None)


RECORTA = dict(puntos=.001, dias=1, pesos=10)  # lo que se puede bajar de una cláusula, y de cuánto en cuánto
PASO = {*RECORTA, "cumple", "cada", "meses", "servicio", "tope", "ya", "salario", "horas", "prima", "dias_relevo", "sueldo_relevo", "incremento", "neto",
        "ant_min", "ant_max", "edad_min", "edad_max", "falta_min", "falta_max"}  # los datos de una cláusula donde «busca» acepta una lista de valores


def recortes(caso=None):
    """La petición como viene, con una sola cláusula recortada hasta que el total cabe en lo autorizado. Es el trato más fácil de explicar: todo lo que piden, menos una cosa."""
    c = completa(caso)
    p, r = c["propuestas"][0], []
    corre = lambda cl: acuerdo({**c, "propuestas": [{**p, "clausulas": cl}]}, 1)["propuestas"][0]
    todo = corre(p["clausulas"])
    if todo["cabe"]:
        return r
    for i, q in enumerate(p["clausulas"]):
        k = next((z for z in RECORTA if z in q), None)
        if q.get("activa") is False or q["tipo"] in AL_SALIR or not k:
            continue
        con = lambda x: corre([*p["clausulas"][:i], {**q, k: x}, *p["clausulas"][i + 1:]])
        nada = con(0)["costo"]
        if todo["costo"] - nada < 1:
            continue
        x = q[k] * (c["autorizado"] - nada) / (todo["costo"] - nada)  # el costo sube en línea recta con cada cláusula
        x = round(math.floor(x / RECORTA[k] + 1e-6) * RECORTA[k], 4)
        z = con(max(0, x))
        r.append(dict(clausula=q["tipo"], campo=k, pedido=q[k], queda_en=x if x >= 0 else None, cabe=z["cabe"], costo=round(z["costo"]), despues_isr=round(z["despues_isr"]),
                      mes=round(z["mes"]), promedio=round(z["promedio"]), menos_que_la_peticion=round(todo["promedio"] - z["promedio"]), **(dict(abajo_de_la_inflacion=bool(x < c["supuestos"]["inflacion"] - 1e-9)) if q["tipo"] == "sueldo" else {})))
    return r


def riesgos(caso=None):
    """Qué pasa con las dos propuestas si cambia lo que nadie controla o lo que falta comprobar."""
    c = completa(caso)
    S, r = c["supuestos"], []
    pasada = lambda q: (lambda z: dict(costo=[y["costo"] for y in z["propuestas"]], cabe=[y["cabe"] for y in z["propuestas"]], a_favor=z.get("a_favor")))(acuerdo(q, 1))
    for k, d in (("carga", .05), ("neto_sueldo", -.05)):
        r.append(dict(supuesto=k, de=S[k], a=round(S[k] + d, 4), **pasada({**c, "supuestos": {**S, k: round(S[k] + d, 4)}})))
    otra = "nomina" if c["base_antiguedad"] == "reconocida" else "reconocida"
    r.append(dict(supuesto="base_antiguedad", de=c["base_antiguedad"], a=otra, **pasada({**c, "base_antiguedad": otra})))
    return r


def por_año(caso=None, años=10):
    """Lo que paga la empresa cada año si cubre cada salida el mismo día con alguien nuevo, en pesos de ese año y en pesos de hoy, por cláusula."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P, vp = pl.vida(S), descuento(S["tasa_persona"])
    n, x, peso, H = _altas(pl, S, años)
    r, w0, cero, hoy = [], S["sueldo_entrada"] * 365, np.zeros(len(x)), (1 + S["inflacion"]) ** -np.arange(float(años))
    def bruto(p):
        partes = {}
        pagos, alza = _pagos(p, pl.x, pl.s, P, S, vp)
        for q, (f, _, _), a in pagos:
            k = CLASE.get(q["tipo"], "otras")
            partes[k] = partes.get(k, 0) + ((pl.w * a) @ f)[:años]
        for q, (f, _, _), a in _pagos(_para_nuevos(p), x, cero, H, S, vp)[0]:
            k, nueva = CLASE.get(q["tipo"], "otras"), ((peso * a) @ f) * w0
            medio = float((peso * a) @ (f[:, 0] / H["activo"][:, 0])) * w0 / 2  # las salidas ocurren en promedio a mitad del año: quien entra trabaja la otra mitad
            for u in range(años):
                partes[k][u] += n[u] * _sube(q, S) ** u * medio
                partes[k][u + 1:] += n[u] * _sube(q, S) ** (u + 1) * nueva[:años - u - 1]
        for q in p["clausulas"]:
            if q["tipo"] not in OPERATIVAS or not q.get("activa", True):
                continue
            k = "apoyo" if q.get("efectivo") else q["tipo"]
            serie = np.array([_operativa(q, pl, S, alza[pl.grupo], S["año"] + i)[0].sum() for i in range(años)])
            partes[k] = partes.get(k, 0) + serie
        return partes

    for p in c["propuestas"]:
        base, quedan = _vigentes(p, S)
        partes = bruto({**p, "clausulas": [*p["clausulas"], *quedan]})
        if base:
            for k, z in bruto({"clausulas": base}).items():
                partes[k] = partes.get(k, 0) - z
        t = sum(partes.values(), np.zeros(años))
        r.append(dict(nombre=p.get("nombre", ""), anual=t, hoy=t * hoy, partes={k: z * hoy for k, z in partes.items()}))
    return dict(propuestas=r)


EDADES_CRUCE = (30, 40, 50)
ANTIGUEDADES_CRUCE = (5, 10, 15)


def cruce(padron, edad=(0, 99), ant=(0, 99), base="reconocida", cubiertas=None):
    """Filas de edad cumplida y columnas de antigüedad que se completa este año."""
    P = np.asarray([g[:4] for g in padron], dtype=float)
    x, s = P[:, 0], P[:, 2 if base == "nomina" else 1] + 1
    T = np.zeros((4, 4), dtype=int)
    np.add.at(T, (np.digitize(x, EDADES_CRUCE), np.digitize(s, ANTIGUEDADES_CRUCE)), 1)
    grupo = (x >= edad[0]) & (x < edad[1]) & (s >= ant[0]) & (s < ant[1])
    return dict(tabla=T.tolist(), por_antiguedad=T.sum(0).tolist(), por_edad=T.sum(1).tolist(),
                grupo=int(grupo.sum()), edad=list(edad), ant=list(ant), mayoria=(cubiertas or len(P)) // 2 + 1)


def poco_mas(caso=None):
    """El costo adicional y lo que recibe la gente, con los sueldos de hoy."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    P = pl.vida(S)
    todos = np.ones(pl.N, dtype=bool)
    def cuenta(q):
        if q["tipo"] in OPERATIVAS:
            if falta := errores(q, pl, todos):
                return dict(faltan=falta)
            f, u, medidas = _operativa(q, pl, S, np.zeros(pl.N), S["año"])
            return dict(costo=float(f.sum()), llega=float(u.sum()), persona=float(u.mean()),
                        **{k: float(v.mean()) if isinstance(v, np.ndarray) else v for k, v in medidas.items()})
        z = _anual({"clausulas": [q]}, pl, P, S)
        u = float(sum(v.sum() for _, _, v in z))
        return dict(costo=float(sum(f.sum() for _, f, _ in z)), llega=u, persona=u / pl.N, despues_isr=_aparte(z, S, pl.N)[2])

    r = {
        "aumento": cuenta(dict(tipo="sueldo", puntos=.01)),
        "aguinaldo": cuenta(dict(tipo="aguinaldo", dias=1, grava=True)),
        "fondo": cuenta(dict(tipo="fondo_ahorro", puntos=.01)),
        "vales": cuenta(dict(tipo="monto", pesos=100)),
        "vacaciones": cuenta(dict(tipo="vacaciones", dias=1, prima=S.get("prima_vacacional", .25), dias_relevo=S.get("dias_relevo", 294))),
        "hora": cuenta(dict(tipo="jornada", horas=horas_ley(S["año"]) - 1)),
    }
    seguro = next((q for p in c["propuestas"] for q in p["clausulas"] if q["tipo"] == "servicio" and q.get("activa", True)
                   and q.get("cobertura", "familia") == "familia" and not q.get("efectivo")), None)
    if seguro and isinstance(seguro.get("prima"), (int, float)):
        r["seguro"] = dict(costo=100 * seguro["prima"], asegurados=100)
    return r


def _beneficios_operativos(p, pl, S):
    """Tiempo y cobertura por persona, contra la prestación que ya tenía."""
    base, quedan = _vigentes(p, S)
    medidas = ("horas_libres", "dias_libres", "asegurados")
    beneficios = {k: np.zeros(pl.N) for k in medidas}
    detalle = []
    for signo, clausulas in ((1, [*p["clausulas"], *quedan]), (-1, base)):
        alza = sum((q["puntos"] * _alcance(q, pl, S) for q in clausulas if q["tipo"] == "sueldo" and q.get("activa", True)), np.zeros(pl.N))
        for q in clausulas:
            if q["tipo"] not in OPERATIVAS or not q.get("activa", True):
                continue
            f, u, d = _operativa(q, pl, S, alza, S["año"])
            for k in medidas:
                beneficios[k] += signo * d.get(k, 0)
            if signo == 1 and q in p["clausulas"]:
                detalle.append(dict(tipo=q["tipo"], efectivo=q.get("efectivo", False), aportacion=q.get("aportacion", False),
                                    costo=float(f.sum()), llega=float(u.sum()),
                                    personas=int((f > 0).sum()), **{k: float(y.sum()) if isinstance(y, np.ndarray) else y for k, y in d.items()}))
    return beneficios, detalle


def calendario_jornada(caso, años=10):
    """Calendario por propuesta y plazas de relevo contra la jornada de ley."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    r = []
    for p in c["propuestas"]:
        _, quedan = _vigentes(p, S)
        activas = [q for q in [*p["clausulas"], *quedan] if q.get("activa", True)]
        alza = sum((q["puntos"] * _alcance(q, pl, S) for q in activas if q["tipo"] == "sueldo"), np.zeros(pl.N))
        serie = {}
        for q in activas:
            if q["tipo"] != "jornada":
                continue
            for k in range(años):
                año = S["año"] + k
                costo, _, datos = _operativa(q, pl, S, alza, año)
                deflactor = (1 + S["inflacion"]) ** k
                datos["aumento_por_ley"] /= deflactor
                serie.setdefault(año, []).append({**datos, "costo": float(costo.sum()) / deflactor})
        r.append(serie)
    return r


def _tope(c):
    """Resta de lo autorizado lo que va aparte y la gente que se apartó de la lista. Deja en el caso lo que queda y regresa la cuenta, una sola vez por caso."""
    n = len(c["padron"])
    todas, aparte = c.get("cubiertas") or n, c.get("aparte") or 0
    if c.get("_tope") or c.get("autorizado") is None or not (aparte or todas > n):
        return None
    queda = (c["autorizado"] - aparte) * n / max(n, todas)
    r = dict(autorizado=c["autorizado"], aparte=aparte, personas_apartadas=max(0, todas - n), queda_para_las_clausulas=round(queda))
    c["autorizado"], c["_tope"] = queda, True
    return r


def negociacion(caso=None):
    """El informe de la app: dinero, tiempo y cobertura por separado y contra lo vigente."""
    c = completa(caso)
    S, padron = c["supuestos"], c["padron"]
    tope = _tope(c)  # la app abre el mismo caso.json de la guía: también aquí se resta lo que va aparte
    A = acuerdo(c, 1)
    A.pop("figuras")
    if tope:
        A["limite"] = tope
    nomina = presupuesto({**c, "base_antiguedad": "nomina"})["propuestas"]
    pl = Plantilla(padron, c["base_antiguedad"])
    P = pl.vida(S)
    foco = empresas.FOCOS.get(c.get("empresa"), ((0, 99), (0, 99)))
    A["cruce"] = cruce(padron, *foco, base=c["base_antiguedad"], cubiertas=c.get("cubiertas"))
    A["poco"] = poco_mas(c)
    A["revision"] = revisar_padron(padron, S["salario_minimo"])
    A["año"] = S["año"]
    A["ley"] = horas_ley(S["año"])
    grupos = np.digitize(pl.ant + 1, ANTIGUEDADES_CRUCE)
    con_ahorro = []
    for p, informe, n, y, jornada in zip(c["propuestas"], A["propuestas"], nomina, por_año(c)["propuestas"], calendario_jornada(c)):
        z = _anual(p, pl, P, S)
        mes, ahorro, _ = _aparte(z, S, pl.N)
        recibe = sum((u for _, _, u in z), np.zeros(pl.N))
        con_ahorro.append(recibe + ahorro)
        beneficio, detalle = _beneficios_operativos(p, pl, S)
        informe["costos"] = [
            dict(tipo=q["tipo"], vigente=q.get("vigente", False), efectivo=q.get("efectivo", False),
                 costo=float(f.sum()), personas=int((np.abs(f) > 1e-9).sum()))
            for q, f, _ in z
        ]
        informe["detalle"] = detalle
        informe["calendario_jornada"] = {a: [{k: v for k, v in q.items() if k != "horas_libres"} for q in lista] for a, lista in jornada.items()}
        informe["pagos"] = {"mes": mes, "año": recibe, "ahorro": ahorro, **beneficio}
        informe["por_antiguedad"] = [
            {k: float(v[grupos == i].mean()) for k, v in informe["pagos"].items()} if (grupos == i).any() else None
            for i in range(4)
        ]
        informe.pop("pagos")
        informe["con_fecha_nomina"] = n["costo"]
        informe["clausulas_con_fecha_nomina"] = n["clausulas"]
        informe["diez"] = y["hoy"]
        informe["partes_diez"] = y["partes"]
    if c.get("huelga") and len(A["propuestas"]) > 1:
        p, o = A["propuestas"][:2]
        diferencia = float(np.sum(p["diez"] - o["diez"]))
        A["huelga_diez"] = {"diferencia": diferencia, **huelga(c["huelga"], diferencia, A["nomina"], S)}
        def neto(z):
            return sum(float(v.sum()) * (1 - S["isr"] * (S["deducible"] if k in ("fondo", "vales", "servicio") else 1)) for k, v in z["partes_diez"].items())
        dif = neto(p) - neto(o)
        dia = A["huelga_diez"]["costo_dia"] * (1 - S["isr"])
        A["huelga_diez"]["despues_isr"] = {"dif": dif, "dia": dia, "dias": dif / dia if dia > 0 else None}
    if len(con_ahorro) > 1:
        d = con_ahorro[1] - con_ahorro[0]
        abajo = d < -1
        A["ahorro_comparado"] = dict(
            costo=A["propuestas"][1]["costo"], menor=float(d.min()),
            grupos=[float(d[grupos == i].mean()) if (grupos == i).any() else None for i in range(4)],
            quedan_abajo=int(abajo.sum()), abajo=float(-d[abajo].mean()) if abajo.any() else 0.,
            abajo_con_bono=int((abajo & (grupos == 3)).sum()),
            arriba=float(d[~abajo].mean()) if (~abajo).any() else 0.,
        )
    return A


def huelga(h, diferencia, nomina, S):
    """Cuántos días de paro le cuestan a la empresa lo mismo que la distancia entre las dos propuestas, y qué pierde una persona por día."""
    pagan = h.get("caidos", 0.0)  # parte de los salarios caídos que acaba pagando la empresa
    dia = h["margen_dia"] - nomina * (1 + S["carga"]) / 365 * (1 - pagan)
    return dict(costo_dia=dia, dias=diferencia / dia if dia > 0 else None, persona_dia=(1 - pagan) / 365)


def _unitarios(c):
    """Costo y valor por persona de la jubilación y de cada $1 de fondo de ahorro, para mover el corte sin volver a proyectar."""
    S, pl = c["supuestos"], Plantilla(c["padron"], c["base_antiguedad"])
    P = pl.vida(S)
    jub = next((q for p in reversed(c["propuestas"]) for q in p["clausulas"] if q["tipo"] == "jubilacion"), None)
    if jub is None:
        raise ValueError("El mapa de jubilación necesita una cláusula de jubilación")
    J = flujo(jub, P, pl.s, S)[0]
    A, _, R = flujo(dict(tipo="fondo_ahorro", puntos=1.0), P, pl.s, S)  # A es lo que aporta la empresa; R, lo que la persona recibe en diciembre
    v, vp = descuento(S["tasa"]), descuento(S["tasa_persona"])
    return pl, J, A, R, J @ v, A @ v, J @ vp, R @ vp


def corte(caso=None, valor=6, puntos=0.05, regla="faltan"):
    """Un solo acuerdo del mapa."""
    m = mapa(caso, regla, [valor], [puntos])
    return {k: m[k][0][0] for k in CUENTAS}


CUENTAS = ("valor", "caja_inicial", "mejor", "igual", "peor", "con_jubilacion", "jubilacion", "fondo")
REGLAS = dict(faltan=list(range(0, 43)), antiguedad=list(range(0, 36)), elige=[i / 100 for i in range(6, 31)])


def mapa(caso=None, regla="faltan", cortes=None, puntos=None):
    """Todos los acuerdos posibles entre jubilación para unos y fondo de ahorro para los demás, contra la primera propuesta.
    Las otras cláusulas de la segunda propuesta se quedan como están. La regla dice quién recibe la jubilación:
    faltan       a quienes les faltan tantos años o menos para poder jubilarse
    antiguedad   quienes hoy tienen tantos años de antigüedad o más
    elige        cada persona escoge; en lugar del corte se mueve la tasa con la que valora el dinero futuro"""
    c = completa(caso)
    _comprueba_valor(c)
    S = c["supuestos"]
    pl, J, A, R, cj, ca, vj, va = _unitarios(c)
    P, v, vp = pl.vida(S), descuento(S["tasa"]), descuento(S["tasa_persona"])
    pide, ofrece = c["propuestas"][0], c["propuestas"][-1]
    resto = {**ofrece, "clausulas": [q for q in ofrece["clausulas"] if q["tipo"] not in ("jubilacion", "fondo_ahorro")]}
    pagos, alza = _pagos(resto, pl.x, pl.s, P, S, vp)
    otros = _propuesta(resto, pl, P, S, v, vp)
    cj, ca, vj, va = (z * (1 + alza) for z in (cj, ca, vj, va))
    va1, vb1 = _propuesta(pide, pl, P, S, v, vp)["por_grupo"], otros["por_grupo"]
    cortes, puntos = cortes or REGLAS[regla], [i / 200 for i in range(0, 17)] if puntos is None else puntos
    falta = faltan(pl.x, pl.s, S)
    r = {k: [] for k in CUENTAS}
    for e in cortes:
        f = {k: [] for k in CUENTAS}
        if regla == "elige":
            d = descuento(e)
            vj, va = (J @ d) * (1 + alza), (R @ d) * (1 + alza)
            va1, vb1 = _propuesta(pide, pl, P, S, v, d)["por_grupo"], _propuesta(resto, pl, P, S, v, d)["por_grupo"]
        for p in puntos:
            con = falta <= e + 1e-9 if regla == "faltan" else pl.s >= e - 1e-9 if regla == "antiguedad" else vj >= p * va
            sin = ~con
            y = (float(pl.w[con] @ cj[con]), p * float(pl.w[sin] @ ca[sin]))
            dif = round_(np.where(con, vj, p * va) + vb1 - va1)
            n = int(pl.n[dif > 0].sum()), int(pl.n[dif < 0].sum())
            caja = float((pl.w * (1 + alza))[con] @ J[con, 0]) + p * float((pl.w * (1 + alza))[sin] @ A[sin, 0]) + otros["caja_inicial"]
            for k, z in zip(CUENTAS, (sum(y) + otros["valor"], caja, n[0], pl.N - sum(n), n[1], int(pl.n[con].sum()), *y)):
                f[k].append(z)
        for k in CUENTAS:
            r[k].append(f[k])
    return dict(regla=regla, cortes=cortes, puntos=puntos, autorizado=limite(c), personas=pl.N, mayoria=(c.get("cubiertas") or pl.N) // 2 + 1, otros=otros["valor"], **r)


def round_(z):
    return np.round(z, 9)


def tasa_indiferente(caso=None, puntos=0.05):
    """A qué tasa le da lo mismo a cada grupo la jubilación o el fondo. Si la persona descuenta a más que eso, prefiere el fondo."""
    c = completa(caso)
    pl, J, _, R, *_ = _unitarios(c)
    lo, hi, t = np.full(len(pl.x), -0.5), np.full(len(pl.x), 3.0), np.arange(HORIZONTE) + 0.5
    for _ in range(60):
        m = (lo + hi) / 2
        d = np.exp(-np.log1p(m)[:, None] * t)
        gana = puntos * (R * d).sum(1) > (J * d).sum(1)
        lo, hi = np.where(gana, lo, m), np.where(gana, m, hi)
    r = np.where(J.sum(1) <= 1e-12, -0.5, hi)[pl.grupo]
    return dict(tasas=[float(z) for z in np.round(r, 6)], mediana=float(np.median(r)))


def persona(caso=None, edad=28, antiguedad=3.5, sueldo=435.0):
    """Qué le cuesta a la empresa y qué vale para una persona cada cláusula de cada propuesta."""
    c = completa(caso)
    S = c["supuestos"]
    x, s, w = np.array([float(edad)]), np.array([float(antiguedad)]), sueldo * 365
    P = {**permanencia(x, s, S), "media": np.array([w])}
    v, vp = descuento(S["tasa"]), descuento(S["tasa_persona"])
    props, todo = [], []
    for p in c["propuestas"]:
        pagos = _pagos(p, x, s, P, S, vp)[0]
        cl = [dict(tipo=q["tipo"], costo=float(w * a[0] * f[0] @ v), valor=float(w * a[0] * u[0] @ vp), caja_inicial=float(w * a[0] * f[0, 0])) for q, (f, _, u), a in pagos if u.any()]
        todo.append(sum((a[0] * u[0] for _, (_, _, u), a in pagos), np.zeros(HORIZONTE)))
        props.append(dict(nombre=p.get("nombre", ""), clausulas=cl, costo=sum(z["costo"] for z in cl), valor=sum(z["valor"] for z in cl)))
    # la tasa a la que las dos propuestas le valen lo mismo, si existe entre 0% y 60%
    r, igual = np.linspace(0, .6, 601), None
    d = np.array([(todo[0] - todo[-1]) @ descuento(i) for i in r])
    cruce = np.nonzero(np.sign(d[:-1]) * np.sign(d[1:]) < 0)[0]
    if len(cruce):
        i = cruce[0]
        igual = float(r[i] + (r[i + 1] - r[i]) * d[i] / (d[i] - d[i + 1]))
    return dict(edad=edad, antiguedad=antiguedad, sueldo_anual=w, llega=float(con_pension(P, S).sum()), sigue=[float(z) for z in P["queda"][0, :48]], faltan=float(faltan(x, s, S)[0]), indiferente=igual, propuestas=props)


def llegan(caso=None, menores_de=30):
    """De quienes hoy tienen menos de esa edad, qué parte se jubila en la empresa."""
    c = completa(caso)
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    j = con_pension(pl.vida(c["supuestos"]), c["supuestos"]).sum(1)
    q = pl.x < menores_de
    return dict(personas=int(pl.n[q].sum()), llegan=float(pl.n[q] @ j[q]), todos=float(pl.n @ j))


def sensibilidad(caso=None):
    """Cada supuesto a un valor razonable más alto y más bajo: cuánto se mueve cada propuesta."""
    c = completa(caso)
    S0 = c["supuestos"]
    cambios = [("tasa", S0["tasa"] - .01, S0["tasa"] + .01), ("aumento", S0["aumento"] - .01, S0["aumento"] + .01), ("factor_rotacion", .5, 1.5), ("factor_mortalidad", .8, 1.2),
               ("inflacion", S0["inflacion"] - .01, S0["inflacion"] + .01), ("se_jubila", .3, .9)]
    r = []
    for k, a, b in cambios:
        f = [[(z["valor"] + z.get("altas", 0.0)) for z in valuar({**c, "supuestos": {**S0, k: q}})["propuestas"]] for q in (a, b)]
        r.append(dict(supuesto=k, bajo=a, alto=b, con_bajo=f[0], con_alto=f[1]))
    return dict(base=[z["valor"] + z.get("altas", 0.0) for z in valuar(c)["propuestas"]], cambios=r)


def simular(caso=None, veces=4000, semilla=11):
    """Miles de futuros: cada persona renuncia, llega o muere por su cuenta, y la tasa, los aumentos, la rotación y la longevidad cambian para todos a la vez."""
    c = completa(caso)
    S0, r, rng = c["supuestos"], [], np.random.default_rng(semilla)
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    # lo que cambia para todos: se valúa en una malla de casos y se interpola en logaritmos
    ejes = dict(tasa=.01, aumento=.0075, factor_rotacion=.25, factor_mortalidad=.12)
    z = {k: rng.standard_normal(veces) for k in ejes}
    base = np.array([p["valor"] for p in valuar({**c, "supuestos": {**S0, "altas": 0}})["propuestas"]])
    log = np.zeros((veces, len(base)))
    for k, d in ejes.items():
        alto, bajo = (np.array([p["valor"] for p in valuar({**c, "supuestos": {**S0, "altas": 0, k: S0[k] + g * d}})["propuestas"]]) for g in (1, -1))
        a, b = np.log(np.maximum(alto, 1) / np.maximum(base, 1)), np.log(np.maximum(bajo, 1) / np.maximum(base, 1))
        log += np.outer(z[k], (a - b) / 2) + np.outer(z[k] ** 2, (a + b) / 2)
    # lo que le pasa a cada quien: con cientos de personas, la suma de sus vidas se reparte como una normal con la media y la varianza exactas
    P, v, w2 = pl.vida(S0), descuento(S0["tasa"]), np.bincount(pl.grupo, pl.sueldo ** 2, len(pl.x))
    for i, p in enumerate(c["propuestas"]):
        var = 0.0
        for q, (_, _, u), a in _pagos(p, pl.x, pl.s, P, S0, descuento(S0["tasa_persona"]))[0]:
            if q["tipo"] == "jubilacion":
                pension, uno, dos = _renta(q, P, S0)
                x = a[:, None] * pension * v * u.any(1)[:, None]
                var += float(w2 @ ((P["jubila"] * x ** 2 * dos).sum(1) - (P["jubila"] * x * uno).sum(1) ** 2))
        total = np.maximum(base[i] * np.exp(log[:, i]) + rng.standard_normal(veces) * var ** 0.5, 0)
        alto = max(float(np.quantile(total, .99)), limite(c) * 1.15)
        h, _ = np.histogram(total, 44, (0, alto))
        r.append(dict(p5=float(np.quantile(total, .05)), p50=float(np.quantile(total, .5)), p95=float(np.quantile(total, .95)), cabe=float((total <= limite(c)).mean()), cuenta=h, orilla=alto, azar=var ** 0.5))
    return dict(veces=veces, propuestas=r)


def _renta(q, P, S):
    """Para quien se jubila en cada año: su pensión inicial y la media y el segundo momento del valor de cobrar $1 de pensión mientras viva."""
    k, s, qj, qm = P["k"], P["s"] + 0.5, P["qj"], P["qm"]
    pension = np.minimum(q["puntos"] * s, q.get("tope", 1.0)) * ((1 + S["aumento"]) * (1 + S["merito"])) ** k * (s >= q.get("servicio", 0) - 1e-9)
    g = (1 + q.get("incremento", S["inflacion"])) / (1 + S["tasa"])
    uno, dos, m1, m2 = np.zeros_like(qj), np.zeros_like(qj), np.zeros(len(qj)), np.zeros(len(qj))
    for i in range(qj.shape[1] - 1, -1, -1):  # m1 y m2: desde el año siguiente
        m, y = qm[:, i], 1 - qm[:, i]
        uno[:, i], dos[:, i] = m / 4 + y * (0.5 + g * m1), m / 16 + y * (0.25 + g * m1 + g * g * m2)
        m, y = qj[:, i], 1 - qj[:, i]
        m1, m2 = m / 2 + y * (1 + g * m1), m / 4 + y * (1 + 2 * g * m1 + g * g * m2)
    return pension, uno, dos


def _elegidas(N, n):
    """Qué renglones del padrón se dibujan cuando hay más personas que figuras."""
    return np.arange(N) if N <= n else np.floor((np.arange(n) + 0.5) * N / n).astype(int)


GRUPO = dict(jubilacion="jubilacion", retiro_unico="jubilacion", fondo_ahorro="fondo")


def futuro(caso=None, semilla=1, figuras=1000):
    """Un futuro posible: sortea la vida de cada persona, año por año, y suma lo que pagaría cada propuesta en ese futuro."""
    c = completa(caso)
    S = c["supuestos"]
    pl = Plantilla(c["padron"], c["base_antiguedad"])
    i = np.lexsort((pl.ant, pl.edad))[_elegidas(pl.N, figuras)]
    P, rng = pl.vida(S), np.random.default_rng(semilla)
    g, n, H = pl.grupo[i], len(i), HORIZONTE
    # en qué año sale o se jubila; las dos cosas son excluyentes y suman 1
    acum = np.cumsum(np.concatenate([P["jubila"], P["sale"]], 1), 1)[g]
    j = (acum < (rng.random(n) * acum[:, -1])[:, None]).sum(1)
    jub, t = j < H, j % H
    muere = np.full(n, H)
    vivo = jub.copy()
    for k in range(H):
        cae = vivo & (k >= t) & (rng.random(n) < np.where(k == t, P["qm"][g, k], P["qj"][g, k]))
        muere[cae] = k
        vivo &= ~cae
    k = np.arange(H)
    antes, justo = k < t[:, None], k == t[:, None]
    porque = P["muere"][g, t] / np.maximum(P["sale"][g, t], 1e-12)  # de quienes salen ese año, qué parte es por muerte
    fallece = ~jub & (rng.random(n) < porque)
    R = dict(k=k, media=P["media"][g], x=P["x"][g], s=P["s"][g], activo=np.where(antes, 1.0, np.where(justo, 0.5, 0.0)), jubila=(justo & jub[:, None]).astype(float),
             muere=(justo & fallece[:, None]).astype(float), qj=(k == muere[:, None]).astype(float), qm=(k == muere[:, None]).astype(float))
    w, vp, v = pl.sueldo[i] * pl.N / n, descuento(S["tasa_persona"]), descuento(S["tasa"])
    pagos, partes = [], []
    for p in c["propuestas"]:
        E, _ = _pagos(p, pl.x, pl.s, P, S, vp)  # quién recibe cada cláusula se decide hoy, con lo esperado
        f = dict(jubilacion=np.zeros(H), fondo=np.zeros(H), otras=np.zeros(H))
        for q, (_, _, u), a in E:
            f[GRUPO.get(q["tipo"], "otras")] += w @ (a[g][:, None] * flujo(q, R, pl.s[g], S)[0] * u.any(1)[g][:, None])
        pagos.append(sum(f.values()))
        partes.append({z: y[:80] for z, y in f.items()})
    return dict(sale=np.where(jub, H, t), jubila=np.where(jub & (P["s"][g, t] + 0.5 >= S["servicio_retiro"] - 1e-9), t, H), muere=muere, anual=[z[:80] for z in pagos], partes=partes, valor=[float(z @ v) for z in pagos], semilla=semilla)


# ---------------------------------------------------------------- leer y revisar el padrón del visitante

NOMBRES = dict(
    clave=["clave", "no empleado", "no emp", "num empleado", "numero de empleado", "numero empleado", "empleado", "id", "employee id", "employee no", "employee number"],
    nacimiento=["fecha de nacimiento", "nacimiento", "f nac", "fec nac", "birth", "date of birth", "dob", "birthdate"],
    ingreso=["fecha de antiguedad", "antiguedad reconocida desde", "fecha antiguedad", "seniority date", "recognized seniority date", "adjusted hire date"],
    alta=["fecha de ingreso", "fecha ingreso", "ingreso", "fecha de alta", "alta", "hire date", "start date"],
    edad=["edad", "age"],
    antiguedad=["antiguedad reconocida", "antiguedad", "años de servicio", "recognized seniority", "seniority", "years of service", "service"],
    antiguedad_nomina=["antiguedad nomina", "antiguedad en nomina", "antiguedad de nomina", "payroll seniority"],
    sueldo=["sueldo diario base", "salario diario base", "sueldo base diario", "salario base diario", "daily base wage", "base daily wage", "daily base pay", "sueldo diario", "salario diario", "daily wage", "daily pay", "sueldo diario tabulado"],
    integrado=["sdi", "salario diario integrado", "sueldo diario integrado", "salario integrado", "sueldo integrado", "integrated daily wage", "integrated wage"],
    mensual=["sueldo mensual", "salario mensual", "monthly pay", "monthly wage", "sueldo", "salario", "pay", "wage", "salary"],
    horas=["horas por semana", "horas semanales", "weekly hours", "hours per week"],
    cubre=["requiere relevo", "cubre", "needs relief", "requires relief", "needs cover", "requires cover"],
    familia=["familiares a asegurar", "dependientes", "dependents", "dependents to insure"],
    turno=["turno", "shift"], area=["area", "department"])


def _llano(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    t = "".join(z for z in t if unicodedata.category(z) != "Mn").replace("ñ", "n")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


MESES = {m: i % 12 + 1 for i, m in enumerate("ene feb mar abr may jun jul ago sep oct nov dic jan feb mar apr may jun jul aug sep oct nov dec".split())}


def _fecha(v, mes_primero=False):
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    t = str(v or "").strip()
    for f in ("%Y-%m-%d", "%Y/%m/%d", *(("%m/%d/%Y", "%m-%d-%Y", "%m/%d/%y") if mes_primero else ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"))):
        try:
            return datetime.datetime.strptime(t[:10], f).date()
        except ValueError:
            pass
    p = [z for z in _llano(t).split() if z not in ("de", "del", "of", "st", "nd", "rd", "th")]  # 15 mar 2019, 5 de marzo de 2019, March 5, 2019
    if len(p) == 3:
        mes = next((MESES[z[:3]] for z in p if z[:3] in MESES), None)
        n = [int(z) for z in p if z.isdigit()]
        if mes and len(n) == 2:
            d, a = n if n[0] < 32 else n[::-1]
            try:
                return datetime.date(a if a > 99 else a + (2000 if a < 50 else 1900), mes, d)
            except ValueError:
                pass
    return None


class _Coma(str):
    """Celda de una columna donde otra celda muestra que la coma es el decimal."""


ESCALA = re.compile(r"\b(mil|miles|mill|mdp|mdd|mmdp|k|m|mm|b|bn|thousands?|(mill|bill|trill)(on|ones|ions?)|mills|mmdd|[km]{1,2}(mxn|usd)|millar(es)?|cientos|hundreds?|docenas?|dozens?|y medi[oa]|and a half)\b")  # «18 mil» no es 18: con una de estas palabras la cifra no se lee


def _cifra(v):
    """Lee una cifra escrita y regresa el número y con qué signo separa los decimales: «,», «.» o None si no lo deja ver (1,234 y 1.234 tienen dos lecturas). Si no se puede leer, el número es None. La app lee igual lo que se teclea, con `numberValue`."""
    t = unicodedata.normalize("NFKC", str(v or "")).replace("−", "-")
    m = re.fullmatch(r"([^\d.,-]*-?[^\d.,-]*)([.,]?\d(?:[\d.,]*\d)?|\d{1,3}([ '’])\d{3}(?:\3\d{3})*(?:[.,]\d+)?)([^\d-]*)", t)
    if not m or ESCALA.search(re.sub(r"\bm n\b", "", _llano(m[1] + " " + m[4]))):  # M.N. es moneda nacional
        return None, None
    s = m[2].replace(m[3], "") if m[3] else m[2]
    signo = max(".,", key=s.rfind) if re.search(r"[.,]", s) else None
    otro = "," if signo == "." else "."
    a, _, b = s.rpartition(signo) if signo else (s, "", "")
    if signo and s.count(signo) > 1:  # 1,234,567
        a, b, decimal = s, "", otro
    elif not signo or m[3] or otro in a or len(b) != 3 or len(a) > 3 or not a.strip("0"):  # 1,250.50, 512,30 y 0,125
        decimal = signo
    else:  # 1,234 son miles y 1.234 es decimal, salvo en una columna con coma decimal
        decimal = None
        if (signo == ",") != isinstance(v, _Coma):
            a, b = s, ""
    if re.search(r"[.,]", a) and not re.fullmatch(r"\d{1,3}([.,])\d{3}(?:\1\d{3})*", a):
        return None, None
    return float(("-" if "-" in m[1] else "") + re.sub(r"[.,]", "", a) + "." + b), decimal


def _numero(v):
    if isinstance(v, (int, float)):
        return float(v)
    return _cifra(v)[0]


def _como_se_leyo(filas, columnas, titulos):
    """Marca las columnas que usan coma decimal y dice cómo se leyó toda columna que se puede malentender."""
    r = []
    for campo, j in columnas.items():
        if campo not in ("edad", "antiguedad", "antiguedad_nomina", "sueldo", "mensual", "integrado", "horas", "familia"):
            continue
        suyas = [f for f in filas if j < len(f) and isinstance(f[j], str)]
        signos = {f[j]: _cifra(f[j])[1] for f in suyas}
        comas = sorted((z for z, d in signos.items() if d == ","), key=lambda z: "," not in z)  # primero una que traiga la coma, para enseñarla
        dudas = [z for z in signos if re.fullmatch(r"\D*\d+\.\d+\D*", z)] if campo in ("sueldo", "mensual", "integrado") else []
        if comas and "." not in signos.values():
            for f in suyas:
                f[j] = _Coma(f[j])
        if comas:
            fraccion = re.search(r",(\d+)\D*$", comas[0])  # 512,30 se enseña como 512.30, con los mismos decimales
            r.append(dict(columna=str(titulos[j]).strip(), decimal=",", escrito=comas[0].strip(), leido=f"{_numero(comas[0]):,.{len(fraccion[1]) if fraccion else 0}f}", mezclada="." in signos.values()))
        elif dudas and "." not in signos.values() and all(re.search(r"\.\d{3}\D*$", z) for z in dudas):
            r.append(dict(columna=str(titulos[j]).strip(), decimal=".", escrito=dudas[0].strip(), leido=f"{_numero(dudas[0]):,.10g}", mezclada=False))
    return r


def leer_padron(ruta, fecha=None):
    """Lee CSV o Excel con una persona por renglón. Reconoce las columnas por su nombre y dice qué no pudo usar."""
    if str(ruta).lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            sys.exit("Falta openpyxl para leer archivos de Excel. Guarda la hoja como CSV y vuelve a correr el comando.\n\nCannot read Excel files because openpyxl is missing. Save the sheet as CSV and run the command again.")
        filas = [list(r) for r in openpyxl.load_workbook(ruta, data_only=True, read_only=True).active.iter_rows(values_only=True)]
    else:
        crudo = open(ruta, "rb").read()
        try:
            texto = crudo.decode("utf-16" if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
        except UnicodeDecodeError:
            texto = crudo.decode("latin-1")
        sep = max(",;\t|", key=texto[:3000].count)
        filas = list(csv.reader(texto.splitlines(), delimiter=sep))
    en, filas = zip(*z) if (z := [(n, f) for n, f in enumerate(filas, 1) if any(str(y or "").strip() for y in f)]) else ((), ())  # en qué renglón del archivo está cada fila
    mejor, donde, inicio = {}, 0, 0
    for n, f in enumerate(filas[:12]):
        col = {}
        for i, z in enumerate(f):
            t = _llano(z)
            for campo, lista in NOMBRES.items():
                if t in [_llano(q) for q in lista] and campo not in col:
                    col[campo] = i
        if len(col) > len(mejor):
            mejor, inicio = col, n + 1
    hoy = _fecha(fecha) or _fecha(CASO["fecha"])
    faltan = [n for n, ok in (("edad", "nacimiento" in mejor or "edad" in mejor), ("antiguedad", any(z in mejor for z in ("ingreso", "alta", "antiguedad"))), ("sueldo", "sueldo" in mejor or "mensual" in mejor)) if not ok]
    if faltan:
        return dict(padron=[], columnas=mejor, faltan=faltan, renglones=max(0, len(filas) - inicio), fuera=0, encabezado=[str(z or "") for z in (filas[0] if filas else [])][:20])

    avisos = _como_se_leyo(filas[inicio:], mejor, filas[inicio - 1])
    ancho = len(filas[inicio - 1]) if not str(ruta).lower().endswith((".xlsx", ".xlsm")) else 10 ** 6
    pago = mejor.get("sueldo", mejor.get("mensual"))
    partida = lambda f, j: re.fullmatch(r"\D*\d+", f[j]) and re.fullmatch(r"\d\d?|\d{3}(\.\d+)?", f[j + 1])
    ilegibles = collections.defaultdict(list)

    def años(f):  # años cumplidos por calendario más la parte del que corre
        if not f:
            return None
        n = hoy.year - f.year - ((hoy.month, hoy.day) < (f.month, f.day))
        ult = f.replace(year=f.year + n) if (f.month, f.day) != (2, 29) else f + (hoy - f) * 0 if not n else f.replace(year=f.year + n, day=28)
        return n + min(.999, (hoy - ult).days / 365.25)

    abajo = lambda z: math.floor(z * 1e4 + 1e-6) / 1e4  # al día exacto y hacia abajo, para no adelantarle a nadie un aniversario
    lee = lambda f, campo, como: como(f[mejor[campo]]) if campo in mejor and mejor[campo] < len(f) else None
    hay = [re.match(r"\s*(\d{1,2})[/-](\d{1,2})[/-]\d{2,4}", str(f[mejor[k]] or "")) for k in ("nacimiento", "ingreso", "alta") if k in mejor for f in filas[inicio:] if mejor[k] < len(f)]
    dos = [(int(z[1]), int(z[2])) for z in hay if z]
    mes1, dia1 = any(b > 12 for _, b in dos), any(a > 12 for a, _ in dos)
    orden = "mezclado" if mes1 and dia1 else "mes/día" if mes1 else "día/mes" if dia1 else "no se distingue; se leyó día/mes" if dos else None
    como_fecha = lambda v: _fecha(v, mes1 and not dia1)
    padron, fuera, vistos, repetidos, motivos, de, dias, razon = [], [], set(), [], {}, [], [], []
    faltantes = collections.Counter()
    for n, f in enumerate(filas[inicio:]):
        clave = str(lee(f, "clave", str) or "").strip()
        if clave and clave in vistos:
            repetidos.append(en[n + inicio])
        vistos.add(clave)
        e = años(lee(f, "nacimiento", como_fecha)) if "nacimiento" in mejor else None
        e = e if e is not None else lee(f, "edad", _numero)
        alta = años(lee(f, "alta", como_fecha))
        nom = lee(f, "antiguedad_nomina", _numero)
        nom = nom if nom is not None else alta
        rec = años(lee(f, "ingreso", como_fecha))
        rec = rec if rec is not None else lee(f, "antiguedad", _numero)
        rec = rec if rec is not None else nom
        nom = nom if nom is not None else rec
        sd = lee(f, "sueldo", _numero)
        if sd is None:
            m = lee(f, "mensual", _numero)
            sd = m * 12 / 365 if m is not None else None
        mal = [k for k, q in (("edad", e is None or not 14 <= e <= 90), ("antiguedad", rec is None or rec < 0), ("sueldo", sd is None or sd <= 0)) if q]
        if any(z.strip() for z in f[ancho:]) and (partida(f, pago) or partida(f, mejor.get("horas", pago)) or re.fullmatch(r"\D*\d\d?", f[pago])):
            mal = ["sueldo"]  # más celdas que los encabezados: «512,30», «44,5» o «1,250.50» sin comillas en un archivo separado por comas se partió en dos y recorrió las demás
        if mal:
            fuera.append(en[n + inicio])
            motivos[en[n + inicio]] = mal
            continue
        fila = [math.floor(e), abajo(rec), abajo(nom), round(sd, 2)]
        datos = {}
        for k in ("horas", "cubre", "familia"):
            if k not in mejor:
                continue
            v = lee(f, k, _numero)
            if k == "cubre" and v is None:
                v = {"si": 1, "yes": 1, "no": 0}.get(_llano(lee(f, k, str)))
            valido = v is not None and math.isfinite(v) and (0 < v <= 48 if k == "horas" else v in (0, 1) if k == "cubre" else v >= 0 and int(v) == v)
            if valido:
                datos[k] = v
            else:
                faltantes[k] += 1
        for k in ("turno", "area"):
            if v := lee(f, k, lambda x: str(x or "").strip()):
                datos[k] = v
        padron.append([*fila, datos] if datos else fila)
        for k in ("edad", "antiguedad", "antiguedad_nomina", "sueldo", "mensual", "integrado"):
            if lee(f, k, _numero) is None and re.search(r"\d", lee(f, k, str) or ""):
                ilegibles[k].append(en[n + inicio])
        de.append(en[n + inicio])
        dias.append(lee(f, "alta", como_fecha) or lee(f, "ingreso", como_fecha))
        razon.append((lee(f, "integrado", _numero) or 0) / sd)
    medio, piso = float(np.median([z[3] for z in padron])) if padron else 0, .985 * CASO["supuestos"]["salario_minimo"]
    cuantos = collections.Counter(z for z in dias if z).most_common(5)
    razon = [z for z in razon if z]
    return dict(padron=padron, columnas=mejor, cifras=avisos, cifras_ilegibles={k: dict(personas=len(z), renglones=z[:20]) for k, z in ilegibles.items()}, datos_operativos_faltantes=dict(faltantes), sin_reconocer=[str(z) for i, z in enumerate(filas[inicio - 1]) if str(z or "").strip() and i not in mejor.values()],
                fechas_repetidas=[dict(fecha=str(z), personas=n) for z, n in cuantos if n >= max(5, .04 * len(padron))], renglones_bajo_minimo=[n for n, z in zip(de, padron) if z[3] < piso][:20],
                renglones_sueldo_alto=[n for n, z in zip(de, padron) if z[3] > 6 * medio][:20], integrado_entre_diario=round(float(np.median(razon)), 4) if razon else None, faltan=[], fechas=orden, renglones=len(filas) - inicio, fuera=len(fuera), renglones_fuera=fuera[:20], motivos=dict(list(motivos.items())[:20]), repetidos=len(repetidos), renglones_repetidos=repetidos[:20])


def revisar_padron(padron=None, minimo=None):
    """Lo primero que se busca en un padrón antes de valuar nada. Regresa claves y cuentas; el texto lo pone la app o la skill."""
    padron = padron or [list(r) for r in PADRON]
    a = np.asarray([r[:4] for r in padron], float)
    x, rec, nom, sd = a.T
    m = minimo or CASO["supuestos"]["salario_minimo"]
    v, n = np.unique(np.floor(nom * 10 + 1e-6) / 10, return_counts=True)
    i = int(np.argmax(n))
    esperado = max(3.0, float(np.median(n)))
    r = dict(personas=len(a), edad=float(x.mean()), antiguedad=float(rec.mean()), antiguedad_nomina=float(nom.mean()), sueldo=float(sd.mean()),
             mismo_ingreso=int(n[i]) if n[i] > .08 * len(a) and n[i] > 4 * esperado else 0, mismo_ingreso_hace=float(v[i]),
             difiere=int((np.abs(rec - nom) > .2).sum()), entro_menor=int((x - rec < 15).sum()), bajo_minimo=int((sd < .985 * m).sum()), mayores=int((x >= 60).sum()), menores=int((x < 18).sum()), sueldo_tipico=float(np.median(sd)), sueldo_raro=int((sd > 6 * np.median(sd)).sum()))
    return r


# ---------------------------------------------------------------- desde la terminal, para la skill

DE_UN_AÑO = ("carga", "neto_sueldo", "en_el_recibo", "al_ahorro", "isr", "deducible", "tope_vales", "tope_fondo")  # los supuestos que mueven la cuenta de un año, en orden


def _entre_comillas(o, donde="", cifra=False):
    """Los números del caso que vienen como texto («27 millones»), también dentro de una lista: el motor no los convierte, dice cuáles son."""
    cifras = {*CASO["supuestos"], *PASO, "autorizado", "autorizado_valor", "aparte", "cubiertas", "margen_dia", "caidos", "aportacion"}
    if isinstance(o, dict):
        return [x for k, v in o.items() for x in _entre_comillas(v, f"{donde}.{k}" if donde else k, cifra or k in cifras)]
    if isinstance(o, list):
        return [x for i, v in enumerate(o) for x in _entre_comillas(v, f"{donde}[{i}]", cifra)]
    return [f"{donde}: «{o}» viene como texto; escribe el número completo y sin comillas / “{o}” is text; enter the full number without quotes"] if cifra and isinstance(o, str) else []


def pendientes(caso):
    """Lo que el caso no trae. Lo indispensable no se rellena; los supuestos que falten se toman del ejemplo de la página y hay que decirlo."""
    falta = [k for k in ("fecha", "padron", "propuestas") if not caso.get(k)]
    if caso.get("autorizado") is None:
        falta.append("autorizado")
    pro = caso.get("propuestas") or []
    falta += [f"propuestas[{i}].clausulas" for i, p in enumerate(pro) if not isinstance(p.get("clausulas"), list)]
    pide = dict(jubilacion=["puntos"], fondo_ahorro=["puntos"], sueldo=["puntos"], prima_vacacional=["puntos"], aguinaldo=["dias"], pago_antiguedad=["dias", "cumple"], defuncion=["meses"], retiro_unico=["dias"], monto=["pesos"], pago_unico=["pesos"])
    c = completa(caso)
    pl = Plantilla(c["padron"], c["base_antiguedad"]) if caso.get("padron") else None
    bloques = [(f"propuestas[{i}].clausulas", p.get("clausulas") or []) for i, p in enumerate(pro)]
    bloques.append(("vigente", c.get("vigente") or []))
    for nombre, clausulas in bloques:
        for j, q in enumerate(clausulas):
            if not q.get("activa", True):
                continue
            tipo = q.get("tipo")
            listas = [k for k, z in [*q.items(), *((f"quien.{w}", y) for w, y in (q.get("quien") or {}).items())] if isinstance(z, list)]
            if listas:  # una lista de valores solo sirve con «busca», y nada más en la segunda propuesta
                campos = listas
            elif tipo in OPERATIVAS:
                campos = errores(q, pl, _alcance(q, pl, c["supuestos"])) if pl else []
            else:
                campos = ["tipo"] if tipo not in pide else [z for z in pide[tipo] if q.get(z) is None]
            falta += [f"{nombre}[{j}].{z}" for z in campos]
    if caso.get("huelga"):
        falta += [f"huelga.{k}" for k in ("margen_dia", "caidos") if caso["huelga"].get(k) is None]
    s = caso.get("supuestos") or {}
    ajenos = [k for k in CASO["supuestos"] if k not in s and not (k == "año" and caso.get("fecha"))]
    return dict(falta=falta, comprueba_primero=[k for k in DE_UN_AÑO if k in ajenos], supuestos_del_ejemplo={k: CASO["supuestos"][k] for k in ajenos if k != "entrada"}, sin_huelga=not caso.get("huelga"))


def _prueba(p, sitios, valores):
    """La propuesta con esos valores en los lugares donde traía listas."""
    q = json.loads(json.dumps(p))
    for (i, k, _), x in zip(sitios, valores):
        if isinstance(k, tuple):
            q["clausulas"][i]["quien"][k[1]] = x
        else:
            q["clausulas"][i][k] = x
    tipos = [z["tipo"] for z in p["clausulas"]]
    nombre = lambda i: tipos[i] + (f"[{tipos[:i + 1].count(tipos[i])}]" if tipos.count(tipos[i]) > 1 else "")  # sueldo[1], sueldo[2] si hay dos del mismo tipo
    return q, {f"{nombre(i)}.{k if isinstance(k, str) else k[1]}": x for (i, k, _), x in zip(sitios, valores)}


def _busca_anual(c, sitios, total, pl, P, S):
    """La búsqueda con el costo de un año: qué combinaciones caben y a cuántas personas les llega igual o más que con la petición."""
    suma = lambda p: (lambda z: [*(sum((y[k] for y in z), np.zeros(pl.N)) for k in (1, 2)), *_aparte(z, S, pl.N)[:2]])(_anual(p, pl, P, S))
    pide, r = suma(c["propuestas"][0])[1], []
    for valores in itertools.product(*(z for _, _, z in sitios)):
        q, nombres = _prueba(c["propuestas"][1], sitios, valores)
        paga, da, mes, ahorro = suma(q)
        r.append(dict(valores=nombres, costo=round(float(paga.sum())), mes=round(float(mes.mean())), promedio=round(float(da.mean())), ahorro=round(float(ahorro.mean())), **{k: z for k, z in _contra(pide, da, pl, c).items() if k in ("a_favor", "menos", "mayoria")}))
    mayoria = r[0]["mayoria"]
    bien = [z for z in r if z["costo"] <= c["autorizado"] and z["a_favor"] >= mayoria]
    cerca = lambda z: max(0, z["costo"] / c["autorizado"] - 1) + max(0, 1 - z["a_favor"] / mayoria)
    por = {}  # de cada aumento que cabe, las dos puntas: la que más entrega en el año y la que más sube el pago de cada mes, aunque ninguna junte mayoría
    for z in r:
        if z["costo"] <= c["autorizado"] and "sueldo.puntos" in z["valores"]:
            por.setdefault(z["valores"]["sueldo.puntos"], []).append(z)
    por = [dict(aumento=k, mas_en_el_año=min(y, key=lambda z: (z["menos"], -z["promedio"])), mas_cada_mes=max(y, key=lambda z: (z["mes"], z["promedio"]))) for k, y in sorted(por.items(), reverse=True)]
    return dict(combinaciones=total, autorizado=c["autorizado"], mayoria=mayoria, caben_y_juntan_mayoria=len(bien), mejores=sorted(bien, key=lambda z: (z["menos"], z["costo"]))[:12] or None, por_aumento=por or None, mas_cerca=None if bien or por else sorted(r, key=cerca)[:5])


def busca(caso, maximo=1500):
    """Prueba todas las combinaciones de la segunda propuesta donde un dato trae una lista de valores, por ejemplo "puntos": [0.04, 0.06, 0.08]."""
    c = completa(caso)
    sitios = [(i, k, z) for i, q in enumerate(c["propuestas"][1]["clausulas"]) for k, z in [*q.items(), *((("quien", w), y) for w, y in (q.get("quien") or {}).items())] if isinstance(z, list)]
    total = math.prod(len(z) for _, _, z in sitios)
    if not sitios or total > maximo:
        return dict(falta=["una lista de valores en la segunda propuesta"] if not sitios else [f"menos combinaciones: son {total:,} y el máximo es {maximo:,}"])
    S, pl = c["supuestos"], Plantilla(c["padron"], c["base_antiguedad"])
    P, v = pl.vida(S), descuento(S["tasa"])
    if not _al_salir(c):
        return _busca_anual(c, sitios, total, pl, P, S)
    _comprueba_valor(c)
    if not c.get("autorizado_valor"):
        return dict(falta=["autorizado_valor: hay cláusulas que se pagan al salir y su costo es de varias décadas, así que hace falta el tope en pesos de hoy"])
    tasas = sorted({.10, S["tasa_persona"], .15})
    D = [descuento(z) for z in tasas]
    pide = [np.round(_propuesta(c["propuestas"][0], pl, P, S, v, d)["por_grupo"], 9) for d in D]
    mayoria, r = (c.get("cubiertas") or pl.N) // 2 + 1, []
    for valores in itertools.product(*(z for _, _, z in sitios)):
        q, nombres = _prueba(c["propuestas"][1], sitios, valores)
        z = [_propuesta(q, pl, P, S, v, d) for d in D]
        favor = [int(pl.n[np.round(y["por_grupo"], 9) >= a - 1e-9].sum()) for y, a in zip(z, pide)]
        r.append(dict(valores=nombres, costo=round(z[0]["valor"]), caja_inicial=round(z[0]["caja_inicial"]), a_favor={f"{100 * t:.0f}%": f for t, f in zip(tasas, favor)}))
    propia = f"{100 * S['tasa_persona']:.0f}%"
    bien = [z for z in r if z["costo"] <= limite(c) and z["a_favor"][propia] >= mayoria]
    return dict(combinaciones=total, autorizado=limite(c), mayoria=mayoria, caben_y_juntan_mayoria=len(bien), mejores=sorted(bien, key=lambda z: (-min(z["a_favor"].values()), z["costo"]))[:12] or None,
                mas_cerca=None if bien else sorted(r, key=lambda z: max(0, z["costo"] / limite(c) - 1) + max(0, 1 - z["a_favor"][propia] / mayoria))[:5])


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


def _terminal(a):
    lee = _lee_json
    if not a:  # el ejemplo de la página
        r = acuerdo()
        v = [round(z["costo"] / 1e6, 1) for z in r["propuestas"]] + [r["a_favor"]]
        return dict(ejemplo="el motor funciona" if v == [28.3, 26.6, 1000] else "el motor no da lo esperado: 28.3, 26.6 y 1000", costo_en_millones=v[:2], reciben_igual_o_mas=v[2])
    if a[0] == "ejemplo":
        return negociacion(caso_ejemplo(a[1]))
    if a[0] == "padron":
        r = leer_padron(a[1], a[2] if len(a) > 2 else None)
        orden = lambda i: "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i] if i < 26 else str(i + 1)
        r["columnas"] = {k: orden(i) for k, i in r["columnas"].items()}
        filas = r.pop("padron")
        return dict(**r, leidas=len(filas), primeras=filas[:3], revision=revisar_padron(filas) if filas else None)
    c, aviso = lee(a[0]), {}
    if isinstance(c.get("padron"), str):  # la ruta del archivo, desde la carpeta del caso
        import os
        r = leer_padron(os.path.join(os.path.dirname(os.path.abspath(a[0])), c["padron"]), c.get("fecha"))
        aviso = {k: r[k] for k in ("renglones", "fuera", "renglones_fuera", "motivos", "repetidos", "renglones_repetidos", "sin_reconocer", "fechas_repetidas", "renglones_bajo_minimo", "renglones_sueldo_alto", "integrado_entre_diario", "faltan", "fechas", "cifras", "cifras_ilegibles", "datos_operativos_faltantes") if k in r}
        c["padron"] = r["padron"]
    muestra = c
    if _entre_comillas(c):
        return dict(no_se_valuo=True, padron_leido=aviso, falta=_entre_comillas(c))
    if "busca" not in a and any(isinstance(z, list) for p_ in c.get("propuestas") or [] for q in p_.get("clausulas") or [] for k, z in [*q.items(), *(q.get("quien") or {}).items()] if k in PASO):
        return dict(falta=["agrega `busca` al comando: una propuesta trae listas de valores / add `busca` to the command: a proposal contains lists of values"])
    if "busca" in a and len(c.get("propuestas", [])) > 1:
        lista = c["propuestas"][1]["clausulas"]
        reduce = lambda q: {k: reduce(v) if k == "quien" and v else (v[0] if v else None) if isinstance(v, list) else v for k, v in q.items()}
        propuesta = {**c["propuestas"][1], "clausulas": [reduce(q) for q in lista]}
        muestra = {**c, "propuestas": [c["propuestas"][0], propuesta, *c["propuestas"][2:]]}
    p = pendientes(muestra)
    if p["falta"]:
        return dict(no_se_valuo=True, padron_leido=aviso, **p)
    if "valor" in a or "mapa" in a or ("busca" in a and _al_salir(c)):
        try:
            _comprueba_valor(c)
        except ValueError as e:
            return dict(no_se_valuo=True, aviso=str(e))
    n, todas, aparte = len(c["padron"]), c.get("cubiertas") or len(c["padron"]), c.get("aparte") or 0
    limite_ = _tope(c)
    if limite_:
        p["limite"] = limite_
    if ("mapa" in a or "valor" in a) and _al_salir(c) and not c.get("autorizado_valor"):
        return dict(falta=["autorizado_valor: hay cláusulas que se pagan al salir y su costo es de varias décadas, así que hace falta el tope en pesos de hoy"])
    if "mapa" in a and not any(q["tipo"] == "jubilacion" for z in c["propuestas"] for q in z["clausulas"]):
        return dict(falta=["una cláusula de jubilación: el mapa reparte a la gente entre jubilación y fondo de ahorro; sin ella, corre el caso sin «mapa»"])
    if "busca" in a:
        return {**({"limite": p["limite"]} if "limite" in p else {}), **busca(c)} if len(c["propuestas"]) > 1 else dict(falta=["una segunda propuesta"])
    if "mapa" in a:
        if len(c["propuestas"]) < 2:
            return dict(falta=["una segunda propuesta: el mapa mueve en ella la jubilación y el fondo, y deja fijas sus demás cláusulas"])
        m = mapa(c, a[a.index("mapa") + 1] if a.index("mapa") + 1 < len(a) else "faltan")
        filas = [dict(corte=x, fondo=y, costo=round(m["valor"][i][j]), a_favor=m["mejor"][i][j] + m["igual"][i][j], menos=m["peor"][i][j]) for i, x in enumerate(m["cortes"]) for j, y in enumerate(m["puntos"])
                 if m["valor"][i][j] <= m["autorizado"] and m["mejor"][i][j] + m["igual"][i][j] >= m["mayoria"]]
        fijas = [q for q in c["propuestas"][-1]["clausulas"] if q["tipo"] not in ("jubilacion", "fondo_ahorro") and q.get("activa", True)]
        return dict(regla=m["regla"], clausulas_fijas=fijas, mayoria=m["mayoria"], autorizado=m["autorizado"], caben_y_juntan_mayoria=len(filas), mejores=sorted(filas, key=lambda z: (-z["a_favor"], z["costo"]))[:12])
    if "valor" in a:
        return dict(padron_leido=aviso, **p, **_resumen(c))
    r = _decision(c)
    for z in r["comparacion"]["propuestas"] if "limite" in p else []:
        z["costo_total"] = round(z["costo"] * max(n, todas) / n + aparte)  # con lo que va aparte y la gente que se apartó de la lista
    return dict(padron_leido=aviso, **p, **r)


def _decision(c):
    """Lo que necesita quien decide: costo de un año, qué le llega a cada grupo, quién pierde, qué acuerdo cabe, diez años y qué lo puede cambiar."""
    r = negociacion(c)
    pesos = lambda z: [round(float(x)) for x in z]
    for z in r["propuestas"]:
        z["costo_con_fecha_de_nomina"] = round(z["con_fecha_nomina"])
        for w in ("grupos", "mes_grupos", "ahorro_grupos"):
            z[w] = pesos(z[w])
        z["diez_años_a_precios_de_hoy"], z["por_año_a_precios_de_hoy"] = round(float(z["diez"].sum())), pesos(z["diez"])
    if _al_salir(c):
        r["aviso"] = "Hay cláusulas que se pagan al salir. Su costo anual es lo que habría que apartar; corre también «valor» para ver el valor presente y lo que varía."
    mixto = any(z["detalle"] for z in r["propuestas"])
    k, q, S = (None if mixto else combina(c)), riesgos(c), completa(c)["supuestos"]
    if mixto:
        r.pop("huelga", None)
        for z in r["propuestas"]:
            z.pop("despues_isr", None)
    for i, z in enumerate(r["propuestas"]):  # el costo sube en línea recta con los cargos
        sube = (q[0]["costo"][i] - z["costo"]) / (q[0]["a"] - q[0]["de"])
        z["cabe_hasta_cargos_de"] = math.floor(1000 * (S["carga"] + (c["autorizado"] - z["costo"]) / sube) + 1e-6) / 1000 if sube > 1 else None
        if (z["cabe_hasta_cargos_de"] or 0) < 0:
            z["cabe_hasta_cargos_de"] = 0  # no cabe ni sin cargos
    if k:
        r["acuerdos"] = {z: k[z] for z in ("con_ahorro", "nadie_pierde", "con_mayoria", "minimo", "fondo_que_cabe")}
        for z in ("con_ahorro", "nadie_pierde", "con_mayoria", "minimo"):
            if k[z]:
                y = acuerdo({**c, "propuestas": [c["propuestas"][0], _con(c["propuestas"][1], k[z]["aumento"], k[z]["fondo"])]}, 1)["propuestas"][1]
                r["acuerdos"][z] = dict(**k[z], mes=round(y["mes"]), ahorro=round(y["ahorro"]), despues_isr=round(y["despues_isr"]), abajo_de_la_inflacion=bool(k[z]["aumento"] < S["inflacion"] - 1e-9))
    r["peticion_con_un_recorte"] = recortes(c)
    return dict(revision=revisar_padron(c["padron"], (c.get("supuestos") or {}).get("salario_minimo")), comparacion=r, riesgos=q)


def _resumen(c):
    r = valuar(c)
    otra = valuar({**c, "base_antiguedad": "nomina"})
    for z, o in zip(r["propuestas"], otra["propuestas"]):
        a = z.pop("anual")
        z["pagos"] = {f"año {k}": round(a[k - 1]) for k in (1, 2, 3, 5, 10, 20, 30, 40)}
        z["año_mas_caro"] = dict(año=int(np.argmax(a)) + 1, pago=round(max(a)))
        z["costo_con_fecha_de_nomina"] = round(o["valor"])
        z["cabe_en_futuros"] = None
    con = lambda **s: valuar({**c, "supuestos": {**completa(c)["supuestos"], **s}})["propuestas"]
    for z, o in zip(r["propuestas"], con(altas=10)):
        z["costo_con_10_años_de_contrataciones"] = round(o["valor"] + o["altas"])
    for i in (.08, .10, .12, .15):
        for z, o in zip(r["propuestas"][1:], con(tasa_persona=i)[1:]):
            z.setdefault("a_favor_segun_tasa_personal", {})[f"{100 * i:.0f}%"] = o["a_favor"]
    f = simular(c)["propuestas"]
    for z, o in zip(r["propuestas"], f):
        z["cabe_en_futuros"] = o["cabe"]
    s = sensibilidad(c)
    return dict(revision=revisar_padron(c["padron"], (c.get("supuestos") or {}).get("salario_minimo")), valuacion=r, futuros=[dict(cabe=z["cabe"], p5=round(z["p5"]), p50=round(z["p50"]), p95=round(z["p95"])) for z in f],
                sensibilidad=[dict(supuesto=z["supuesto"], de=round(z["bajo"], 4), a=round(z["alto"], 4), costo_de=[round(q) for q in z["con_bajo"]], costo_a=[round(q) for q in z["con_alto"]]) for z in s["cambios"]])


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):          # en Windows la salida no es UTF-8: el signo «−» detenía el programa y los acentos salían mal
        if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")
    print(json.dumps(_terminal(sys.argv[1:]), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
