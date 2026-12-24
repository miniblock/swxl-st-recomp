"""Capturas del HUD en pantallas fijas, con memory card y caches privados.
  python hud_shot.py <carpeta> [--exe ..] [--programa ..] [--env N=V ..] [--log] [--solo sel,bat,..]
Deja <carpeta>/<escena>_<cuadro>.png (1280x720) y <escena>.log (con --log: lista de figuras 2D de los cuadros capturados)."""
import argparse, os, shutil, subprocess, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'recomp_tex/run'
PK = ROOT / 'static-recomp'
# escena: estado, cuadros que se capturan, pulsaciones
ESCENAS = {
    'menu': ('menu', [3215], []),
    'sel': ('menu', [3480], ['3230:down:6', '3290:cross:6']),
    'esc': ('menu', [3700, 4000], ['3230:down:6', '3290:cross:6', '3600:cross:6', '3760:cross:6']),
    'previa': ('menu', [4600, 4800], ['3230:down:6', '3290:cross:6', '3760:cross:6', '4040:cross:6', '4590:cross:6']),
    'bat': ('battle', [5830, 6050, 6400, 6800], ['5950:lup:200', '6200:square:5', '6220:square:5']),
    'trans': ('menu', [3362, 3396, 3397, 3398, 3399, 3400], ['3230:down:6', '3290:cross:6']),
    'nav': ('menu', [3215, 3260, 3300, 3340, 3380, 3420, 3460], [f'{f}:down:6' for f in range(3230, 3470, 40)]),
    'fight': ('menu', [3300, 3340, 3380, 3420, 3460, 3500], ['3230:cross:6'] + [f'{f}:down:6' for f in range(3310, 3500, 40)]),
    'pausa': ('battle', [5876, 5886, 5889, 5891, 5960], ['5870:start:6']),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--exe', type=Path, default=PK / 'bin/SamuraiWarriorsXL.exe')
    ap.add_argument('--programa', type=Path, default=PK / 'datos/xl/programa-16x9')
    ap.add_argument('--env', action='append', default=[])
    ap.add_argument('--log', action='store_true')
    ap.add_argument('--solo', default=','.join(ESCENAS))
    a = ap.parse_args()
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    for e in a.solo.split(','):
        estado, cuadros, teclas = ESCENAS[e]
        w = a.out / ('_' + e)
        shutil.rmtree(w, ignore_errors=True)
        (w / 'cap').mkdir(parents=True)
        shutil.copytree(PK / 'datos/xl', w / 'xl')
        shutil.copy2(RUN / 'memcard/Mcd002.ps2', w / 'card.ps2')
        env = {k: v for k, v in os.environ.items() if not k.startswith('PS2_')}
        env.update(PS2_SCALE='2', PS2_HUD_43='1', PS2_AUTO_IMPORT='1', PS2_DISC2=str(PK / 'discos/SW1.iso'),
                   PS2_TEX_OVERRIDES=str(PK / 'texturas'))
        if a.log:
            env['PS2_HUD_LOG'] = str(cuadros[-1])
        env.update(x.split('=', 1) for x in a.env)
        cmd = [a.exe.resolve(), a.programa.resolve() / 'SLUS_210.80', '--disc', PK / 'discos/SW-XL.iso', '--game-dir', w / 'xl',
               '--memcard', w / 'card.ps2', '--quick-dir', w / 'q', '--patches', a.programa.resolve() / 'parches.txt', '--widescreen',
               '--window', '--no-record', '--load-state', RUN / f'states/{estado}.state', '--frames', cuadros[-1] + 2, '--frames-dir', w / 'cap']
        for c in cuadros: cmd += ['--frame-at', c]
        for t in teclas: cmd += ['--press', t]
        with open(a.out / f'{e}.log', 'wb') as log:
            r = subprocess.run([str(c) for c in cmd], env=env, cwd=PK, stdout=log, stderr=subprocess.STDOUT, timeout=300).returncode
        for c in cuadros:
            f = w / f'cap/frame_{c:05d}.ppm'
            if f.exists(): Image.open(f).convert('RGB').resize((1280, 720), Image.LANCZOS).save(a.out / f'{e}_{c}.png')
        shutil.rmtree(w, ignore_errors=True)
        print(e, 'exit', r, flush=True)


if __name__ == '__main__':
    sys.exit(main())
