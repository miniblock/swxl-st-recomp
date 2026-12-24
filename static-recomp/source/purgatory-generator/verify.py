"""Verifica estáticamente una batalla generada de dos pisos para e144 (un jugador)."""
import argparse
from pathlib import Path
from struct import unpack_from

from battle import BASE, INACTIVA, Batalla, definiciones, exigir, parametros, posicion


def guion(batalla):
    """Valida referencias del subconjunto emitido por generate.py."""
    n_unidades = len(batalla.unidades.filas)
    n_eventos = len(batalla.eventos)
    arboles = []
    for i, evento in enumerate(batalla.eventos):
        exigir(evento.flags == 0, f"EV{i}: flags iniciales no válidos")
        arboles.append(evento.arbol())
        for c in evento.condiciones:
            p = parametros(c)
            if c[0] == 6:
                exigir(p[0] < n_eventos and p[1] == 1, f"EV{i}: referencia C6 inválida")
            elif c[0] == 17:
                exigir(p[0] <= n_unidades and p[1:3] == (2, 1), f"EV{i}: referencia C17 inválida")
            else:
                exigir(c[0] in (45, 254, 255), f"EV{i}: condición no contemplada: C{c[0]}")
        for a in evento.acciones:
            tipo = unpack_from("<H", a)[0]
            arg = parametros(a)[0]
            if tipo == 12:
                exigir(arg < len(batalla.puertas.filas), f"EV{i}: puerta inexistente")
            elif tipo == 41:
                exigir((evento.clase == 7 and arg in (2, 6)) or (evento.clase == 8 and arg == 3),
                        f"EV{i}: A41[{arg}] no válido para clase {evento.clase}")
            else:
                exigir(tipo in (13, 40), f"EV{i}: acción no contemplada: A{tipo}")
    return arboles


def ejecutar(batalla, arboles, anteriores, caidos, jugador_caido=False, inicio=False):
    """Cierre de eventos alcanzables con C6 positivo y los KOs indicados."""
    def verdad(arbol):
        if arbol is None:
            return True
        c, hijos = arbol
        tipo = c[0]
        if tipo == 255:
            return all(map(verdad, hijos))
        if tipo == 254:
            return any(map(verdad, hijos))
        arg = parametros(c)[0]
        if tipo == 6:
            return arg in disparados
        if tipo == 17:
            return jugador_caido if arg == len(batalla.unidades.filas) else arg in caidos
        return inicio  # C45, inicio.

    disparados = set(anteriores)
    while True:
        nuevos = {i for i, arbol in enumerate(arboles) if i not in disparados and verdad(arbol)}
        if not nuevos:
            break
        disparados.update(nuevos)
        if any(a[0] == 41 for i in nuevos for a in batalla.eventos[i].acciones):
            break  # Las dependencias de la salida se evalúan en el piso siguiente.
    salidas = [(i, parametros(a)[0]) for i in sorted(disparados - anteriores)
               for a in batalla.eventos[i].acciones if a[0] == 41]
    return disparados, salidas


