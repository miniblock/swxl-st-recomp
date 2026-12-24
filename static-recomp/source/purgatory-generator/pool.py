"""Junta N batallas de dos pisos sin final en un solo archivo: python pool.py <cantidad> <salida>"""
import sys
from dataclasses import replace
from pathlib import Path

from battle import BASE, Batalla, nodo
from generate import generar
from verify import verificar


def sin_final(datos):
    """Los dos pisos terminan con A41[6] (siguiente piso) y cada salida vale por si sola."""
    b = Batalla(datos)
    primero, ultimo = b.eventos[8], b.eventos[24]
    b.eventos[8] = replace(primero, condiciones=[nodo(255, 1), *primero.condiciones], cola=primero.cola[16:])
    b.eventos[24] = ultimo.sustituir(7, [nodo(255, 1), ultimo.condiciones[-1]], [nodo(41, 6)])
    for evento in b.eventos:
        evento.arbol()  # Un contador de ramas errado hace que el juego lea una acción como condición y se caiga.
    nuevo = b.escribir()
    assert len(nuevo) == len(datos) and nuevo[:24] == datos[:24]
    return nuevo


original = BASE.read_bytes()
salida = []
for semilla in range(int(sys.argv[1])):
    datos = generar(original, semilla)
    verificar(datos, original)
    salida.append(sin_final(datos))
Path(sys.argv[2]).write_bytes(b"".join(salida))
print(len(salida), "batallas,", len(set(salida)), "distintas")
