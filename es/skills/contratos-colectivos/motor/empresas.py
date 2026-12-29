"""Padrones y propuestas reproducibles de las tres empresas inventadas."""
import random

AREAS_HOTEL = [
    ("Habitaciones", 190, 1, (385, 470)),
    ("Restaurante y cocina", 170, 1, (400, 560)),
    ("Recepción", 60, 1, (430, 590)),
    ("Mantenimiento y jardines", 80, 0, (400, 560)),
    ("Oficinas", 100, 0, (460, 760)),
]
TURNOS_HOTEL = [("día", 300, 48), ("mixto", 80, 45), ("noche", 40, 42)]
FAMILIAS_AUTOBUSES = [(0, 130), (2, 60), (3, 80), (4, 110), (5, 60)]
FOCOS = {"fabrica": ((0, 50), (15, 99)), "hotel": ((0, 40), (0, 5)), "autobuses": ((40, 99), (0, 99))}


def padron_hotel():
    r = random.Random(2312)
    turnos = iter((turno, horas) for turno, n, horas in TURNOS_HOTEL for _ in range(n))
    filas = []
    for area, n, cubre, (lo, hi) in AREAS_HOTEL:
        for _ in range(n):
            ant = round(min(22, r.expovariate(1 / 4.3)), 1)
            edad, sueldo = r.randint(19, 37) + int(ant), r.randint(lo, hi)
            turno, horas = next(turnos) if cubre else ("día", 48)
            filas.append([edad, ant, ant, sueldo, dict(area=area, turno=turno, horas=horas, cubre=cubre)])
    return filas


def padron_autobuses():
    r = random.Random(77)
    filas = []
    for familia, n in FAMILIAS_AUTOBUSES:
        for _ in range(n):
            ant = r.randint(0, 240) / 10
            edad, sueldo = r.randint(22, 36) + int(ant), r.randint(480, 700) + int(4 * ant)
            filas.append([edad, ant, ant, sueldo, dict(familia=familia)])
    return filas


def configura(empresa, caso):
    """Agrega al caso de fábrica los datos del ejemplo que se pide."""
    if empresa not in FOCOS:
        raise ValueError("Empresa desconocida: " + str(empresa))
    caso["empresa"] = empresa
    if empresa == "fabrica":
        return caso
    sueldo = lambda puntos: dict(tipo="sueldo", puntos=puntos)
    if empresa == "hotel":
        caso.update(padron=padron_hotel(), autorizado=14e6)
        caso["huelga"]["margen_dia"] = .9e6
        pide = [sueldo(.07), dict(tipo="jornada", horas=40)]
        ofrece = [sueldo(.065), dict(tipo="jornada", horas={2027: 44, 2028: 42, 2029: 40})]
    else:
        caso.update(padron=padron_autobuses(), autorizado=22e6, vigente=[dict(tipo="fondo_ahorro", puntos=.10)])
        caso["huelga"]["margen_dia"] = 1e6
        pide = [sueldo(.06), dict(tipo="servicio", prima=11500, incremento=.10)]
        ofrece = [sueldo(.06),
                  dict(tipo="servicio", prima=11500 * (1 - .35), incremento=.05, aportacion=True),
                  dict(tipo="servicio", prima=7500, incremento=.05, cobertura="sin_familia", efectivo=True)]
    caso["propuestas"] = [
        dict(nombre="Petición", clausulas=pide),
        dict(nombre="Oferta", clausulas=ofrece),
    ]
    return caso
