"""Formato LDAT_NA_BNS de las batallas XL: offsets relativos y datos en disco."""
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack_from

ORIGINALES = Path("C:/sw-port/unpacked/ps2_sw_xl/LDAT_NA_BNS")
BASE = ORIGINALES / "idx_0596.bin"
# Rectángulos en coordenadas del archivo: (x inicial, z inicial, ancho, largo).
# Provienen del registro de escenario e144, no del archivo de batalla.
RECTANGULOS = ((50, 50, 500, 500), (600, 50, 500, 250), (50, 600, 250, 500),
               (350, 600, 500, 500), (900, 850, 250, 250))
INACTIVA = 3  # El cargador de castillo 0x18BB10 omite este valor en cada piso.


def exigir(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def u32(datos, offset=0):
    exigir(len(datos) >= offset + 4, "Entero u32 truncado")
    return unpack_from("<I", datos, offset)[0]


@dataclass
class Tabla:
    registros: list
    hueco: bytes

    @classmethod
    def leer(cls, datos):
        cantidad = u32(datos)
        fin_cabecera = 4 + 4 * cantidad
        exigir(fin_cabecera <= len(datos), "Tabla de offsets truncada")
        offsets = list(unpack_from(f"<{cantidad}I", datos, 4)) + [len(datos)]
        exigir(offsets[0] >= fin_cabecera, "Offset invade la cabecera")
        exigir(all(a <= b for a, b in zip(offsets, offsets[1:])),
                "Offsets desordenados o fuera de la sección")
        return cls([datos[a:b] for a, b in zip(offsets, offsets[1:])],
                   datos[fin_cabecera:offsets[0]])

    def escribir(self):
        cantidad = len(self.registros)
        inicio = 4 + 4 * cantidad + len(self.hueco)
        offsets = []
        for registro in self.registros:
            offsets.append(inicio)
            inicio += len(registro)
        return pack(f"<{cantidad + 1}I", cantidad, *offsets) + self.hueco + b"".join(self.registros)


@dataclass
class Registros:
    filas: list
    cola: bytes
    ancho: int

    @classmethod
    def leer(cls, datos, ancho):
        cantidad = u32(datos)
        fin = 4 + cantidad * ancho
        exigir(fin <= len(datos), "Registros fijos truncados")
        return cls([datos[i:i + ancho] for i in range(4, fin, ancho)], datos[fin:], ancho)

    def escribir(self):
        exigir(all(len(fila) == self.ancho for fila in self.filas), "Ancho de registro incorrecto")
        return pack("<I", len(self.filas)) + b"".join(self.filas) + self.cola


def nodo(tipo, *args):
    return pack("<8H", tipo, *args, *([0] * (7 - len(args))))


def parametros(nodo):
    return unpack_from("<7H", nodo, 2)


@dataclass
class Evento:
    flags: int
    clase: int
    condiciones: list
    acciones: list
    cola: bytes

    @classmethod
    def leer(cls, datos):
        exigir(len(datos) >= 4, "Cabecera de evento truncada")
        flags, clase, nc, na = datos[:4]
        fin = 4 + 16 * (nc + na)
        exigir(fin <= len(datos), "Nodos de evento truncados")
        nodos = [datos[i:i + 16] for i in range(4, fin, 16)]
        return cls(flags, clase, nodos[:nc], nodos[nc:], datos[fin:])

    def arbol(self):
        def rama(nodos):
            raw = next(nodos)
            cantidad = parametros(raw)[0] if raw[0] in (254, 255) else 0
            return raw, [rama(nodos) for _ in range(cantidad)]

        nodos = iter(self.condiciones)
        try:
            raiz = rama(nodos) if self.condiciones else None
        except StopIteration as error:
            raise ValueError("Árbol de condiciones truncado") from error
        exigir(next(nodos, None) is None, "Nodos de condición fuera del árbol")
        return raiz

    def escribir(self):
        exigir(all(len(n) == 16 for n in self.condiciones + self.acciones),
                "Los nodos de evento deben medir 16 bytes")
        return (bytes((self.flags, self.clase, len(self.condiciones), len(self.acciones)))
                + b"".join(self.condiciones + self.acciones) + self.cola)

    def sustituir(self, clase, condiciones, acciones):
        anterior = self.escribir()
        nuevo = Evento(0, clase, condiciones, acciones, b"")
        fin = len(nuevo.escribir())
        exigir(fin <= len(anterior) - len(self.cola), "Evento nuevo mayor que el original")
        nuevo.cola = anterior[fin:]
        return nuevo


class Batalla:
    def __init__(self, datos):
        self.secciones = Tabla.leer(datos)
        exigir(len(self.secciones.registros) == 5, "Se esperaban cinco secciones")
        unidades, eventos, mensajes, dialogos, puertas = self.secciones.registros
        self.tablas_unidad = Tabla.leer(unidades)
        exigir(len(self.tablas_unidad.registros) == 2, "Se esperaban unidades y tipos")
        self.unidades, self.tipos = (Registros.leer(datos, ancho) for datos, ancho in
                                    zip(self.tablas_unidad.registros, (20, 12)))
        self.tabla_eventos = Tabla.leer(eventos)
        self.eventos = [Evento.leer(datos) for datos in self.tabla_eventos.registros]
        self.mensajes = Tabla.leer(mensajes)
        self.dialogos = Tabla.leer(dialogos)
        self.puertas = Registros.leer(puertas, 6)

    def escribir(self):
        self.tablas_unidad.registros = [self.unidades.escribir(), self.tipos.escribir()]
        self.tabla_eventos.registros = [evento.escribir() for evento in self.eventos]
        self.secciones.registros = [self.tablas_unidad.escribir(), self.tabla_eventos.escribir(),
                                    self.mensajes.escribir(), self.dialogos.escribir(),
                                    self.puertas.escribir()]
        return self.secciones.escribir()

    def piso(self, numero):
        x0, z0, ancho, largo = RECTANGULOS[numero - 1]
        return [i for i, unidad in enumerate(self.unidades.filas)
                if x0 <= posicion(unidad)[0] < x0 + ancho
                and z0 <= posicion(unidad)[1] < z0 + largo]

    def tipo(self, indice):
        return self.tipos.filas[self.unidades.filas[indice][0]]


def posicion(unidad):
    return unpack_from("<2H", unidad, 2)


def definiciones(tipo):
    return unpack_from("<2H", tipo, 2)
