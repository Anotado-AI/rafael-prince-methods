"""Día ficticio de la reserva de boletos: una promoción satura el sistema de reservas de la aerolínea.
La primera versión de la app vende sin apartar el lugar; la corregida espera. Python estándar, para que corra igual en el navegador.
"""
import csv
import io
import math
import random
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

import prestamo as p

SEMILLA = 26
MONTO = 3900                       # viaje redondo, con impuestos y maleta
DEJA = 1100                        # lo que queda de un boleto después de aeropuerto, impuestos, combustible y comisiones
SUSTITUTO = 8325                   # viaje redondo de última hora en otra aerolínea
INDEMNIZA = .25                    # mínimo del artículo 52 de la Ley de Aviación Civil
CUESTA = round(SUSTITUTO + INDEMNIZA * MONTO - MONTO)      # se descuenta lo que el pasajero ya pagó
ACEPTA = 1_000_000
HORAS = 24
CORTE = .003                       # se pierde la respuesta del banco después de cobrar
CAPACIDAD = 80                     # compras por media hora antes de que el sistema de reservas se sature
REVISION = dict(sembrados=32, modelo=8, casos=14, persona=5, reales=None)
DECISIONES, OCULTAS = 131, 58


@dataclass(frozen=True)
class Compra:
    folio: str
    minuto: int
    vuelo: str
    lugar: bool                    # quedaba asiento cuando llegó
    corte: bool


def simular(semilla=SEMILLA, corte=CORTE):
    """960 compras de un día normal y 440 de una promoción que abre a las doce. Cada vuelo tiene un número fijo de lugares y se llenan en el orden en que llegan."""
    r, mezcla, red = random.Random(semilla), random.Random(100 * semilla + 12), random.Random(100 * semilla + 26)

    def peso(h):
        return .03 + .8 * math.exp(-((h - 12) / 3.8) ** 2) + .75 * math.exp(-((h - 20.5) / 2.4) ** 2)
    vuelos = [f"N{i:02}" for i in range(48) for _ in range(20)]
    mezcla.shuffle(vuelos)
    promo = [f"P{i:02}" for i in range(11) for _ in range(40)]
    mezcla.shuffle(promo)
    tiempos = r.choices(range(1440), [peso((m + .5) / 60) for m in range(1440)], k=len(vuelos))
    tiempos += [int(r.triangular(720, 1080, 800)) for _ in promo]
    quedan = {f"N{i:02}": 18 for i in range(48)} | {f"P{i:02}": 20 for i in range(11)}
    filas = []
    for i, (m, v) in enumerate(sorted(zip(tiempos, vuelos + promo), key=lambda x: x[0]), 1):
        hay = quedan[v] > 0
        quedan[v] -= hay
        filas.append(Compra(f"R{i:04}", m, v, hay, red.random() < corte))
    return filas


