"""Hojas de contacto de los volcados rechazados (para clasificar a ojo). -> ai/_hojas/rech_NN.png"""
import csv, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent; RT = HERE.parent
rep = list(csv.DictReader(open(RT / 'match_report.tsv'), delimiter='\t'))
reu = json.loads((HERE / 'reuse.json').read_text())
rej = sorted([r for r in rep if r['estado'] != 'ok'], key=lambda r: (int(r['w']) * 10000 + int(r['h']), r['key']))
B, C, R = 120, 14, 9
(HERE / '_hojas').mkdir(exist_ok=True)
def flat(im):
    g = np.indices((im.height, im.width)).sum(0) // 4 % 2
    bg = Image.fromarray(np.where(g[..., None] == 0, 60, 90).astype(np.uint8).repeat(3, 2)).convert('RGBA'); bg.alpha_composite(im); return bg.convert('RGB')
lst = []
for p in range(0, len(rej), C * R):
    sh = Image.new('RGB', (C * (B + 4), R * (B + 22)), (30, 30, 30)); d = ImageDraw.Draw(sh)
    for n, r in enumerate(rej[p:p + C * R]):
        x, y = (n % C) * (B + 4), (n // C) * (B + 22)
        im = Image.open(RT / 'dump' / f"{r['key']}.png").convert('RGBA')
        k = min(B / im.width, B / im.height); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS if k < 1 else Image.NEAREST)
        sh.paste(flat(im), (x, y + 20))
        c = reu.get(r['key'], {}).get('cob', 0)
        d.text((x, y), f"{len(lst)+n} {r['key'][:6]} {r['w']}x{r['h']}", fill=(255, 255, 0))
        d.text((x, y + 9), f"{r['estado'][:10]} c{c:.2f}", fill=(0, 255, 255) if c >= .98 else (200, 200, 200))
    lst += rej[p:p + C * R]
    sh.save(HERE / '_hojas' / f'rech_{p // (C * R):02d}.png')
(HERE / '_hojas' / 'orden.txt').write_text('\n'.join(r['key'] for r in lst))
print(len(lst))
