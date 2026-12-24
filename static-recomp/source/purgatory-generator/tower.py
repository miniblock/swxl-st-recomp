"""Genera torre.bin: batallas de un solo piso para los 20 pisos de los 5 castillos.
python tower.py <salida>   (usa pisos.json: suelo, salida e inicio de cada piso, medidos en el juego)

Formato (little endian):
  "TRRE", u32 cantidad; `cantidad` registros de 164 bytes (struct '<II4H5f24f2f4H4H8B');
  luego los datos de batalla, cada uno redondeado a sector de 2048.

Fila de unidad (20 bytes): 0 tipo, 1 bando, 2/4 posicion, 6 orientacion, 10 lider, 12 orden IA, 14 objetivo, 16 rol, 19 estado.
Fila de tipo (12 bytes): 0 vida, 2 personaje, 4 escolta, 6 soldados, 7..9 armas, 11 nivel.
Conversion: mundo = (archivo - area[0..1]) * 40 + 4000. Las puertas las abre purgatory.cpp, no los eventos.
"""
import json
import math
import random
import sys
import struct
from heapq import heappop, heappush
from pathlib import Path
from struct import pack, pack_into, unpack_from

from battle import INACTIVA, ORIGINALES, Batalla, definiciones, exigir, nodo, parametros, posicion

ATACA, ESPERA = 1, 2
JEFES = {0, 1, 2, 6, 15}
SPARE = [0, 1, 2, 6, 15, 0, 0, 0]
BASES = (489,)
CAPITANES = 4
ORIGEN = (4000.0, 4000.0)
VARIANTES = 6
BARRILES = (9, 8)
ARCONES = (17, 7)

CASTILLOS = {
    0: ([119], 5),   # 13: solo la infiltración (mapa 319); las defensas no traen oficiales
    1: ([128], 3),   # 14: infiltración (mapa 325)
    2: ([133], 4),   # 15: infiltración (mapa 329)
    3: ([138], 4),   # 16: infiltración (mapa 334)
    4: ([144], 4),   # 17/e144: la infiltración de Odawara (mapa 339)
}
AREAS = {
    0: [(50, 50, 750, 500), (850, 50, 500, 500), (50, 600, 750, 500), (850, 600, 500, 500), (50, 1150, 500, 250)],
    1: [(50, 50, 750, 250), (850, 50, 500, 500), (50, 350, 750, 500)],
    2: [(50, 50, 250, 500), (350, 50, 250, 750), (650, 50, 500, 750), (1200, 50, 250, 500)],
    3: [(50, 50, 500, 500), (600, 50, 500, 500), (50, 600, 500, 500), (600, 600, 500, 500)],
    4: [(50, 50, 500, 500), (600, 50, 500, 250), (50, 600, 250, 500), (350, 600, 500, 500)],
}


def oficiales():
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
                who = definiciones(t)[0]
                if 20 <= who <= 195 and who not in {23, 24, 26}:  # esos tres usan el cuerpo de un jugable, que no estaria cargado
                    vistos.setdefault(who, t)
    return sorted(vistos)


def en_area(pos, area):
    x, z = pos
    ax, az, aw, ah = area
    return ax <= x < ax + aw and az <= z < az + ah


def mundo(file_pos, area):
    return ((file_pos[0] - area[0]) * 40.0 + ORIGEN[0], (file_pos[1] - area[1]) * 40.0 + ORIGEN[1])


