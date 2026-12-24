"""Pruebas sin arrancar el juego: C:/Python39/python.exe -B tests.py."""
from struct import pack_into

from battle import BASE, ORIGINALES, Batalla, nodo, posicion
from generate import CAPITAN_MINIMO, generar, solo_eventos
from verify import verificar


def main():
    for indice, pisos in [(452, 1), (501, 1), (541, 1), (561, 6), (591, 5), (596, 5)]:
        ruta = ORIGINALES / f"idx_{indice:04d}.bin"
        original = ruta.read_bytes()
        batalla = Batalla(original)
        for evento in batalla.eventos:
            evento.arbol()
        assert batalla.escribir() == original, ruta.name
        print(f"{ruta.name}: {pisos} piso(s), {len(original)} bytes idénticos")

    original = BASE.read_bytes()
    datos = generar(original, 42)
    assert datos == generar(original, 42) and datos != generar(original, 43)
    for semilla in range(200):
        verificar(generar(original, semilla), original)
    print("200 semillas verificadas; repetibilidad confirmada.")

    parche = solo_eventos(original)
    assert len(parche) == len(original)
    assert sum(a != b for a, b in zip(original, parche)) == 4
    batalla = Batalla(parche)
    assert CAPITAN_MINIMO in batalla.piso(1)
    assert batalla.unidades.filas[CAPITAN_MINIMO][1] == 1
    assert posicion(batalla.unidades.filas[CAPITAN_MINIMO]) == (175, 125)
    assert nodo(17, CAPITAN_MINIMO, 2, 1) in batalla.eventos[8].condiciones
    assert batalla.eventos[8].acciones == [nodo(41, 6)]
    print("solo_eventos.bin: C17 en EV8; 4 bytes modificados.")

    sin_offset = bytearray(datos)
    pack_into("<I", sin_offset, 8, len(datos) + 1)
    fuera_de_rango = Batalla(datos)
    fuera_de_rango.eventos[8].condiciones[0] = nodo(17, 193, 2, 1)
    inalcanzable = Batalla(datos)
    inalcanzable.eventos[8].condiciones[0] = nodo(6, 8, 1)
    for corrupto in (bytes(sin_offset), fuera_de_rango.escribir(), inalcanzable.escribir()):
        try:
            verificar(corrupto, original)
        except ValueError:
            continue
        raise AssertionError("El verificador aceptó una batalla inválida")
    print("Se rechazaron un offset inválido, una referencia fuera de rango y una salida inalcanzable.")


if __name__ == "__main__":
    main()
