"""Purgatory Castle v3: los pisos 1 a 4 de Odawara Infiltration (e144). En cada uno, un general cuida la puerta (cada 5 pisos purgatory.cpp pone a un personaje jugable) y esta no abre hasta vencerlo.
python castle.py <cantidad> <salida>   (piscina de batallas de 18432 bytes, sin final: todo piso lleva a otro)

Fila de unidad (20 bytes): 0 tipo, 1 bando, 2/4 posicion, 6 orientacion, 10 lider, 12 orden de la IA, 14 OBJETIVO, 16 rol, 19 estado.
Fila de tipo (12 bytes): 0 vida, 2 personaje, 4 escolta, 6 soldados, 7 a 9 armas, 11 nivel. El objetivo 188 es el jugador."""
import random
import sys
from collections import Counter
from pathlib import Path
from struct import pack, pack_into, unpack_from

from battle import BASE, INACTIVA, ORIGINALES, Batalla, definiciones, exigir, nodo

JUGADOR = 188
ATACA, ESPERA = 1, 2  # orden de la IA: ir por el objetivo o quedarse en su lugar (medido; antes estaban al reves)
# piso: guardian, su lugar (None: el original), escoltas, evento de salida, portal, evento que abre al vencerlo y sus puertas, evento de inicio y sus puertas
PISOS = {
    1: (15, (490, 525), ((140, (500, 515)), (141, (500, 535))), 8, 5, 10, (0,), None, ()),
    2: (14, (1062, 75), ((121, (1050, 65)), (122, (1050, 85))), 24, 76, 25, (71,), None, ()),
    3: (9, None, ((77, None), (78, None)), 46, 141, 33, (150, 153, 156, 159, 162, 165), 26, (148,)),
    4: (6, None, ((33, None), (35, None)), 56, 250, 55, (246, 254), None, ()),
}
JEFES = {0, 1, 2, 6, 15}  # tipos que purgatory.cpp ocupa con los personajes jugables: nadie mas puede usarlos
BASES = (489,)
VICTORIA, DERROTA = 0, 60
TEXTO_VICTORIA = 22  # frase sin nombres; purgatory.cpp pone ahi la de la torre
CAPITANES = 4  # tropas de cada piso que pasan a tener un oficial con nombre


def oficiales():
    """Los oficiales con nombre que salen como enemigos en todas las batallas."""
    vistos = {}
    for ruta in sorted(ORIGINALES.glob("idx_0*.bin")):
        if not 452 <= int(ruta.stem[-4:]) <= 700:
            continue
        try:
            b = Batalla(ruta.read_bytes())
        except Exception:
            continue
        for u in b.unidades.filas:
            if u[1] == 1 and u[0] < len(b.tipos.filas):
                t = b.tipos.filas[u[0]]
                if 20 <= definiciones(t)[0] <= 195 and definiciones(t)[0] not in {23, 24, 26}:  # 0 a 18 jugables y 19 Lu Bu salen como jefes; desde 196 no tienen nombre; 23, 24 y 26 usan el cuerpo de un jugable, que no estaria cargado
                    vistos.setdefault(definiciones(t)[0], t)
    return sorted(vistos)


