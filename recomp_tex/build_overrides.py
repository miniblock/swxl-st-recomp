"""Genera static-recomp/texturas/ (PNG <clave>.png + textures_index.tsv) a partir de match.json (match_hd.py).
Formato del runtime (gpu.cpp resolve_tex_override): PNG RGBA 8 bit sin entrelazar, exactamente 1x/2x/4x/8x del tamano original,
alfa 0..255 (255 = opaco PS2 0x80). El indice lleva mtime=0 y tamano=0 para que todos cuenten como "modificados" en cualquier copia.
Escala: la del pack (4x casi siempre) pero tope de PIX_MAX pixeles por textura: el runtime reserva 28 M palabras para overrides y,
si se llenan, vacia la cache y vuelve a decodificar PNG (tirones)."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / 'static-recomp' / 'texturas'
PIX_MAX = 1024 * 1024

m = json.loads((HERE / 'match.json').read_text())
OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob('*.png'): old.unlink()
lines = ['# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path']
for k, e in sorted(m.items()):
    w, h = e['w'], e['h']
    s = min(e['scale'], 8)
    while s > 1 and w * s * h * s > PIX_MAX: s //= 2
    im = Image.open(e['path']).convert('RGBA')
    if im.size != (w * s, h * s): im = im.resize((w * s, h * s), Image.LANCZOS)
    a = np.asarray(im).copy()
    if e.get('alpha_x2'): a[..., 3] = np.minimum(255, a[..., 3].astype(np.uint16) * 2).astype(np.uint8)
    assert a.shape == (h * s, w * s, 4)
    Image.fromarray(a, 'RGBA').save(OUT / f'{k}.png', optimize=False, compress_level=6)
    lines.append(f'{k}\t{w}\t{h}\t0\t0\t{k}.png')
open(OUT / 'textures_index.tsv', 'w', newline='\n').write('\n'.join(lines) + '\n')
print(len(m), 'texturas en', OUT)
