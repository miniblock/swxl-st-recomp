"""Quita SOMBER EDITION, que el autor del pack HD dibujo en el logo del titulo: esa franja vuelve a la imagen original ampliada.
Correr despues de build_overrides.py (y antes de button_icons.py). Conserva la fecha del PNG y corrige su tamano en los indices."""
import os
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parent; T = R.parent / 'static-recomp/texturas'; K = 'a50b3221eae30128'
p = T / f'{K}.png'; st = p.stat()
o = Image.open(R / 'dump' / f'{K}.png').convert('RGBA'); h = Image.open(p).convert('RGBA'); s = h.width // o.width
z = (178, 193, 428, 226)  # franja del letrero en la textura original
# se amplia con la transparencia multiplicada para no ensuciar los bordes
g = o.convert('RGBa').resize(h.size, Image.BICUBIC).convert('RGBA')
c = tuple(v * s for v in z); h.paste(g.crop(c), c[:2]); h.save(p); os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
for f in T.glob('textures_index*.tsv'):
    L = f.read_bytes().split(b'\n')
    for i, l in enumerate(L):
        d = l.split(b'\t')
        if d[0] == K.encode(): d[4] = str(p.stat().st_size).encode(); L[i] = b'\t'.join(d); print(f.name, L[i])
    f.write_bytes(b'\n'.join(L))