class Piso:
    """El suelo de un piso en celdas de 200, con la distancia caminando hasta la salida."""
    def __init__(self, datos):
        self.suelo, self.salida, self.inicio = datos["suelo"], tuple(datos["salida"]), tuple(datos["inicio"])
        self.pared = {(x, z) for z, fila in enumerate(datos["pared"]) for x, c in enumerate(fila) if c == "x"}  # segun la IA: puertas, pilares y rincones
        a, b, c, d = datos.get("zanja", (0, 0, -1, -1))
        self.zanja = {(x, z) for x in range(a, c + 1) for z in range(b, d + 1)}  # en 4.0 la corriente de la zanja no deja pasar: todo va del lado de la salida
        nivel = (800, 600, 400, 200, 0, -200, -400, -600, -800, -500, -100, 300, 500)  # 0x326960; positivo es hacia abajo; 13 y 14, vacio
        self.alto = {(x, z): nivel[int(c, 16)] for z, fila in enumerate(datos["altura"]) for x, c in enumerate(fila) if c not in ".DE"}
        self.lejos = self.camino(self.salida, True)
        self.zona, self.grupo = {}, {}  # los cuartos cerrados quedan en zonas chicas
        for c in self.lejos:
            if c in self.pared or c in self.zona:
                continue
            grupo, cola = {c}, [c]
            for x, z in cola:
                for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                    if n in self.lejos and n not in self.pared and n not in grupo:
                        grupo.add(n)
                        cola.append(n)
            self.zona.update((g, len(grupo)) for g in grupo)
            self.grupo.update((g, c) for g in grupo)

    def libre(self, x, z, r=0):
        return all(0 <= j < len(self.suelo) and 0 <= i < len(self.suelo[j]) and self.suelo[j][i] == "#"
                   for i in range(x - r, x + r + 1) for j in range(z - r, z + r + 1))

    def camino(self, punto, llegada=False):
        """Costo desde `punto` (o hasta el, si es la llegada): se baja un desnivel, pero no se sube."""
        cx, cz = int(punto[0] // 200), int(punto[1] // 200)
        pisa = lambda x, z: (x, z) in self.alto
        origen = min(((x, z) for x in range(cx - 4, cx + 5) for z in range(cz - 4, cz + 5) if pisa(x, z)), key=lambda c: (c[0] - cx) ** 2 + (c[1] - cz) ** 2)
        d, cola = {origen: 0}, [(0, origen)]
        while cola:
            lleva, (x, z) = heappop(cola)
            if lleva > d[x, z]:
                continue
            for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if not pisa(*n):
                    continue
                abajo, arriba = (n, (x, z)) if llegada else ((x, z), n)
                if self.alto[abajo] - self.alto[arriba] > (450 if self.alto[abajo] == 400 else 250):  # la zanja de 400 solo tiene 200 de verdad
                    continue
                nuevo = lleva + (150 if n in self.pared else 1) + (9000 if n in self.zanja else 300 if self.alto[n] >= 400 else 20 if self.alto[n] > 0 else 0)
                if nuevo < d.get(n, 1 << 30):
                    d[n] = nuevo
                    heappush(cola, (nuevo, n))
        return d

    def celdas(self, r):
        return [c for c in self.zona if self.libre(*c, r)]


def principal(piso, c):
    """Fuera de los cuartos cerrados: en una zona grande o en la del inicio original."""
    return piso.zona[c] >= 400 or piso.grupo[c] == piso.grupo[min(piso.zona, key=lambda q: lejania(centro(q), piso.inicio))]


centro = lambda c: (c[0] * 200.0 + 100, c[1] * 200.0 + 100)
lejania = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])


