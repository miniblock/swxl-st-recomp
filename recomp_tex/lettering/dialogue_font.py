"""Letra de dialogos (hoja cb7a820f292fd4c8) con Libre Franklin Medium (OFL). Cada letra conserva el tamano de la original y queda
centrada, con los margenes de la fuente, en el ancho que el juego le reserva (tabla de 256 enteros en 0x213880 de SLUS_210.80).
python dialogue_font.py <salida.png>"""
import struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[1] / 'notas17/lib'))
import game_font as lg
from fontTools.ttLib import TTFont
R = Path(__file__).resolve().parents[2]
LF = R / 'recomp_tex/notas17/libres/LF500.ttf'
W = struct.unpack('<256i', (R / 'static-recomp/datos/xl/programa-16x9/SLUS_210.80').read_bytes()[0x213880:0x213880 + 1024])
S, Q = 4, 8; K = S * Q
# Todas las letras apoyan en la misma linea y llevan la misma escala: con la altura medida de cada original, unas quedaban hasta media fila
# mas abajo que otras. Los simbolos de MEDIDOS conservan su sitio original.
BASE, CUERPO = 16.25, 20.5   # en filas de la hoja; mayusculas de 1 a 16.25
BAJA = .89                   # lo que baja de la linea (g, p, y) cabe en la casilla de 20 filas
MEDIDOS = '\u00ae_^~*+<=>-"\'\u00b0'


def cobertura():
    f = ImageFont.truetype(str(LF), 400); otra = lg.fuente('bahnschrift.ttf', (400, 100), 400); hay = TTFont(str(LF)).getBestCmap()
    todo = np.zeros((256 * K, 256 * K), np.uint8); faltan = []
    for r, fila in enumerate(lg.FILAS):
        for c, ch in enumerate(fila):
            if ch == ' ': continue
            ancho = W[32 + r * 16 + c]
            ix, iy = (1 if ch in 'j{/p@' and c else 0), (1 if r in (5, 6, 7, 8) and ch not in 'pqrsuvwxyzOo' else 0)
            m = lg.tinta[r * 20 - iy:r * 20 + 20, c * 16 - ix:c * 16 + 16]
            cx = lg.orilla(m.max(0))
            if not cx or not ancho: continue
            cy = lg.orilla(m[:, int(cx[0]):int(np.ceil(cx[1]))].max(1))
            g = f if ord(ch) in hay else otra
            if g is otra: faltan.append(ch)
            im = Image.new('L', (1100, 1000)); ImageDraw.Draw(im).text((300, 250), ch, font=g, fill=255); b = im.getbbox()
            izq, der = max(b[0] - 300, 1), max(300 + g.getlength(ch) - b[2], 1)
            if ch == 'Œ': cy = (cy[1] - 12.5, cy[1])   # la medida incluye restos de la fila de arriba
            cy = (max(cy[0], iy + .5), min(cy[1], iy + 19.4))   # nada asoma en la casilla de arriba o de abajo
            natural = (b[2] - b[0]) * CUERPO / 400 if ch not in MEDIDOS else (b[2] - b[0]) / (b[3] - b[1]) * (cy[1] - cy[0])   # sin ensanchar mas de un 12 %: engorda el trazo
            w = min(cx[1] - cx[0], ancho - min(1.2, ancho * .2), natural * 1.12 if ch not in '.-_' else 99); libre = ancho - w
            x = libre * min(max(izq / (izq + der), .3), .7)
            if ch in MEDIDOS:
                g_ = np.asarray(im.crop(b).resize((max(1, round(w * K)), max(1, round((cy[1] - cy[0]) * K))), Image.LANCZOS)); y0 = r * 20 - iy + cy[0]
            else:
                linea = 250 + g.getmetrics()[0]; e = CUERPO / 400; partes = []
                sube, baja = max(linea - b[1], 0), max(b[3] - linea, 0); alto = min(sube * e, BASE - .5)
                if sube: partes.append(im.crop((b[0], b[1], b[2], min(linea, b[3]))).resize((max(1, round(w * K)), max(1, round(alto * min(1, (min(linea, b[3]) - b[1]) / sube) * K))), Image.LANCZOS))
                if baja: partes.append(im.crop((b[0], max(linea, b[1]), b[2], b[3])).resize((max(1, round(w * K)), max(1, round(baja * e * BAJA * K))), Image.LANCZOS))
                g_ = np.vstack([np.asarray(p) for p in partes]); y0 = r * 20 + BASE - alto
            X, Y = round((c * 16 + x) * K), round(y0 * K)
            z = todo[Y:Y + g_.shape[0], X:X + g_.shape[1]]; np.maximum(z, g_[:z.shape[0], :z.shape[1]], out=z)
    print('sin glifo en Libre Franklin:', ''.join(faltan) or 'ninguno')
    return Image.fromarray(todo)


def hoja(cob):
    """Como letra_general.hoja, pero casilla a casilla: la sombra de una letra no asoma bajo la de la fila de arriba."""
    n = 256 * S; h, w = 20 * S, 16 * S; sal = np.zeros((n, n, 4), np.uint8); c = np.asarray(cob.resize((n, n), Image.BOX))
    for y in range(0, h * len(lg.FILAS), h):
        for x in range(0, n, w):
            z = c[y:y + h, x:x + w]
            if not z.any(): continue
            m = Image.fromarray(np.pad(z, 16)).filter(ImageFilter.MaxFilter(2 * (S // 2) + 1)).filter(ImageFilter.GaussianBlur(S * .55))
            halo = np.clip(np.asarray(m)[16:-16, 16:-16] / 255 * 1.05, 0, 1) * 92; k = z / 255; a = halo + (255 - halo) * k; v = 20 + 172 * k
            a[[0, -1]] = 0   # el filtro del juego mezcla la fila vecina
            sal[y:y + h, x:x + w] = np.dstack([v, v, v, a]).round().astype(np.uint8)
    return Image.fromarray(sal, 'RGBA')


if __name__ == '__main__':
    hoja(cobertura()).save(sys.argv[1], optimize=True)