def generar(original, semilla, nombres):
    b = Batalla(original)
    azar = random.Random(semilla)
    filas, tipos = b.unidades.filas, b.tipos.filas
    enemigos = {p: [i for i in b.piso(p) if filas[i][1] == 1] for p in PISOS}
    activas = {i for lista in enemigos.values() for i in lista}
    es_tropa = lambda i: definiciones(b.tipo(i))[0] >= 300 and definiciones(b.tipo(i))[0] not in BASES
    guarnicion = {p: [filas[i][0] for i in enemigos[p] if es_tropa(i)] for p in PISOS}
    libres = [t for t in range(len(tipos) - 4) if t not in JEFES | {filas[i][0] for i in activas if es_tropa(i) or definiciones(b.tipo(i))[0] in BASES}]
    capitanes = azar.sample(nombres, 32)

    def nuevo(datos):
        t = libres.pop()
        tipos[t] = datos
        return t

    for piso, (guardian, lugar, escoltas, *_) in PISOS.items():
        tropas = [i for i in enemigos[piso] if es_tropa(i)]
        # Tropas de cualquiera de los pisos: una faccion entera, o la mitad de otra.
        mezcla = guarnicion[azar.choice(list(PISOS))] + (guarnicion[azar.choice(list(PISOS))] if azar.random() < 0.5 else [])
        clases = azar.sample(sorted(set(mezcla)), min(8, len(set(mezcla))))
        pesos = [Counter(mezcla)[c] for c in clases]
        fijos = {guardian, *(i for i, _ in escoltas)}
        ascendidos = azar.sample([i for i in tropas if i not in fijos], CAPITANES)
        lugares = {guardian: lugar, **dict(escoltas)}
        for i in enemigos[piso]:
            u = bytearray(filas[i])
            if u[16] != 5:  # 5: base, conserva sus enlaces
                if u[16] == 1:  # refuerzo que espera un evento de la batalla original, que aqui no ocurre: que este desde el inicio
                    u[16], u[17] = 0, 99
                pack_into("<H", u, 14, JUGADOR)
                if unpack_from("<H", u, 10)[0] not in enemigos[piso]:
                    pack_into("<H", u, 10, guardian)
                u[12] = ATACA if azar.random() < 0.7 else ESPERA
            if i in tropas:
                u[0] = azar.choices(clases, pesos)[0]
            if i == guardian:
                u[0] = nuevo(pack("<HHH", 360, capitanes.pop(), 451) + bytes((5, 4, 1, 0, 0x17, 0x41)))
            elif i in ascendidos or (i not in tropas and u[16] != 5):
                u[0] = nuevo(pack("<HHH", 300, capitanes.pop(), 450) + bytes((3, 4, 1, 0, 0x17, 0x37)))
            if i in lugares:
                u[12] = ESPERA
                if lugares[i]:
                    pack_into("<HH", u, 2, *lugares[i])
                    u[6] = 6
            filas[i] = bytes(u)
    for i, u in enumerate(filas):
        if i not in activas and definiciones(b.tipo(i))[0] < 508:
            filas[i] = u[:19] + bytes((INACTIVA,))

    eventos = b.eventos[:]
    for i, e in enumerate(eventos):
        if i and e.clase != 8:
            b.eventos[i] = e.sustituir(6, [nodo(6, i, 1)], [])  # exige haberse disparado: nunca ocurre
    for guardian, _, _, salida, portal, abre, puertas, inicio, primeras in PISOS.values():
        vencido = nodo(17, guardian, 2, 1)
        b.eventos[abre] = eventos[abre].sustituir(4, [vencido], [nodo(12, p) for p in puertas])
        if inicio:
            b.eventos[inicio] = eventos[inicio].sustituir(4, [nodo(255)], [nodo(12, p) for p in primeras])
        b.eventos[salida] = eventos[salida].sustituir(7, [nodo(255, 2), vencido, nodo(4, portal, 1)], [nodo(41, 6)])
    b.eventos[VICTORIA].acciones[0] = nodo(40, 1, TEXTO_VICTORIA, 192, 192, 192, 192, 192)
    b.eventos[DERROTA] = eventos[DERROTA].sustituir(8, [nodo(17, len(filas), 2, 1)], [nodo(41, 3)])
    for e in b.eventos:
        e.arbol()
    exigir(not any(filas[i][0] in JEFES for i in activas), "un tipo de los jefes esta en uso")
    datos = b.escribir()
    exigir(len(datos) == len(original) and datos[:24] == original[:24], "cambio el tamano o las secciones de idx_0596")
    return datos


if __name__ == "__main__":
    original, nombres = BASE.read_bytes(), oficiales()
    piscina = [generar(original, s, nombres) for s in range(int(sys.argv[1]))]
    Path(sys.argv[2]).write_bytes(b"".join(piscina))
    b = Batalla(piscina[0])
    for piso, (guardian, *_) in PISOS.items():
        vivos = [i for i in b.piso(piso) if b.unidades.filas[i][1] == 1 and b.unidades.filas[i][19] == 0]
        print(f"piso {piso}: guardian {definiciones(b.tipo(guardian))[0]}, {len(vivos)} grupos, {len({b.unidades.filas[i][0] for i in vivos})} clases, {sum(b.tipo(i)[6] for i in vivos)} soldados")
    print(len(piscina), "batallas,", len(set(piscina)), "distintas,", len(nombres), "oficiales posibles")
