"""Atlas del HUD con botones de Xbox Series o de PS5 en lugar de los de PS2.

El atlas (512x256) se dibuja con una paleta distinta por color de texto; el runtime distingue cada paleta con su propia clave, asi que se
genera un PNG 4x por variante. Fuera de las casillas de botones cada PNG queda igual que la textura mejorada (o la original ampliada).

Las caras salen de las hojas del usuario (recomp_tex/buttons/xbox_series.jpg y ps5.jpg), recortadas con fondo transparente sin halo.
Los gatillos (LB/LT/RB/RT) siguen saliendo de gatillos_gemini.jpg (solo xbox); en ps5 se conserva la distribucion de PS2.

uso: python button_icons.py <carpeta de salida> [xbox|ps5]   (escribe <clave>.png + textures_index.tsv, y los indices combinados)
"""
import sys
from pathlib import Path
import numpy as np
from buttons.effect3d import en_gris, gris_original, volumen
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DUMP = HERE / 'dump'
HD = HERE / 'lettering' / 'hud4'  # hoja a 4x (lettering/hud_sheet.py)
GATILLOS = HERE / 'buttons' / 'gatillos_gemini.jpg'
BASE = '72a069182ce3bb2e'  # la variante en grises: de ella sale el paso gris -> color de cada paleta
S = 4                      # escala de los PNG
C = 20 * S                 # lado de una casilla


def escribir(p, texto):
    with open(p, 'w', newline='\n') as f:
        f.write(texto)

# casilla: (x, y en el atlas de PS2, paleta con la que el juego dibuja ese boton)
# xbox: circulo->B, cruz->A, triangulo->Y, cuadrado->X
# ps5:  igual que PS2 (circulo, cruz, triangulo, cuadrado)
CARAS = {'xbox': {
    'B': (0, 128, '98916c280694c905', 'xbox_series.jpg', 'magenta', (453, 747, 53, 346)),
    'A': (20, 128, '8e256a1a14429967', 'xbox_series.jpg', 'magenta', (53, 347, 53, 346)),
    'Y': (40, 128, '1d5f2b6cc11945e4', 'xbox_series.jpg', 'magenta', (1253, 1547, 53, 346)),
    'X': (60, 128, 'f47d22bafe0262f2', 'xbox_series.jpg', 'magenta', (853, 1147, 53, 346)),
}, 'ps5': {
    'circulo': (0, 128, '98916c280694c905', 'ps5.jpg', 'green', (464, 736, 64, 335)),
    'cruz': (20, 128, '8e256a1a14429967', 'ps5.jpg', 'green', (64, 336, 64, 335)),
    'triangulo': (40, 128, '1d5f2b6cc11945e4', 'ps5.jpg', 'green', (1264, 1536, 64, 335)),
    'cuadrado': (60, 128, 'f47d22bafe0262f2', 'ps5.jpg', 'green', (864, 1136, 64, 335)),
}}
# casillas L1 L2 R1 R2. Como en el juego de Xbox (PS2_PAD_XBOX=1): L1/R1 en los gatillos, L2/R2 en LB/RB
HOMBROS = {'LT': (80, 128), 'LB': (100, 128), 'RT': (0, 148), 'RB': (20, 148)}


def lab(a):
    return (a[:, 1:] == a[:, :-1]).all(2)


def variantes():
    base = np.asarray(Image.open(DUMP / f'{BASE}.png').convert('RGBA'))
    for line in (DUMP / 'textures_index.tsv').read_text().splitlines()[1:]:
        k, w, h = line.split('\t')[:3]
        if (w, h) == ('512', '256'):
            a = np.asarray(Image.open(DUMP / f'{k}.png').convert('RGBA'))
            if (lab(a) == lab(base)).mean() > .75:
                yield k, a


def caras(console):
    """Las 4 caras recortadas de la hoja: {nombre: (x, y, paleta, cel_color, cel_gris)}."""
    out = {}
    hojas = {}
    for nombre, (x, y, paleta, archivo, bg, caja) in CARAS[console].items():
        if archivo not in hojas:
            hojas[archivo] = np.asarray(Image.open(HERE / 'buttons' / archivo).convert('RGB')).astype(float)
        x0, x1, y0, y1 = caja
        cara = Image.fromarray(hojas[archivo][y0:y1, x0:x1].astype(np.uint8))
        if console == 'ps5':
            cara = en_gris(cara, gris_original(Image.open(DUMP / f'{paleta}.png').convert('RGBA').crop((x, y, x + 20, y + 20))))
        color = np.asarray(volumen(cara, C))
        lum = np.rint(color[..., :3] @ (0.299, 0.587, 0.114)).astype(np.uint8)
        gris = np.dstack([lum, lum, lum, color[..., 3]])
        out[nombre] = (x, y, paleta, color, gris)
    return out


