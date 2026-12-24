"""Pausa de Purgatory: "Player Army" y "Purgatory Army" en lugar de "Imagawa Army" y "Hojo Army".
Uso: python army_names.py. Lee los volcados originales de originales/ y escribe en static-recomp/texturas/ los PNG 4x y
textures_index_purgatory.tsv y textures_index_purgatory_xbox.tsv (los indices normales mas estas dos). Correr despues de button_icons.py."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = Path(__file__).resolve().parent
TEX = AQUI.parents[1] / 'static-recomp/texturas'
E = 4
# clave: (texto, ancho del nombre original en la textura, color)
NOMBRES = {'f55f756805698c46': ('Player Army', 138, (158, 180, 232)), '6116c08179e62a1c': ('Purgatory Army', 103, (186, 84, 84))}
FUENTE = ImageFont.truetype('C:/Windows/Fonts/timesbi.ttf', 25 * E)
for clave, (texto, ancho, color) in NOMBRES.items():
    im = Image.open(AQUI / f'originales/{clave}.png').convert('RGBA')
    im = im.resize((im.width * E, im.height * E), Image.LANCZOS)
    im.paste((0, 0, 0, 0), (0, 0, ancho * E, 28 * E))
    letra = Image.new('L', (1400, 40 * E))
    ImageDraw.Draw(letra).text((40, 22 * E), texto, font=FUENTE, fill=255, anchor='ls')
    x0, _, x1, _ = letra.getbbox()
    letra = letra.crop((x0 - 12, 0, x1 + 12, 28 * E))
    if letra.width > ancho * E: letra = letra.resize((ancho * E, letra.height), Image.LANCZOS)
    borde = letra.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(2.5))
    capa = Image.new('RGBA', letra.size, (4, 4, 14, 0)); capa.putalpha(borde)
    capa.paste(Image.new('RGBA', letra.size, color + (255,)), (0, 0), letra)
    capa.putalpha(borde)
    im.paste(capa, ((ancho * E - capa.width) // 2, 0))
    im.save(TEX / f'purgatory_{clave}.png')
for normal, propio in (('textures_index.tsv', 'textures_index_purgatory.tsv'), ('textures_index_xbox.tsv', 'textures_index_purgatory_xbox.tsv')):
    filas = [l for l in (TEX / normal).read_text(encoding='utf-8').splitlines() if l.split('\t')[0] not in NOMBRES]
    for clave in NOMBRES:
        w, h = Image.open(AQUI / f'originales/{clave}.png').size
        filas.append(f'{clave}\t{w}\t{h}\t0\t0\tpurgatory_{clave}.png')
    (TEX / propio).write_bytes(('\n'.join(filas) + '\n').encode())
print('listo')
