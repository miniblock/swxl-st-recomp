"""Writes resources/hd-map.tsv: where each enhanced texture lies on the discs. Positions and check values only, no picture data.
Usage: python hd_map.py   (needs recomp_tex/notas16/{mapa.json,salida} from localizar.py and rehacer.py)
Columns: key, width, height, scale, disc, offset, palette, offset of the palette's picture, source x y w h, place x y, start of the SHA-1 of the piece"""
import json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; R = HERE.parents[2]; N = R/'recomp_tex/notas16'; m = json.loads((N/'mapa.json').read_text()); out = []; seen = {}
for l in (R/'static-recomp/texturas/textures_index.tsv').read_text().splitlines():
    if not l or l[0] == '#': continue
    k, w, h = l.split('\t')[:3]; e = m.get(k)
    if not e or not e['piezas']: print('sin origen', k); continue
    (p,) = e['piezas']; (sx, sy, sw, sh), (dx, dy) = p['src'], p['dst']; s = Image.open(R/f'static-recomp/texturas/{k}.png').width//int(w)
    a = np.array(Image.open(N/f'salida/{k}.png').convert('RGBA'))[dy:dy+sh, dx:dx+sw]; assert a.shape[:2] == (sh, sw)
    row = [p.get('iso', e['iso']).lower(), f"{p['offset_tim2']:x}", p['paleta'], f"{p.get('paleta_de', p['offset_tim2']):x}", sx, sy, sw, sh]
    out.append('\t'.join(map(str, [k, w, h, s, *row, dx, dy, hashlib.sha1(a.tobytes()).hexdigest()[:12]]))); seen[tuple(row)] = (sw+2*min(16, sw, sh))*(sh+2*min(16, sw, sh))
(HERE/'resources/hd-map.tsv').write_bytes(('\n'.join(out)+'\n').encode()); print(len(out), 'texturas', len(seen), 'imagenes', round(sum(seen.values())/1e6, 2), 'Mpx con borde')