def verificar(datos, original):
    exigir(len(datos) <= len(original), "El archivo supera el tamaño de idx_0596")
    batalla, base = Batalla(datos), Batalla(original)
    for nombre in ("tipos", "mensajes", "dialogos", "puertas"):
        exigir(getattr(batalla, nombre) == getattr(base, nombre), f"Cambió la tabla de {nombre}")
    unidades = batalla.unidades.filas
    exigir(len(unidades) == len(base.unidades.filas), "Cambió el número de unidades")
    exigir(len(batalla.eventos) == len(base.eventos), "Cambió el número de eventos")
    for i, u in enumerate(unidades):
        exigir(u[0] < len(batalla.tipos.filas), f"U{i}: índice de tipo fuera de rango")
        for offset in (10, 14):
            exigir(unpack_from("<H", u, offset)[0] < len(unidades), f"U{i}: enlace fuera de rango")
        exigir(u[19] in (0, INACTIVA), f"U{i}: estado inicial fuera del perfil")
        if definiciones(batalla.tipo(i))[0] >= 508:
            exigir(u == base.unidades.filas[i], f"U{i}: cambió la casilla del jugador")

    arboles = guion(batalla)
    resumen = []
    disparados = set()
    for piso, resultado in enumerate((6, 2), 1):
        activas = [i for i in batalla.piso(piso) if unidades[i][19] == 0]
        jugadores = [i for i in activas if definiciones(batalla.tipo(i))[0] >= 508]
        enemigos = [i for i in activas if i not in jugadores]
        exigir(len(jugadores) == 4 and sum(definiciones(batalla.tipo(i))[0] == 508
                                           for i in jugadores) == 1, f"Piso {piso}: casillas inválidas")
        exigir(all(unidades[i][1] == 1 and unidades[i][16] == 0 and batalla.tipo(i)[6] > 0
                   for i in enemigos), f"Piso {piso}: unidad ajena al combate")
        capitanes = [i for i in enemigos if definiciones(batalla.tipo(i))[0] in (448, 449)]
        exigir(len(capitanes) == 1, f"Piso {piso}: se requiere un capitán genérico")
        capitan = capitanes[0]
        tropas = sum(batalla.tipo(i)[6] for i in enemigos) - 1
        exigir(8 <= tropas <= 12, f"Piso {piso}: tropas fuera del rango esperado")
        for i in enemigos:
            exigir(piso == 2 or posicion(unidades[i]) == posicion(base.unidades.filas[i]),
                    f"Piso {piso}: U{i} fuera de su posición original")
            exigir(unpack_from("<H", unidades[i], 10)[0] in enemigos
                    and unpack_from("<H", unidades[i], 14)[0] in enemigos,
                    f"Piso {piso}: U{i} enlaza una unidad inactiva")

        if piso == 2:  # Se recolocan en la sala de entrada, cada uno en su punto.
            from generate import ARENA_PISO_2

            puntos = [unpack_from("<HH", unidades[i], 2) for i in enemigos]
            exigir(len(set(puntos)) == len(puntos) and set(puntos) <= set(ARENA_PISO_2),
                    "Piso 2: enemigos fuera de la sala de entrada")

        previos = disparados
        disparados, salidas = ejecutar(batalla, arboles, previos, set(), inicio=piso == 1)
        exigir(not salidas, f"Piso {piso}: salida sin derrotar al capitán")
        _, salidas = ejecutar(batalla, arboles, disparados, set(enemigos) - {capitan})
        exigir(not salidas, f"Piso {piso}: salida al derrotar solo las tropas")
        _, salidas = ejecutar(batalla, arboles, disparados, set(), jugador_caido=True)
        exigir(len(salidas) == 1 and salidas[0][1] == 3, f"Piso {piso}: falta derrota del jugador")

        siguientes, salidas = ejecutar(batalla, arboles, disparados, {capitan})
        exigir(len(salidas) == 1 and salidas[0][1] == resultado, f"Piso {piso}: salida inalcanzable")

        # Reserva conservadora: una plaza de cada pool por actor u objeto
        # de guion A12/A13, incluso si comparten modelo o no usan controlador.
        actores = tropas + 2
        eventos_piso = siguientes - previos
        objetos = actores + sum(a[0] in (12, 13) for i in eventos_piso
                                for a in batalla.eventos[i].acciones)
        exigir(objetos <= 148 and objetos <= 128 and objetos <= 24,
                f"Piso {piso}: excede un límite de objetos, controladores o modelos")
        disparados = siguientes
        evento, _ = salidas[0]
        resumen.append(f"Piso {piso}: capitán U{capitan} (def {definiciones(batalla.tipo(capitan))[0]}), "
                       f"{tropas} tropas, EV{evento} -> A41[{resultado}]; "
                       f"reserva: {objetos}/148 objetos, {objetos}/128 controladores, "
                       f"{objetos}/24 modelos.")
    dos_pisos = set(batalla.piso(1) + batalla.piso(2))
    for i, u in enumerate(unidades):
        if definiciones(batalla.tipo(i))[0] < 508:
            exigir(u[19] == INACTIVA or i in dos_pisos,
                    f"U{i}: activo fuera de los dos pisos")
    return resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path)
    opciones = parser.parse_args()
    try:
        for piso in verificar(opciones.archivo.read_bytes(), BASE.read_bytes()):
            print(piso)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
