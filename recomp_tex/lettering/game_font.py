"""Letra general del juego (hoja de 256x256, casillas de 16x20) redibujada a 4x con una fuente vectorial parecida.
Cada letra ocupa el mismo rectangulo que la original, para no mover ningun texto.
python game_font.py medir | python game_font.py <salida.png> [fuente] [peso]"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter
R = Path(__file__).resolve().parents[2]
CLAVE = 'cb7a820f292fd4c8'
S, Q = 4, 4   # escala final y sobremuestreo
FILAS = [" !\"#$%&'()*+,-./", '0123456789:;<=>?', '@ABCDEFGHIJKLMNO', 'PQRSTUVWXYZ[®]^_', ' abcdefghijklmno', 'pqrstuvwxyz{|}~ ', 'ÄÖÜäöüßÇÉçàâèéêë', 'îïôûùœ°ÀÂŒÈÊËÎÏÔ', 'ÙÛÌìÒòÑñÁáÍíÓóÚú', '¿¡              ']
org = np.asarray(Image.open(R / f'recomp_tex/dump/{CLAVE}.png').convert('RGBA')).astype(float)
tinta = np.clip((org[..., 0] - 20) / 172, 0, 1) * (org[..., 3] > 0)
F = 'C:/Windows/Fonts/'


def fuente(nombre, peso=None, alto=320):
    f = ImageFont.truetype(F + nombre, alto)
    if peso: f.set_variation_by_axes(list(peso))
    return f


def orilla(p, d=0):  # perfil de cobertura -> limites con fraccion; un resto de la casilla vecina, pegado al borde y suelto, no cuenta
    p = p.copy(); n = len(p); i = np.where(p > .2)[0]
    if len(i) > 1 and i[-1] == n - 1:
        k = n - 1
        while k > 0 and p[k - 1] > .2: k -= 1
        if k > i[0] and n - k <= 2: p[k:] = 0
    i = np.where(p > .2)[0]
    if not len(i): return None
    a, b = i[0], i[-1]
    return a + 1 - min(1, p[a]), b + min(1, p[b])


def letra(f, ch, caja, alto_max=None):
    x0, x1, y0, y1 = caja
    g = Image.new('L', (900, 900)); ImageDraw.Draw(g).text((250, 200), ch, font=f, fill=255)
    b = g.getbbox(); g = g.crop(b)
    k = S * Q
    w, h = max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k))
    return g.resize((w, h), Image.LANCZOS), round(x0 * k), round(y0 * k)


SIGNOS = '[]{}()^~@®<>*#¿¡'
ARIAL = '+=J/'


def cobertura(f):
    signos, arial = fuente('bahnschrift.ttf', (400, 100)), fuente('arial.ttf')
    k = S * Q
    lienzo = Image.new('L', (256 * k, 256 * k))
    for r, fila in enumerate(FILAS):
        for c, ch in enumerate(fila):
            if ch == ' ': continue
            # el trazo puede empezar una columna antes de su casilla ('/', '{')
            ix, iy = (1 if ch in 'j{/p@' and c else 0), (1 if r in (5, 6, 7, 8) and ch not in 'pqrsuvwxyzŒœ' else 0)
            m = tinta[r * 20 - iy:r * 20 + 20, c * 16 - ix:c * 16 + 16]
            cx = orilla(m.max(0))
            if not cx: continue
            cy = orilla(m[:, int(cx[0]):int(np.ceil(cx[1]))].max(1))
            g, x, y = letra(signos if ch in SIGNOS else arial if ch in ARIAL else f, ch, (cx[0] - ix, cx[1] - ix, cy[0] - iy, cy[1] - iy))
            lienzo.paste(ImageChops.lighter(g, lienzo.crop((c * 16 * k + x, r * 20 * k + y, c * 16 * k + x + g.width, r * 20 * k + y + g.height))), (c * 16 * k + x, r * 20 * k + y))
    return lienzo


def hoja(cob):
    n = 256 * S
    c = np.asarray(cob.resize((n, n), Image.BOX)).astype(float) / 255
    # halo oscuro de la original: alfa 84 pegado a la letra y se apaga en un pixel y medio
    img = Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * (S // 2) + 1)).filter(ImageFilter.GaussianBlur(S * .55))
    halo = np.clip(np.asarray(img).astype(float) / 255 * 1.05, 0, 1) * 92
    a = halo + (255 - halo) * c
    v = 20 + 172 * c
    return Image.fromarray(np.dstack([v, v, v, a]).round().astype(np.uint8), 'RGBA')


def instalar():
    sys.path.insert(0, str(R / 'recomp_tex'))
    T = R / 'static-recomp/texturas'
    hoja(cobertura(fuente('YuGothB.ttc'))).save(T / f'{CLAVE}.png', optimize=True)
    for n in ('textures_index.tsv', 'textures_index_xbox.tsv'):
        t = (T / n).read_bytes().decode()
        if CLAVE not in t: (T / n).write_bytes((t.rstrip('\n') + f'\n{CLAVE}\t256\t256\t0\t0\t{CLAVE}.png\n').encode())


if __name__ == '__main__':
    if sys.argv[1] == 'instalar': instalar()
    elif sys.argv[1] == 'medir':
        for n, p in [('bahnschrift.ttf', (w, d)) for w in (300, 400, 500) for d in (100, 87)] + [(x, None) for x in ('arial.ttf', 'segoeui.ttf', 'trebuc.ttf', 'tahoma.ttf', 'verdana.ttf', 'calibri.ttf', 'ARIALN.TTF', 'YuGothB.ttc', 'YuGothM.ttc')]:
            try: c = np.asarray(cobertura(fuente(n, p)).resize((256, 256), Image.BOX)) / 255
            except Exception as e: print(n, p, e); continue
            print(f'{n} {p} error {np.sqrt(((c - tinta) ** 2)[tinta + c > 0].mean()):.4f} tinta {c.sum() / tinta.sum():.3f}')
    else:
        p = tuple(map(float, sys.argv[3].split(','))) if len(sys.argv) > 3 else None
        hoja(cobertura(fuente(sys.argv[2] if len(sys.argv) > 2 else 'YuGothB.ttc', p))).save(sys.argv[1])