def gatillos():
    """Los cuatro iconos generados sobre magenta: recortados, en grises y con transparencia."""
    a = np.asarray(Image.open(GATILLOS).convert('RGB')).astype(int)
    fondo = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]  # cuanto magenta tiene
    dentro = (fondo < 60) & (a.max(2) < 250)
    col = np.flatnonzero(dentro.sum(0) > 8)
    cortes = np.split(col, np.flatnonzero(np.diff(col) > 30) + 1)
    assert len(cortes) == 4, f'{len(cortes)} iconos'
    out = {}
    for nombre, xs in zip(('LB', 'LT', 'RB', 'RT'), cortes):
        x0, x1 = xs[0], xs[-1] + 1
        ys = np.flatnonzero(dentro[:, x0:x1].sum(1) > 8)
        y0, y1 = ys[0], ys[-1] + 1
        m = dentro[y0:y1, x0:x1]
        # solo se vacia el magenta unido al borde: los reflejos rosados de dentro quedan como gris
        lleno = np.maximum.accumulate(m, 1) & np.maximum.accumulate(m[:, ::-1], 1)[:, ::-1] & np.maximum.accumulate(m, 0) & np.maximum.accumulate(m[::-1], 0)[::-1]
        g = a[y0:y1, x0:x1, 1].astype(float)  # el verde no lleva magenta
        g = np.clip(np.where(g > 150, g + (g - 150) * .9, g * .85), 0, 255)  # letras blancas y cuerpo oscuro: se leen a 20 px
        im = Image.fromarray(np.dstack([g, g, g, lleno * 255]).astype(np.uint8), 'RGBA')
        z = (C - 1) / 430  # LB mide unos 430 px de ancho: la misma escala para los cuatro
        im = im.resize((min(C, round(im.width * z)), min(C, round(im.height * z * 1.12))), Image.LANCZOS)
        cel = Image.new('RGBA', (C, C))
        cel.paste(im, ((C - im.width) // 2, C - 2 - im.height))
        out[nombre] = cel
    return out


def menu_y_vista(console):
    """Casillas de 40 x 20 de START (x=0) y BACK/SELECT (x=40): {x: RGBA a 4x}."""
    out = {}
    if console == 'xbox':
        hoja = Image.open(HERE / 'buttons' / 'xbox_series.jpg').convert('RGB')
        iconos = {0: volumen(hoja.crop((1653, 53, 1947, 347)), C), 40: volumen(hoja.crop((1653, 453, 1947, 747)), C)}
    else:
        a = np.asarray(Image.open(HERE / 'buttons' / 'ps5.jpg').convert('RGB')).astype(float)
        iconos = {}
        for x, (y0, y1) in {0: (60, 340), 40: (460, 740)}.items():
            r = a[y0:y1, 1712:1888]
            verde = np.clip((r[..., 1] - np.maximum(r[..., 0], r[..., 2])) / 200, 0, 1)
            rgb = r.copy()
            rgb[..., 1] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]))  # sin halo verde
            im = Image.fromarray(np.dstack([rgb, 255 * (1 - verde)]).astype(np.uint8), 'RGBA')
            iconos[x] = im.resize((round(im.width * C / im.height), C), Image.LANCZOS)
    for x, im in iconos.items():
        cel = Image.new('RGBA', (2 * C, C))
        cel.paste(im, (2 * C - im.width - (0 if im.width == C else C // 8) if x == 0 else (2 * C - im.width) // 2, 0))  # START pegado a su texto, como las caras
        out[x] = np.asarray(cel).astype(float)
    return out


def paso(base, v):
    """Tabla gris (0..255) -> RGBA de la variante, aprendida en la zona de botones."""
    b, w = base[128:168, :120], v[128:168, :120]
    ok = b[..., 3] > 200
    g, col = b[..., 0][ok], w[ok].astype(float)
    niveles = np.unique(g)
    med = np.array([np.median(col[g == n], 0) for n in niveles])
    return np.stack([np.interp(np.arange(256), niveles, med[:, i]) for i in range(4)], 1)


def pintar(dest, im, x, y, tabla):
    a = np.asarray(im).astype(int)
    if tabla is not None:
        color = tabla[np.clip(a[..., 0], 0, 255)]
        a = np.dstack([color[..., :3], color[..., 3] * a[..., 3] / 255])
    dest[y * S:y * S + a.shape[0], x * S:x * S + a.shape[1]] = np.clip(a, 0, 255).astype(np.uint8)


def indices(console):
    """textures_index_<console>.tsv y textures_index_purgatory_<console>.tsv: los indices normales con las claves
    del atlas apuntando a botones_<console>/. Tambien textures_check.tsv (huella del contenido original)."""
    TEX = HERE.parent / 'static-recomp' / 'texturas'
    sub = f'botones_{console}'
    claves = {l.split('\t')[0] for l in (TEX / sub / 'textures_index.tsv').read_text().splitlines() if l and not l.startswith('#')}
    for base in ('textures_index.tsv', 'textures_index_purgatory.tsv'):
        src = TEX / base
        if not src.exists():
            continue
        filas = []
        for l in src.read_text().splitlines():
            if l and not l.startswith('#'):
                c = l.split('\t')
                if c[0] in claves:
                    c[5] = f'{sub}/{c[0]}.png'
                filas.append('\t'.join(c))
            else:
                filas.append(l)
        nombre = base[:-4] + f'_{console}.tsv'
        escribir(TEX / nombre, '\n'.join(filas) + '\n')
        print('indice', nombre)
    # textures_check.tsv: huella del volcado original de cada clave (misma para xbox y ps5)
    lineas = ['# clave\tfilas\thuella']
    for k in sorted(claves):
        a = np.asarray(Image.open(DUMP / f'{k}.png').convert('RGBA'))
        n = min(256, a.shape[0])
        v = np.ascontiguousarray(a[:n]).view('<u4').ravel().astype(np.uint64)
        v = v + np.arange(1, v.size + 1, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        v = (v ^ (v >> np.uint64(32))) * np.uint64(0xBF58476D1CE4E5B9)
        h = int((v ^ (v >> np.uint64(29))).sum(dtype=np.uint64) + np.uint64(v.size))
        lineas.append(f'{k}\t{n}\t{h:016x}')
    escribir(TEX / sub / 'textures_check.tsv', '\n'.join(lineas) + '\n')
    print('check', sub)


def main():
    salida = Path(sys.argv[1])
    console = sys.argv[2] if len(sys.argv) > 2 else 'xbox'
    salida.mkdir(parents=True, exist_ok=True)
    base = np.asarray(Image.open(DUMP / f'{BASE}.png').convert('RGBA'))
    caras_h = caras(console)
    hombros = gatillos() if console == 'xbox' else None
    especiales = menu_y_vista(console)
    lineas = ['# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path']
    for k, v in variantes():
        hd = HD / f'{k}.png'
        im = Image.open(hd).convert('RGBA') if hd.exists() else Image.fromarray(v, 'RGBA').resize((512 * S, 256 * S), Image.NEAREST)
        assert im.size == (512 * S, 256 * S), (k, im.size)
        dest = np.asarray(im).copy()
        tabla = paso(base, v)
        for nombre, (x, y, paleta, color, gris) in caras_h.items():
            propio = paleta == k
            pintar(dest, color if propio else gris, x, y, None if propio else tabla)
        if hombros:
            for n, (x, y) in HOMBROS.items():
                pintar(dest, hombros[n], x, y, tabla)
        # START y BACK: botones de menu y vista de la hoja del usuario, sobre el fondo que esta paleta tiene en su casilla
        for x, cel in especiales.items():
            fondo = v[169, x + 1].astype(float)
            m = cel[..., 3:] / 255
            rgb = cel[..., :3] if fondo[3] < 8 else cel[..., :3] * m + fondo[:3] * (1 - m)
            alfa = cel[..., 3:] + fondo[3] * (1 - m)
            dest[168 * S:188 * S, x * S:(x + 40) * S] = np.clip(np.dstack([rgb, alfa]), 0, 255).astype(np.uint8)
        Image.fromarray(dest, 'RGBA').save(salida / f'{k}.png')
        lineas.append(f'{k}\t512\t256\t0\t0\t{k}.png')
    escribir(salida / 'textures_index.tsv', '\n'.join(lineas) + '\n')
    print(len(lineas) - 1, 'variantes en', salida)
    indices(console)


if __name__ == '__main__':
    main()
