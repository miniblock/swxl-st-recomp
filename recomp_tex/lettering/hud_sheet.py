"""Hoja del HUD (512x256, 29 colores) a 4x: la version 2x del pack HD pasada por UltraMix y reducida; la transparencia va por el mismo camino.
python hud_sheet.py   -> recomp_tex/lettering/hud4/<clave>.png ; despues: button_icons.py (S = 4) toma estas en vez de las 2x"""
import subprocess, sys, shutil
from pathlib import Path
import numpy as np
from PIL import Image
R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R), str(R / 'ai')]
import button_icons as bx
import sources as fuentes  # noqa: F401
import batch_upscale as bu
O, I, X = (R / 'lettering' / n for n in ('hud4', '_in', '_out'))
for d in (I, X): shutil.rmtree(d, ignore_errors=True); d.mkdir()
O.mkdir(exist_ok=True)
claves = []
for k, v in bx.variantes():
    hd = R / 'lettering/hud2' / f'{k}.png'  # respaldo de las 2x del pack
    im = Image.open(hd).convert('RGBA') if hd.exists() else Image.fromarray(v, 'RGBA').resize((1024, 512), Image.BICUBIC)
    if im.size != (1024, 512): im = im.resize((1024, 512), Image.LANCZOS)
    a = np.array(im); al = a[..., 3].copy()
    print(k, hd.exists(), sorted(set(al.ravel().tolist()))[:6], len(set(al.ravel().tolist())))
    Image.fromarray(np.ascontiguousarray(bu.bleed(a)[..., :3])).save(I / f'{k}_c.png')
    Image.fromarray(np.dstack([al] * 3)).save(I / f'{k}_a.png')
    claves.append(k)
r = subprocess.run([str(bu.EXE), '-i', str(I), '-o', str(X), '-n', bu.MODEL[0], '-m', str(bu.MODEL[1]), '-g', '0', '-f', 'png'], capture_output=True, text=True)
for k in claves:
    c, a = (Image.open(X / f'{k}_{t}.png').convert('RGB').resize((2048, 1024), Image.LANCZOS) for t in 'ca')
    a = np.asarray(a.convert('L')).astype(int); a = np.where(a < 6, 0, np.where(a > 249, 255, a)).astype(np.uint8)
    Image.fromarray(np.dstack([np.asarray(c), a]), 'RGBA').save(O / f'{k}.png')
print(len(claves), 'hojas'); shutil.rmtree(I); shutil.rmtree(X)
