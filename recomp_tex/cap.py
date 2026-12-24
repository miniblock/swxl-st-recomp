"""Captura libre con datos privados: python cap.py <nombre> <cuadro final> [--estado menu|battle] [--cada N desde-hasta] [--en c1,c2] [--pulsa f:boton:n] [--env N=V] [--hoja]
Deja recomp_tex/work/<nombre>/NNNNN.png (tamano nativo), log.txt y, con --hoja, <nombre>.jpg."""
import argparse, os, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(__file__).resolve().parents[1]; PK = R / 'static-recomp'
a = argparse.ArgumentParser()
a.add_argument('n'); a.add_argument('fin', type=int); a.add_argument('--estado'); a.add_argument('--cada'); a.add_argument('--en', default='')
a.add_argument('--pulsa', action='append', default=[]); a.add_argument('--env', action='append', default=[]); a.add_argument('--hoja', type=int, default=0)
a.add_argument('--extra', action='append', default=[])  # opciones sueltas del ejecutable: --extra=--trace-iop
a.add_argument('--ventana', default='')  # cuadros de lo que muestra la ventana (win_N.png)
a.add_argument('--exe', type=Path, default=PK / 'bin/SamuraiWarriorsXL.exe'); a.add_argument('--prog', type=Path, default=PK / 'datos/xl/programa-16x9')
a.add_argument('--card', type=Path, default=R / 'recomp_tex/run/memcard/Mcd002.ps2')
o = a.parse_args()
w = R / 'recomp_tex/work' / o.n; shutil.rmtree(w, ignore_errors=True); (w / 'cap').mkdir(parents=True)
shutil.copytree(PK / 'datos/xl', w / 'xl'); shutil.copy2(o.card, w / 'card.ps2')
env = {k: v for k, v in os.environ.items() if not k.startswith('PS2_')}
env.update(PS2_SCALE='2', PS2_HUD_43='2', PS2_HUD_BG='1', PS2_AA='1', PS2_PAD_XBOX='1', PS2_AUTO_IMPORT='1', PS2_DISC2=str(PK / 'discos/SW1.iso'),
           PS2_TEX_OVERRIDES=str(PK / 'texturas/textures_index_xbox.tsv'), PS2_TEX_PRELOAD='1', PS2_DIRECT_PICTURE='1')
env.update(x.split('=', 1) for x in o.env)
if o.ventana: env['PS2_PRESENT_DUMP'] = f'{w}:{o.ventana}'
C = [int(x) for x in o.en.split(',') if x]
if o.cada: n, r = o.cada.split(':'); i, f = r.split('-'); C += range(int(i), int(f) + 1, int(n))
cmd = [o.exe.resolve(), o.prog.resolve() / 'SLUS_210.80', '--disc', PK / 'discos/SW-XL.iso', '--game-dir', w / 'xl', '--memcard', w / 'card.ps2', '--quick-dir', w / 'q',
       '--patches', o.prog.resolve() / 'parches.txt', '--widescreen', '--window', '--no-record', '--frames', o.fin, '--frames-dir', w / 'cap']
if o.estado: cmd += ['--load-state', R / f'recomp_tex/run/states/{o.estado}.state']
for c in C: cmd += ['--frame-at', c]
for p in o.pulsa: cmd += ['--press', p]
cmd += o.extra
with open(w / 'log.txt', 'wb') as l: print(o.n, 'exit', subprocess.run([str(c) for c in cmd], env=env, cwd=PK, stdout=l, stderr=subprocess.STDOUT, timeout=570).returncode)
P = []
for c in sorted(set(C)):
    f = w / f'cap/frame_{c:05d}.ppm'
    if f.exists(): Image.open(f).convert('RGB').resize((1280, 720), Image.BICUBIC).save(w / f'{c:05d}.png'); P.append(c)
for f in w.glob('win_*.ppm'): Image.open(f).save(f.with_suffix('.png')); f.unlink()
for d in ('cap', 'xl', 'q'): shutil.rmtree(w / d, ignore_errors=True)
if o.hoja and P:
    k = o.hoja; W = 1600 // k; H = W * 9 // 16; s = Image.new('RGB', (W * k, H * ((len(P) + k - 1) // k)))
    for i, c in enumerate(P):
        s.paste(Image.open(w / f'{c:05d}.png').resize((W, H)), (i % k * W, i // k * H)); ImageDraw.Draw(s).text((i % k * W + 4, i // k * H + 4), str(c), fill='yellow')
    s.save(w.with_suffix('.jpg'), quality=85)
