"""Arranque real de los cuatro exe del paquete, con datos y card privados: python smoke_test.py <carpeta nueva para las pruebas>"""
import os, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image
P = Path(__file__).resolve().parents[1] / 'static-recomp'
O = Path(sys.argv[1]).resolve()
if O.exists() and not (O / '.humo').exists(): sys.exit(f'{O} ya existe y no es una prueba de smoke_test.py: usa una carpeta nueva')
shutil.rmtree(O, ignore_errors=True); O.mkdir(parents=True); (O / '.humo').touch()
card = next((P / 'memcard').glob('*.ps2'))
for n, exe, g, prog, iso in (('xl-16x9', 'SamuraiWarriorsXL', 'xl', 'programa-16x9', 'SW-XL'), ('xl-4x3', 'SamuraiWarriorsXL-4x3', 'xl', 'programa-4x3', 'SW-XL'),
                             ('sw1-16x9', 'SamuraiWarriors', 'sw1', 'programa-16x9', 'SW1'), ('sw1-4x3', 'SamuraiWarriors-4x3', 'sw1', None, 'SW1')):
    w = O / n; (w / 'cap').mkdir(parents=True); shutil.copytree(P / 'datos' / g, w / 'd'); shutil.copy2(card, w / 'card.ps2')
    env = {k: v for k, v in os.environ.items() if not k.startswith('PS2_')}
    env.update(PS2_SCALE='2', PS2_TEX_OVERRIDES=str(P / 'texturas'), PS2_TEX_PRELOAD='1', PS2_DIRECT_PICTURE='1')
    if '16x9' in n: env['PS2_HUD_43'] = '2'
    if g == 'xl': env.update(PS2_AUTO_IMPORT='1', PS2_DISC2=str(P / 'discos/SW1.iso'))
    c = [P / f'bin/{exe}.exe']
    if prog: c += [P / 'datos' / g / prog / ('SLUS_210.80' if g == 'xl' else 'SLUS_208.78'), '--patches', P / 'datos' / g / prog / 'parches.txt']
    if '16x9' in n: c.append('--widescreen')
    c += ['--disc', P / f'discos/{iso}.iso', '--game-dir', w / 'd', '--memcard', w / 'card.ps2', '--window', '--no-record', '--frames', 2402, '--frames-dir', w / 'cap', '--frame-at', 2400]
    for f in (900, 1200, 1500, 1800, 2100): c += ['--press', f'{f}:start:6']
    t = time.time()
    with open(O / f'{n}.log', 'wb') as log: r = subprocess.run([str(x) for x in c], cwd=P, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=300).returncode
    f = w / 'cap/frame_02400.ppm'
    if f.exists(): Image.open(f).convert('RGB').resize((640, 360 if '16x9' in n else 480)).save(O / f'{n}.png')
    print(n, 'exit', r, round(time.time() - t), 's', flush=True)
    for l in (O / f'{n}.log').read_text(errors='replace').splitlines():
        if any(k in l for k in ('preload', 'ee-live', 'missing', 'error', 'halted', 'not compiled')): print('  ', l[:190])
    shutil.rmtree(w, ignore_errors=True)
