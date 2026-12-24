"""Genera Purgatory Castle a partir de Odawara Infiltration (XL, e144)."""
import argparse
import random
from pathlib import Path
from struct import pack_into

from battle import BASE, INACTIVA, Batalla, definiciones, exigir, nodo, posicion

CAPITANES_PISO_1 = (163, 167)  # U160 queda fuera: ninguna partida automatica logro llegar a el
# Dos guardias originales al lado del punto de inicio del piso 2.
POSICIONES_PISO_2 = (126, 127)
TIPOS_CAPITAN = {448: 38, 449: 39}
CAPITAN_MINIMO = 163
# Sala de entrada del piso 2, en coordenadas del archivo: mundo = (archivo - origen del piso) * 40 + 4000. Son puntos por los que el
# jugador camino en las pruebas; el resto del piso queda tras puertas que abrian los eventos originales.
ARENA_PISO_2 = [(round((x - 4000) / 40) + 600, round((z - 4000) / 40) + 50)
                for x, z in ((7350, 12880), (7700, 13500), (7700, 12350), (6900, 12350), (7650, 12950), (7000, 13300))]
SALIDAS = (8, 24)
DERROTA = 60


def generar(original, semilla):
    batalla = Batalla(original)
    rng = random.Random(semilla)
    conservar = {i for i in range(len(batalla.unidades.filas))
                 if definiciones(batalla.tipo(i))[0] >= 508}
    capitanes = []
    for piso, opciones in enumerate((CAPITANES_PISO_1, POSICIONES_PISO_2), 1):
        candidatas = batalla.piso(piso)
        capitan = rng.choice(opciones)
        capitanes.append(capitan)
        if piso == 2:
            def_previa = definiciones(batalla.tipo(capitanes[0]))[0]
            tipo = next(t for d, t in TIPOS_CAPITAN.items() if d != def_previa)
            unidad = batalla.unidades.filas[capitan]
            batalla.unidades.filas[capitan] = bytes((tipo,)) + unidad[1:]
        x, z = posicion(batalla.unidades.filas[capitan])
        cercanas = [i for i in candidatas if batalla.unidades.filas[i][1] == 1
                    and batalla.unidades.filas[i][16] == 0
                    and definiciones(batalla.tipo(i))[0] in (446, 447)]
        cercanas.sort(key=lambda i: (posicion(batalla.unidades.filas[i])[0] - x) ** 2
                      + (posicion(batalla.unidades.filas[i])[1] - z) ** 2)
        escuadras = rng.sample(cercanas[:5], rng.randint(2, 3))
        lugares = rng.sample(ARENA_PISO_2, 1 + len(escuadras)) if piso == 2 else None
        for i in (capitan, *escuadras):
            unidad = bytearray(batalla.unidades.filas[i])
            if lugares:
                pack_into("<HH", unidad, 2, *lugares.pop())
            pack_into("<H", unidad, 10, capitan)  # Enlace de unidad.
            pack_into("<H", unidad, 14, capitan)  # Ancla de la lista de unidades.
            batalla.unidades.filas[i] = bytes(unidad)
            conservar.add(i)

    for i, unidad in enumerate(batalla.unidades.filas):
        if i not in conservar:
            batalla.unidades.filas[i] = unidad[:19] + bytes((INACTIVA,))

    # Conservar IDs, espacios de cada evento, clima y arranque del escenario.
    eventos = batalla.eventos[:]
    for i, evento in enumerate(eventos):
        if i in (0, 1) or evento.clase == 8:
            continue
        # Un evento sin disparar no puede satisfacer su propio C6 positivo.
        batalla.eventos[i] = evento.sustituir(6, [nodo(6, i, 1)], [])
    primero, segundo = SALIDAS
    batalla.eventos[primero] = eventos[primero].sustituir(
        7, [nodo(17, capitanes[0], 2, 1)], [nodo(41, 6)])
    batalla.eventos[10] = eventos[10].sustituir(
        4, [nodo(6, primero, 1)], [a for a in eventos[10].acciones if a[0] == 12])
    batalla.eventos[segundo] = eventos[segundo].sustituir(
        7, [nodo(255, 2), nodo(6, primero, 1), nodo(17, capitanes[1], 2, 1)], [nodo(41, 2)])

    # e144 no trae evento de derrota. El camino nativo sigue disponible;
    # esta comprobación usa el jugador controlado en cualquiera de los pisos.
    if not any(evento.clase == 8 for evento in eventos):
        batalla.eventos[DERROTA] = eventos[DERROTA].sustituir(
            8, [nodo(17, len(batalla.unidades.filas), 2, 1)], [nodo(41, 3)])
    datos = batalla.escribir()
    exigir(len(datos) == len(original), "Cambió el tamaño de idx_0596")
    return datos


def solo_eventos(original):
    batalla = Batalla(original)
    evento = batalla.eventos[SALIDAS[0]]
    indices = [i for i, c in enumerate(evento.condiciones) if c == nodo(4, 5, 1)]
    exigir(len(indices) == 1, "No se encontró la condición original de salida de e144")
    evento.condiciones[indices[0]] = nodo(17, CAPITAN_MINIMO, 2, 1)
    return batalla.escribir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--semilla", type=int)
    modo.add_argument("--solo-eventos", action="store_true")
    parser.add_argument("--salida", required=True, type=Path)
    opciones = parser.parse_args()
    try:
        original = BASE.read_bytes()
        if opciones.solo_eventos:
            datos = solo_eventos(original)
        else:
            from verify import verificar

            datos = generar(original, opciones.semilla)
            verificar(datos, original)
        opciones.salida.write_bytes(datos)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
