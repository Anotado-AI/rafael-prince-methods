"""Un préstamo digital: cuánto deja, qué pasa cuando una conexión no contesta y con qué tope conviene abrir. Python estándar, sin instalar nada."""
import math

# ---------- El caso inventado. Montos en pesos de diciembre de 2026 ----------
CASO = dict(monto=68_000, tasa=.28, meses=48, fondeo=.0625, alta=550, servicio=25, generales=.30,      # tasas anuales; alta = originar uno; servicio = al mes; generales = parte del margen que se va en gastos generales
            incumple=.08, incumple_rechazado=.24, primer_ano=1.5, recupera=.25, recupera_fraude=0,      # incumplimiento a 12 meses; el primer año pesa 1.5 veces lo que los siguientes
            aprueba=.35, abandona=.50, persona=90, al_dia=700, acepta=10_000_000, horas=48, controles=450_000)

QUE_HACE = ("sigue", "espera", "otro", "persona", "detiene", "pendiente")      # pendiente = nadie lo ha decidido

# falla = parte de las consultas sin respuesta a tiempo; rechaza = parte de las solicitudes que solo esa consulta rechaza; fraude = lo que deja pasar es fraude
# provoca = quien pide el préstamo puede causar la falla; reserva = parte del crédito que hay que reservar si se otorgó sin esa consulta; otro = al mes por un segundo proveedor
CONEXIONES = [
    dict(id="ine", pieza="identidad", falla=.004, rechaza=.015, fraude=True, provoca=True, reserva=0, otro=60_000),
    dict(id="renapo", pieza="identidad", falla=.010, rechaza=.005, fraude=True, provoca=False, reserva=0, otro=40_000),
    dict(id="vida", pieza="identidad", falla=.010, rechaza=.025, fraude=True, provoca=True, reserva=0, otro=80_000),
    dict(id="antifraude", pieza="identidad", falla=.004, rechaza=.015, fraude=True, provoca=False, reserva=0, otro=70_000),
    dict(id="imss", pieza="decision", falla=.030, rechaza=.050, fraude=False, provoca=False, reserva=0, otro=50_000),
    dict(id="buro", pieza="historial", falla=.0064, rechaza=.390, fraude=False, provoca=False, reserva=1, otro=90_000),
    dict(id="listas", pieza="decision", falla=.003, rechaza=.001, fraude=False, provoca=False, reserva=0, otro=30_000),
    dict(id="spei", pieza="deposito", falla=.003, rechaza=0, fraude=False, provoca=False, reserva=0, otro=40_000)]


def pago(monto, tasa, meses):
    i = tasa / 12; return monto / meses if i == 0 else monto * i / (1 - (1 + i) ** -meses)


def valor(c, incumple, netos=True):
    """Lo que deja un préstamo en promedio, a pesos de hoy: pagos que llegan menos dinero prestado, alta, servicio y gastos generales."""
    p, i, d = pago(c["monto"], c["tasa"], c["meses"]), c["tasa"] / 12, 1 + c["fondeo"] / 12; h1 = 1 - (1 - min(incumple, .999)) ** (1 / 12); vivo, debe, v, margen = 1.0, c["monto"], -c["monto"] - c["alta"], 0.0
    for k in range(1, c["meses"] + 1):
        cae = vivo * (h1 if k <= 12 else h1 / c["primer_ano"]); vivo -= cae; v += (vivo * (p - c["servicio"]) + cae * c["recupera"] * debe) / d ** k; margen += vivo * debe * (i - c["fondeo"] / 12) / d ** k; debe = debe * (1 + i) - p
    return v - (c["generales"] * margen if netos else 0)


def valores(c):
    """Si el producto no es un préstamo, `deja` es la ganancia de una operación buena y `cuesta` lo que se pierde con una falsa."""
    if c.get("deja") is not None: d, x = c["deja"], c.get("cuesta") or c["monto"]; return dict(bueno=d, rechazado=-x, fraude=-x, bruto=d, rechazado_bruto=-x)
    return dict(bueno=valor(c, c["incumple"]), rechazado=valor(c, c["incumple_rechazado"]), fraude=-c["monto"] * (1 - c["recupera_fraude"]) - c["alta"], bruto=valor(c, c["incumple"], False), rechazado_bruto=valor(c, c["incumple_rechazado"], False))


