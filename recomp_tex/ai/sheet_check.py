"""Hojas antes/despues (vecino x escala | resultado) de una muestra de ~40 texturas IA -> ai/_hojas/verif_N.png"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent; RT = HERE.parent
TEX = Path(sys.argv[1]) if len(sys.argv) > 1 else RT.parents[1] / 'static-recomp' / 'texturas'
res = json.loads((HERE / 'resultado.json').read_text())
ks = sorted(k for k, v in res.items() if 'escala' in v)
rng = np.random.default_rng(7)
pick = sorted(rng.choice(ks, 40, replace=False))
B = 260
def flat(im):
    g = np.indices((im.height, im.width)).sum(0) // 8 % 2
    bg = Image.fromarray(np.where(g[..., None] == 0, 60, 90).astype(np.uint8).repeat(3, 2)).convert('RGBA'); bg.alpha_composite(im); return bg.convert('RGB')
for p in range(0, 40, 10):
    sh = Image.new('RGB', (5 * (2 * B + 16), 2 * (B + 20)), (30, 30, 30)); d = ImageDraw.Draw(sh)
    for n, k in enumerate(pick[p:p + 10]):
        a = Image.open(RT / 'dump' / f'{k}.png').convert('RGBA'); b = Image.open(TEX / f'{k}.png').convert('RGBA')
        # recorte de detalle: ventana de 64 px del original con mas contraste, para ver el escalado de cerca
        w = min(64, a.width); h = min(64, a.height)
        g = np.asarray(a.convert('L'), float); best = (0, 0, -1)
        for y in range(0, a.height - h + 1, 16):
            for x in range(0, a.width - w + 1, 16):
                s = g[y:y + h, x:x + w].std()
                if s > best[2]: best = (x, y, s)
        x0, y0, _ = best; s = b.width // a.width
        A = a.crop((x0, y0, x0 + w, y0 + h)).resize((B // 2 * w // 64 * 2, B // 2 * h // 64 * 2), Image.NEAREST)
        Bc = b.crop((x0 * s, y0 * s, (x0 + w) * s, (y0 + h) * s)).resize(A.size, Image.LANCZOS)
        x, y = (n % 5) * (2 * B + 16), (n // 5) * (B + 20)
        d.text((x, y), f"{k} {a.width}x{a.height} {res[k]['accion']} x{s}", fill=(255, 255, 0))
        sh.paste(flat(A), (x, y + 14)); sh.paste(flat(Bc), (x + B + 4, y + 14))
    sh.save(HERE / '_hojas' / f'verif_{p // 10}.png')
print(len(pick))