def saturacion(filas, capacidad=CAPACIDAD):
    """Medias horas seguidas en que el sistema de reservas no contesta."""
    carga, tramos = Counter(x.minuto // 30 for x in filas), []
    for k in sorted(carga):
        if carga[k] <= capacidad:
            continue
        if tramos and tramos[-1][1] == k * 30:
            tramos[-1] = (tramos[-1][0], (k + 1) * 30)
        else:
            tramos.append((k * 30, (k + 1) * 30))
    return tramos


@lru_cache(maxsize=1)
def jornada():
    x = simular()
    return x, saturacion(x)


def filas(que, monto=MONTO):
    """Una fila por compra. Volver a cobrar cuando se pierde la respuesta del banco no crea otra compra."""
    compras, caidas = jornada()
    sigue = lambda k: que.get(k) in ("sigue", "pendiente")
    for x in compras:
        actual = "aprobada" if x.lugar else "rechazada"
        falta = any(a <= x.minuto < b for a, b in caidas)
        app = ("aprobada" if sigue("reservas") else "espera") if falta else actual
        yield dict(folio=x.folio, hora=x.minuto / 60, monto=monto, banco=actual, app=app, sin="reservas" if falta else "", fraude=None, extra=int(x.corte and app == "aprobada" and sigue("banco")))


@lru_cache(maxsize=1)
def perfil():
    """Compras que alcanzan lugar, por media hora: son las que la app vendería, no todos los intentos."""
    c = Counter(x.minuto // 30 for x in jornada()[0] if x.lugar)
    return tuple(c[j] for j in range(48))


@lru_cache(maxsize=1)
def minutos():
    """Las mismas compras, minuto por minuto. Con medias horas el pico de dos horas sale de 347; de 12:08 a 14:08 hubo 357, y el tope se calcula con ese."""
    c = Counter(x.minuto for x in jornada()[0] if x.lugar)
    return tuple(c[j] for j in range(1440))


@lru_cache(maxsize=1)
def caso():
    n = jornada()[0]
    bien = sum(x.lugar for x in n)
    return dict(monto=MONTO, aprueba=bien / len(n), al_dia=bien, acepta=ACEPTA, horas=HORAS, deja=DEJA, cuesta=CUESTA, controles=0)


@lru_cache(maxsize=1)
def cifras():
    """Las cifras de la página."""
    f, c, d = list(filas(dict(reservas="sigue", banco="sigue"))), caso(), minutos()
    mal = [x for x in f if x["sin"] and x["app"] == "aprobada"]
    sin_lugar = sum(x["banco"] == "rechazada" for x in mal)
    dia = [[0, 0, 0] for _ in range(48)]
    for x in f:
        dia[int(x["hora"] * 2)][2 if x["sin"] else 0 if x["app"] == "aprobada" else 1] += 1
    topes = [p.tope(c, h, dia=d) for h in range(1, 73)]
    t = p.tope(c, dia=d)
    filtros = [REVISION[k] for k in ("modelo", "casos", "persona")]
    return dict(solicitudes=len(f), monto=MONTO, al_dia=c["al_dia"], dia=dia, sin=len(mal), malos=sin_lugar, dejan=(len(mal) - sin_lugar) * DEJA, cuestan=sin_lugar * CUESTA, dobles=sum(x["extra"] for x in f),
                caida=[z / 60 for z in (jornada()[1][0][0], jornada()[1][-1][1])], tramos=jornada()[1], decisiones=DECISIONES, ocultas=OCULTAS, sembrados=REVISION["sembrados"], filtros=filtros, quedan=REVISION["sembrados"] - sum(filtros),
                acepta=ACEPTA, horas=HORAS, caben=t["prestamos"], tope=t["dinero"], pierde=t["pierde"], para=p.horas_para(c, dia=d), caben_por_hora=[x["prestamos"] for x in topes], pierde_por_hora=[x["pierde"] for x in topes])


# ---------- Lo que usa el motor ----------
CASO = caso()
PIEZAS = ("busqueda", "asiento", "precio", "pasajero", "pago", "boleto")
ARREGLO = dict(reservas="espera", tarifas="vigente", puntos="despues", antifraude="persona",
               banco="consulta", vuelos="vigente", factura="despues", whatsapp="despues")


def csv_dia(datos, idioma):
    archivo = io.StringIO()
    w = csv.writer(archivo)
    es = idioma == "es"
    w.writerow(["folio", "hora", "monto", "decision_agente", "decision_app", "sin_respuesta", "pagos_extra"]
               if es else ["application", "time", "amount", "agent_decision", "app_decision", "no_answer", "extra_payments"])
    trad = dict(aprobada="approved", rechazada="rejected", espera="waiting")
    for x in datos:
        hora, minuto = divmod(round(x["hora"] * 60), 60)
        a, b = x["banco"], x["app"]
        w.writerow([x["folio"], f"{hora:02}:{minuto:02}", x["monto"], a if es else trad[a],
                    b if es else trad[b], x["sin"], x["extra"]])
    return archivo.getvalue()


@lru_cache(maxsize=1)
def incidencias():
    """Parte de las consultas del día que se quedó sin respuesta."""
    dia = list(filas(dict.fromkeys(ARREGLO, "sigue")))
    return dict(reservas=sum(bool(x["sin"]) for x in dia) / len(dia),
                banco=sum(x["extra"] for x in dia) / sum(x["app"] == "aprobada" for x in dia))


def conexiones(tabla):
    fallas = incidencias()
    return [dict(id=id_, pieza=PIEZAS[i], nombre=nombre, da=da, falla=fallas.get(id_, 0), plan=plan, via=via, provoca=False)
            for id_, i, (nombre, da, via, plan) in zip(ARREGLO, tabla["de"], tabla["con"])]


def actividad(c, que, al_dia, conexiones):
    """Cifras de un día a la escala elegida. No se extrapola la promoción al mes ni se le cuesta una falla a lo que no se observó."""
    return dict(solicitudes=round(al_dia / c["aprueba"]), pagos=al_dia, bruto=al_dia * c["deja"], monto=c["monto"], reserva=0,
                conexiones=[dict(id=x["id"], que=que[x["id"]], falla=x["falla"]) for x in conexiones])


ES = dict(
    preguntas=[
        ("¿Qué pasa si el sistema de reservas no contesta?", "Operaciones", "La compra espera y no se cobra. Al volver el sistema, la app revisa lugar y precio y avisa al cliente."),
        ("¿Qué pasa si se pierde la respuesta del banco?", "Tesorería", "La app consulta el mismo número único de operación antes de cobrar otra vez. Si venció el apartado, vuelve a apartar el asiento."),
        ("¿Qué precio se cobra si la tarifa cambió?", "Ventas", "El que vio el cliente, durante 15 minutos. Después la app vuelve a cotizar y el cliente decide."),
        ("¿Qué pasa si el cobro pasó y el boleto no sale?", "Operaciones", "Primero la app confirma si el boleto ya salió. Si en diez minutos no sale, cancela el cobro y libera el asiento."),
        ("¿Cuánto acepta perder el comité antes de detener las ventas?", "Comité", "$1 millón, incluidas las compras que el banco todavía no confirma."),
        ("¿Quién puede detener las ventas en fin de semana?", "Operaciones", "La guardia, sin pedir permiso. Tiene suplente y hace simulacros.")],
    responsables=["Ventas", "Operaciones", "Finanzas", "Servicio", "Tesorería", "Servicio"],
    guarda=["Búsquedas del día, sin datos personales", "Número único de operación, vuelo, asiento y hora en que vence el apartado", "Tarifa, impuestos, puntos y hora de cotización", "Nombre, fecha de nacimiento y contacto, cifrados", "Número único de operación, autorización del banco y referencia de tarjeta", "Boleto, factura, cambios y reembolsos"],
    casos=["Dos clientes escogen el mismo asiento. Solo uno lo aparta y la app ofrece parecidos al otro.",
           "Queda lugar en la ida y no en el regreso. La app no aparta ninguno ni cobra.",
           "El precio sube mientras el cliente llena sus datos. Dentro de 15 minutos paga lo que vio.",
           "Vence el apartado mientras el banco contesta. La app vuelve a apartar lugar o cancela el cobro.",
           "El banco cobró pero se perdió su respuesta. La app busca el número único de operación y no cobra otra vez.",
           "El sistema de reservas vuelve de golpe. La app revisa lugar y precio de cada compra en espera, en orden y sin pasar el tope.",
           "El cliente cancela antes de 24 horas, como marca la ley. El dinero vuelve una sola vez a la misma tarjeta.",
           "La app y el sitio venden a la vez el último boleto del tope. Solo pasa una compra.",
           "Falla la factura o el aviso después de emitir el boleto. La app reintenta solo esa tarea."],
    ia=["La IA entiende la búsqueda y ordena mensajes. Las reglas en código fijan el precio y venden el lugar.",
        "La IA explica qué incluye la tarifa, sin dar descuentos. Si no contesta, atiende una persona."],
    sal=["Conciliar cada boleto con su cobro y su asiento al cierre del día.",
         "Contar el tope en 24 horas corridas (app y sitio juntos) y detener ventas en un simulacro.",
         "Ensayar una promoción con diez veces más búsquedas, incluso sin memoria rápida (caché), antes de anunciarla."],
    acciones=dict(vigente="Usa el último dato confirmado", consulta="Consulta el mismo número único de operación", despues="Lo intenta después"),
    palabras=[("Las aprobaciones, los montos y los depósitos", "El precio, el lugar y el cobro"), ("quien pide", "el cliente"), ("depositó", "vendió"), ("solicitudes", "compras"), ("solicitud", "compra"), ("depósitos", "ventas")],
    pide=dict(tope="Activar un tope diario de ventas que la app no pueda rebasar y nombrar a quien puede detenerlas."),
    ejemplo="Las cifras son de un día inventado de promoción. Cada boleto deja {uno} de ganancia y reubicar a un pasajero sin lugar cuesta {cuesta}.",
    dia="Al repetir ese día de promoción ({solicitudes} compras), la app vendió {salieron} sin apartar lugar. De esos pasajeros, {indebidas} se habrían quedado sin asiento y reubicarlos habría costado {importe}.",
    espera="Al repetir ese día de promoción, la app dejó en espera {en_espera} de {solicitudes} compras, de las cuales {validas} tenían lugar al llegar ({lote} en boletos). Al volver el sistema, revisa lugar y precio y vende solo hasta el tope.",
    dobles="Cuando se perdió la respuesta del banco, la app repitió {extras} [cobro|cobros] por {extra}, que habría que devolver.",
    saldo="Los boletos con lugar habrían dejado {bruto} de ganancia; después de reubicar a los demás quedarían {saldo}.",
    revision="La revisión atrapó {hallados} de {sembrados} errores de prueba; [quedó|quedaron] {omitidos} sin atrapar.",
    limite="El comité acepta perder {acepta} y cada pasajero sin lugar cuesta {cuesta}. Si detener ventas toma {lapso}, el tope es {tope} {cuando} (en boletos de {monto}).",
    para="Para vender {al_dia} boletos al día, incluso en horas pico, la guardia debe detener las ventas en {para} o menos.",
    sigue="La app vende sin respuesta de {siguen}.",
    firma="«f» autorizó vender si «x» no contesta.",
    provoca="El cliente puede provocar la falla de {provoca} y la app sigue sin esa respuesta.",
    perfil="El archivo trae pocos horarios; el cálculo usa la curva por hora del día inventado.",
    prueba="Probar que no cobra dos veces si se pierde la respuesta del banco.",
    cambia=["Un solo boleto vendido sin lugar o un cobro repetido detiene las ventas.", "El tope solo sube si la guardia demuestra que detiene las ventas en menos tiempo."],
    sale=dict(tope="Abrir con un tope de {tope} {cuando}: [cabe|caben] {caben} de {al_dia} boletos diarios.",
              abre="Abrir para [el único boleto|los {al_dia} boletos] al día, dentro del tope.",
              nada="No abrir: ni un boleto diario cabe en el tope.",
              no_deja="No abrir: cada boleto cuesta más de lo que deja."),
    capas="Capas y servicios", falla="Qué pasa si falla un módulo",
    ejemplo_con="En este ejemplo solo fallan el sistema de reservas y la respuesta del banco. El porcentaje se mide sobre las consultas a cada sistema.",
    plan="No contesta {nombre}. {accion}.")
EN = dict(
    preguntas=[
        ("What if the reservation system does not answer?", "Operations", "The purchase waits with no charge. When the system returns, the app rechecks seat and price and notifies the customer."),
        ("What if the bank’s reply is lost?", "Treasury", "The app checks the same unique order ID before charging again. If the seat hold expired, it holds the seat again."),
        ("What price applies if the fare changes?", "Sales", "The price the customer saw, locked for 15 minutes. After that, the app requotes and the customer decides."),
        ("What if the card is charged but no ticket comes out?", "Operations", "First the app checks whether the ticket was issued. If not within ten minutes, it voids the charge and releases the seat."),
        ("How much can the committee lose before stopping sales?", "Committee", "$1 million, including purchases the bank has not confirmed yet."),
        ("Who can stop sales on a weekend?", "Operations", "The on-call team, without asking. They have a backup and run shutdown drills.")],
    responsables=["Sales", "Operations", "Finance", "Customer service", "Treasury", "Customer service"],
    guarda=["The day’s searches, with no names", "Unique order ID, flight, seat, and hold expiration", "Fare, taxes, points, and quote timestamp", "Name, date of birth, and contact info, encrypted", "Unique order ID, bank authorization, and card reference", "Ticket, tax invoice, changes, and refunds"],
    casos=["Two customers pick the same seat. Only one holds it; the other sees similar seats.",
           "A seat is open outbound but not on the return. Neither is held and nothing is charged.",
           "The fare rises while the customer enters details. Within 15 minutes they pay the quoted price.",
           "The seat hold expires while the bank replies. The app re-holds the seat or voids the charge.",
           "The bank charged the card but its reply was lost. The app checks the unique order ID and never double-charges.",
           "The reservation system comes back online at once. The app rechecks seat and price for each waiting purchase in order, within the cap.",
           "The customer cancels within 24 hours, as Mexican law allows. The refund returns to the same card, once.",
           "The app and website sell the last ticket under the cap at the same time. Only one purchase goes through.",
           "The invoice or notification fails after ticketing. The app retries only the failed step."],
    ia=["AI understands the search and routes messages. Rules in code set the price and sell the seat.",
        "AI explains what the fare includes and never gives discounts. A person steps in if it fails."],
    sal=["Reconcile every ticket against its charge and seat at day’s end.",
         "Enforce a rolling 24-hour cap across app and website together, and test stopping sales in a drill.",
         "Stress-test a sale at ten times normal search volume, including with the cache off, before announcing it."],
    acciones=dict(vigente="Uses last confirmed data", consulta="Checks the same unique order ID", despues="Retries later"),
    palabras=[("Approvals, amounts, and payouts", "Price, seat, and charge"), ("the applicant", "the customer"), ("applications", "purchases"), ("application", "purchase"), ("disbursed", "sold"), ("payouts", "sales")],
    pide=dict(tope="Enforce a daily sales cap the app cannot exceed and name who can stop sales."),
    ejemplo="These figures come from a fictional sale day, with all amounts in Mexican pesos. Each ticket earns {uno} in margin, and rebooking a passenger without a seat costs {cuesta}.",
    dia="Replaying that sale day ({solicitudes} purchases), the app sold {salieron} without holding a seat. Of those passengers, {indebidas} would have had no seat, and rebooking them would have cost {importe}.",
    espera="Replaying that sale day, the app held {en_espera} of {solicitudes} purchases, of which {validas} had seats when they came in ({lote} in ticket sales). When the system returns, it rechecks seat and price and sells only up to the cap.",
    dobles="When the bank’s reply was lost, the app made {extras} duplicate [charge|charges] totaling {extra} to refund.",
    saldo="Tickets with seats would have earned {bruto} in margin; after rebooking the rest, {saldo} would remain.",
    revision="The review caught {hallados} of {sembrados} test bugs and missed {omitidos}.",
    limite="The committee accepts losing {acepta}, and each passenger without a seat costs {cuesta}. If stopping sales takes {lapso}, the cap is {tope} {cuando} (at {monto} per ticket).",
    para="To sell {al_dia} tickets a day, even at peak hours, the on-call team must stop sales in {para} or less.",
    sigue="The app sells without a reply from {siguen}.",
    firma="«f» signed off on selling if «x» does not answer.",
    provoca="A customer can trigger a failure in {provoca} and the app still proceeds.",
    perfil="The file has too few timestamps; this estimate uses the fictional day’s hourly pattern.",
    prueba="Verify nobody is charged twice if the bank’s reply is lost.",
    cambia=["Any ticket sold without a seat or any duplicate charge stops sales.", "The cap rises only after the on-call team proves a faster shutdown."],
    sale=dict(tope="Launch with a cap of {tope} {cuando}: {caben} of {al_dia} daily tickets fit.",
              abre="Launch for [the one daily ticket|all {al_dia} daily tickets], within the cap.",
              nada="Do not launch: not even one daily ticket fits the cap.",
              no_deja="Do not launch: each ticket costs more than it earns."),
    capas="Layers and services", falla="What happens when a module fails",
    ejemplo_con="In this example only the reservation system and bank replies fail. Each rate is measured over calls to that system.",
    plan="{nombre} does not answer. {accion}.")
T = dict(es=ES, en=EN)