def arranque(piso):
    """Lugar del jugador y hacia donde mira: con sitio al frente para las tres cajas (440 adelante, 280 a los lados)."""
    mejor = None
    sirve = {c for c in piso.celdas(1) if principal(piso, c)}
    pasos = lambda c: piso.lejos[c] % 150  # sin lo que cuestan las puertas
    tope = max(110, min(180, max(pasos(c) for c in piso.zona)))
    for c in sirve:
        p = centro(c)
        if not tope * 0.6 <= pasos(c) <= tope or piso.lejos[c] >= 9000:
            continue
        for k in range(0, 8, 2):
            s, co = round(math.sin(k * math.pi / 4)), round(math.cos(k * math.pi / 4))
            puntos = [(p[0] + s * a + co * l, p[1] + co * a - s * l) for l in (-280, 0, 280) for a in (200, 420, 620)]
            if all(piso.libre(int(x // 200), int(z // 200), 0) for x, z in puntos):
                nota = lejania(p, piso.inicio) + 200 * k / 8
                if mejor is None or nota < mejor[0]:
                    mejor = nota, p, k
    exigir(mejor, "sin lugar para empezar")
    return mejor[1], mejor[2]


def generar(piso, original, castillo, bloque, area, semilla, nombres):
    b = Batalla(original)
    azar = random.Random(semilla)
    filas, tipos = b.unidades.filas, b.tipos.filas
    total = len(filas)
    jugador = total - 4  # la primera de las 4 filas del jugador

    es_oficial = lambda i: 20 <= definiciones(b.tipo(i))[0] <= 210
    es_tropa = lambda i: definiciones(b.tipo(i))[0] >= 300 and definiciones(b.tipo(i))[0] not in BASES

    enemigos = [i for i, u in enumerate(filas) if i < jugador and u[1] == 1 and u[19] != 3 and en_area(posicion(u), area)]
    oficiales_piso = [i for i in enemigos if es_oficial(i)]
    tropas = [i for i in enemigos if es_tropa(i)]

    # El jugador, los guardianes y los objetos van sobre suelo medido; el guardian, a un paso de la puerta de salida.
    archivo = lambda p: (round((p[0] - ORIGEN[0]) / 40 + area[0]), round((p[1] - ORIGEN[1]) / 40 + area[1]))
    inicio, mira = arranque(piso)
    desde = piso.camino(inicio)
    exigir(min(d for c, d in desde.items() if lejania(centro(c), piso.salida) < 400) > 40, "la salida queda muy cerca")
    cerca = lambda i: min((d for c, d in piso.lejos.items() if lejania(centro(c), mundo(posicion(filas[i]), area)) < 300), default=999)
    enemigos = [i for i in enemigos if cerca(i) < 999]
    tropas = [i for i in enemigos if es_tropa(i)]
    puestos = [i for i in enemigos if filas[i][16] != 5 and definiciones(b.tipo(i))[0] not in BASES]
    puestos.sort(key=lambda i: (not es_oficial(i), cerca(i)))
    guardian, escoltas = puestos[0], puestos[1:3]
    amplias = [c for r in (2, 1) for c in piso.celdas(r)]
    lugar = min(amplias, key=lambda c: abs(piso.lejos[c] - 6) + (0 if piso.libre(*c, 2) else 3))
    sitios = [lugar]
    while len(sitios) < 3:
        sitios.append(min((c for c in amplias if all(lejania(centro(c), centro(q)) >= 400 for q in sitios)), key=lambda c: abs(piso.lejos[c] - piso.lejos[lugar]) + lejania(centro(c), centro(lugar)) / 200))
    puesto = dict(zip([guardian, *escoltas], sitios))

    # lugares (12): suelo despejado, lejos del inicio, de la salida y del guardian
    lugares = []
    for aparte in (3000, 2000, 1400, 900):
        for r in (2, 1):
            celdas = sorted(piso.celdas(r))
            azar.shuffle(celdas)
            for c in celdas:
                p = centro(c)
                if len(lugares) < 12 and (piso.zona[c] >= 400 or piso.grupo[c] == piso.grupo[lugar]) and 10 <= desde.get(c, 0) < 9000 and piso.lejos[c] >= 5 and lejania(p, centro(lugar)) > 700 and all(lejania(p, q) > aparte for q in lugares):
                    lugares.append(p)
    exigir(len(lugares) == 12, "faltan lugares para objetos")
    salida = piso.salida

    libres = [t for t in range(len(tipos) - 4)
              if t not in JEFES and t not in {filas[i][0] for i in enemigos if es_tropa(i) or definiciones(b.tipo(i))[0] in BASES}]
    capitanes = azar.sample(nombres, min(len(nombres), len(enemigos) + 8))

    def nuevo(datos):
        t = libres.pop()
        tipos[t] = datos
        return t

    clases_tropa = sorted({filas[i][0] for i in tropas} - JEFES)
    pesos = [sum(1 for i in tropas if filas[i][0] == c) for c in clases_tropa]
    ascendidos = azar.sample([i for i in tropas if i not in puesto], min(CAPITANES, len([i for i in tropas if i not in puesto])))

    for i in enemigos:
        u = bytearray(filas[i])
        if u[16] != 5:
            if u[16] == 1:
                u[16], u[17] = 0, 99
            pack_into("<H", u, 14, jugador)
            if unpack_from("<H", u, 10)[0] not in enemigos:
                pack_into("<H", u, 10, guardian)
            u[12] = ATACA if azar.random() < 0.7 else ESPERA
        if i in tropas and clases_tropa:
            u[0] = azar.choices(clases_tropa, pesos)[0]
        if i == guardian:
            u[0] = nuevo(pack("<HHH", 360, capitanes.pop(), 451) + bytes((5, 4, 1, 0, 0x17, 0x41)))
        elif i in ascendidos or (i not in tropas and u[16] != 5):
            u[0] = nuevo(pack("<HHH", 300, capitanes.pop(), 450) + bytes((3, 4, 1, 0, 0x17, 0x37)))
        if i in puesto or i in ascendidos or (i not in tropas and u[16] != 5):
            pack_into("<H", u, 10, i)  # su propio comandante: si cae el suyo, huyen, y eso cuenta como vencidos (0x1997F0)
        if i in puesto:
            u[12] = ESPERA
            pack_into("<HH", u, 2, *archivo(centro(puesto[i])))
        filas[i] = bytes(u)

    # desactivar: aliados (bando 0) y unidades fuera del piso
    for i in range(jugador):
        if i not in enemigos:
            u = filas[i]
            filas[i] = u[:19] + bytes((INACTIVA,))

    # filas del jugador: las cuatro activas, todas en el inicio (0x18C200 las compacta al final;
    # si quedan en estado 3 la batalla pierde al jugador y cae)
    for j in range(4):
        u = bytearray(filas[jugador + j])
        pack_into("<HH", u, 2, *archivo(inicio))
        u[6] = mira
        u[19] = 0
        filas[jugador + j] = bytes(u)

    # eventos: inertes + derrota al morir el jugador
    eventos = b.eventos[:]
    for i, e in enumerate(eventos):
        if i and e.clase != 8:
            b.eventos[i] = e.sustituir(6, [nodo(6, i, 1)], [])
    derrota = max(i for i, e in enumerate(eventos) if i and any(a[0] == 41 and parametros(a)[0] in (2, 3) for a in e.acciones))
    b.eventos[derrota] = eventos[derrota].sustituir(8, [nodo(17, total, 2, 1)], [nodo(41, 3)])  # igual que castle.py
    for e in b.eventos:
        e.arbol()

    exigir(not any(filas[i][0] in JEFES for i in enemigos), "un tipo de los jefes esta en uso")
    datos = b.escribir()
    exigir(len(datos) == len(original) and datos[:24] == original[:24], "cambio el tamano o las secciones")
    return datos, guardian, (*inicio, mira * math.pi / 4), salida, lugares


def main():
    nombres = oficiales()
    medidos = {k: Piso(v) for k, v in json.loads(Path(__file__).with_name("pisos.json").read_text()).items()}
    pisos = []
    for castillo, (entradas, npisos) in CASTILLOS.items():
        for bloque in range(npisos):
            area = AREAS[castillo][bloque]
            for v in range(VARIANTES):
                entrada = entradas[v % len(entradas)]
                original = (ORIGINALES / ("idx_%04d.bin" % (452 + entrada))).read_bytes()
                datos, guardian, inicio, salida, lugares = generar(medidos[f"{castillo}.{bloque}"], original, castillo, bloque, area, castillo * 1000 + bloque * 100 + v, nombres)
                pisos.append((castillo, bloque, entrada, guardian, inicio, salida, area, lugares, datos))

    offset = 8 + len(pisos) * 164
    registros = []
    blob = bytearray()
    for castillo, bloque, entrada, guardian, inicio, salida, area, lugares, datos in pisos:
        size = (len(datos) + 2047) // 2048 * 2048
        (sx, sz, mira), (ex, ez) = inicio, salida
        record = pack("<II4H5f24f2f4H4H8B",
                      offset, len(datos), entrada, bloque, castillo, guardian,
                      sx, sz, mira, ex, ez,
                      *[v for p in lugares for v in p],
                      ORIGEN[0], ORIGEN[1],
                      *area, *BARRILES, *ARCONES, *SPARE)
        registros.append(record)
        blob += datos + b"\x00" * (size - len(datos))
        offset += size

    salida_path = sys.argv[1] if len(sys.argv) > 1 else "torre.bin"
    Path(salida_path).write_bytes(pack("<4sI", b"TRRE", len(registros)) + b"".join(registros) + bytes(blob))

    print(len(registros), "batallas:", len(registros) // VARIANTES, "pisos x", VARIANTES, "variantes;", len(nombres), "oficiales")
    for castillo, bloque, entrada, guardian, inicio, salida, area, lugares, datos in pisos[::VARIANTES]:
        print("c%d.%d ent%d gua%d ini%s sal%s area%s" % (castillo, bloque, entrada, guardian,
              tuple(round(x, 1) for x in inicio), tuple(round(x) for x in salida), area))


if __name__ == "__main__":
    main()
