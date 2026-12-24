"""Hoja de verificacion: volcado | HD reducido, para filas del informe. Uso: sheet_matches.py <estado> <rmse_min> <rmse_max> <salida.png> [n]"""
import csv, sys
import numpy as np
from PIL import Image, ImageDraw
HD = r'C:\sw-port\HD Patches\SLUS-21080\replacements/'
st, lo, hi, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; n = int(sys.argv[5]) if len(sys.argv) > 5 else 24
rows = [r for r in csv.DictReader(open('match_report.tsv', encoding='utf8'), delimiter='\t') if (r['estado'] == st or (st == 'region' and r['region'])) and r['hd_rmse'] and lo <= float(r['hd_rmse']) <= hi]
rows = sorted(rows, key=lambda r: -float(r['hd_rmse']))[:n]
T = 128; sheet = Image.new('RGB', (4 * (2 * T + 8), ((len(rows) + 3) // 4) * (T + 14)), (60, 0, 60))
def fit(im):
    im = im.convert('RGBA'); k = T / max(im.size); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))))
    bg = Image.new('RGBA', im.size, (255, 0, 255, 255)); return Image.alpha_composite(bg, im).convert('RGB')
for i, r in enumerate(rows):
    x, y = (i % 4) * (2 * T + 8), (i // 4) * (T + 14)
    q = Image.open(f"dump/{r['key']}.png"); h = Image.open(HD + r['hd']).convert('RGBA')
    a = np.asarray(h).copy()
    if (a[..., 3] > 140).mean() < 0.05: a[..., 3] = np.minimum(255, a[..., 3].astype(int) * 2)
    sheet.paste(fit(q), (x, y + 14)); sheet.paste(fit(Image.fromarray(a.astype(np.uint8))), (x + T, y + 14))
    ImageDraw.Draw(sheet).text((x, y), f"{r['key'][:6]} {r['w']}x{r['h']} {r['hd_rmse']}", fill=(255, 255, 0))
sheet.save(out); print(len(rows))