# ---------- Qué cuesta cada decisión cuando una conexión no contesta ----------
def conexion(c, x, que, prestamos, v=None):
    """Lo que pasa en un mes con una conexión que no contesta, según lo que hace el sistema.
    sin_consulta = préstamos depositados sin esa respuesta; malos = los que esa consulta habría rechazado; reserva = dinero que el banco debe apartar por ellos."""
    v = v or valores(c); sin = prestamos / c["aprueba"] * x["falla"]; buenos = sin * c["aprueba"]; malos = salen = reserva = fijo = 0.0
    if que == "sigue": malos = sin * x["rechaza"]; salen = buenos + malos; reserva = salen * c["monto"] * x.get("reserva", 0); costo = -malos * v["fraude" if x["fraude"] else "rechazado"]
    elif que == "espera": costo = buenos * c["abandona"] * v["bueno"]
    elif que == "otro": fijo = x["otro"]; costo = fijo + .1 * buenos * c["abandona"] * v["bueno"]      # el segundo proveedor también falla: una de cada diez
    elif que == "persona": costo = sin * c["persona"] + buenos * c["abandona"] / 2 * v["bueno"]
    elif que == "detiene": costo = buenos * v["bueno"]
    elif que == "pendiente": costo = 0.0
    else: raise ValueError("QUE_HACE:" + str(que))
    return dict(id=x["id"], que=que, sin_respuesta=sin, sin_consulta=salen, malos=malos, reserva=reserva, costo=costo, fijo=fijo)


def puertas(que, conexiones=CONEXIONES):
    """Las conexiones que dejan pasar si no contestan, salvo que alguien lo haya firmado: las que puede provocar quien pide y las que obligan a reservar."""
    a = [x for x in conexiones if que.get(x["id"]) == "sigue"]; return dict(todas=[x["id"] for x in conexiones if que.get(x["id"]) == "pendiente" or x in a and not x.get("firma")], firmadas=[x["id"] for x in a if x.get("firma")], siguen=[x["id"] for x in a], provoca=[x["id"] for x in a if x["provoca"]], reserva=[x["id"] for x in a if x.get("reserva")])


# ---------- El tope ----------
def llegan(h):
    """Cómo se reparte un día: pico a la una de la tarde y otro después de las ocho de la noche."""
    return math.exp(-((h - 13) / 3.6) ** 2) + .85 * math.exp(-((h - 20.2) / 2.0) ** 2) + .03


DIA = [llegan(i / 2 + .25) for i in range(48)]      # medias horas


def carga(horas, dia=None):
    """Qué parte del volumen de un día cabe en ese tiempo, en el peor momento. Con 48 horas son 2 días; con 2, las dos horas más cargadas."""
    if horas >= 24: return horas / 24
    d = dia or DIA; k = len(d); n = horas * k / 24; e = int(n + 1e-9); r = max(0.0, n - e); m = 0.0      # d reparte el día en partes iguales: medias horas, horas o minutos
    s = [0]
    for x in (*d, *d): s.append(s[-1] + x)
    for i in range(k): m = max(m, s[i + e] - s[i] + r * (s[i + e + 1] - s[i + e]), r * (s[i + 1] - s[i]) + s[i + e + 1] - s[i + 1])
    return min(1.0, m / s[k])


def una_falsa(c): return (c.get("cuesta") or c["monto"]) if c.get("deja") is not None else c["monto"] * (1 - c["recupera_fraude"])


def _tres(x):
    """Tres cifras hacia abajo: un tope de $71,429 se programa como $71,400."""
    d = 10 ** (math.floor(math.log10(x)) - 2) if x > 0 else 1; return math.floor(x / d + 1e-9) * d


def tope(c, horas=None, acepta=None, dia=None):
    """Mientras nadie se da cuenta, no puede salir más dinero del que el comité acepta perder. dinero y ventana son el límite que se programa: tanto dinero en tantas horas."""
    h = c["horas"] if horas is None else horas; a = c["acepta"] if acepta is None else acepta; uno = una_falsa(c); q = carga(h, dia); n = math.floor(a / uno / q + 1e-9); k = min(n, c["al_dia"]); v = 24 if h >= 24 else h
    return dict(dinero=_tres(a / uno * c["monto"] * (24 / h if h >= 24 else 1)), ventana=v, prestamos=k, cabe=n >= c["al_dia"], pierde=k * uno * q, pico=k * carga(v, dia), salen=k * q)


def horas_para(c, al_dia=None, dia=None):
    """En cuántas horas hay que detectar un fraude y apagar para poder depositar todos los préstamos que pide Producto."""
    q = c["acepta"] / una_falsa(c) / (al_dia or c["al_dia"])
    if q >= 1: return q * 24
    a, b = 0.0, 24.0
    for _ in range(50): m = (a + b) / 2; a, b = (m, b) if carga(m, dia) <= q else (a, m)
    return a


def mes(c, que, al_dia, controles=True, conexiones=CONEXIONES):
    v = valores(c); n = al_dia * 30; x = [conexion(c, k, que[k["id"]], n, v) for k in conexiones]; costo = sum(k["costo"] for k in x); fijo = c["controles"] if controles else 0
    return dict(prestamos=n, bruto=n * v["bueno"], gana=n * v["bueno"] - costo - fijo, costo=costo, controles=fijo, conexiones=x, malos=sum(k["malos"] for k in x), sin_consulta=sum(k["sin_consulta"] for k in x), reserva=sum(k["reserva"] for k in x))
