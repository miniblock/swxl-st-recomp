"""Letra de Samurai Warriors 1 (hoja 89dbf82831a66193, 256x128, seis filas, blanca y sin sombra) con Libre Franklin (OFL).
Anchos: 256 enteros en 0x1f7020 de SLUS_208.78. python first_game_font.py <salida.png>"""
import struct, sys
import numpy as np
from PIL import Image, ImageFilter
import dialogue_font as lf
lg = lf.lg; org = np.asarray(Image.open(lf.R / 'recomp_tex/dump/89dbf82831a66193.png').convert('RGBA')).astype(float)
lg.tinta = np.pad(org[..., 0] / 253, ((0, 128), (0, 0))); lg.FILAS = lg.FILAS[:6]
lf.W = struct.unpack('<256i', (lf.R / 'static-recomp/datos/sw1/programa-16x9/SLUS_208.78').read_bytes()[0x1f7020:0x1f7020 + 1024])
lf.LF = lf.R / 'recomp_tex/notas17/libres/LF400.ttf'; lf.BASE, lf.CUERPO = 16., 20.8
cob = lf.cobertura()
for ch, n in (('+', 13), ('<', 33), ('>', 33), ('j', 11)):   # en la fuente salen mas gruesas que las demas
    r, k = divmod(ord(ch) - 32, 16); b = (k * 512, r * 640, k * 512 + 512, r * 640 + 640); cob.paste(cob.crop(b).filter(ImageFilter.MinFilter(n)), b)
c = np.array(cob.resize((1024, 1024), Image.BOX))[:512]
for y in range(0, 480, 80): c[[y, y + 79]] = 0   # el filtro del juego mezcla la fila vecina
Image.fromarray(np.dstack([np.full_like(c, 253)] * 3 + [c]), 'RGBA').save(sys.argv[1], optimize=True)
