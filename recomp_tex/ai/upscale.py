"""UltraMix Balanced 4x de los volcados con accion 'escalar' (plan.json), reutilizando tal cual el lote del port nativo
(work/formats/upscale/batch_upscale.py: dilatacion RGB bajo transparencia, alfa Lanczos, relleno envolvente 16 px,
reintento con tile menor si sale negro). Solo se redirige su salida a ai/x4/ y su lectura al volcado. Reanudable."""
import json, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sources as fuentes  # noqa: F401  (pone work/formats/upscale en sys.path)
import batch_upscale as bu  # noqa: E402

bu.OUT = HERE
bu.CAP = 1 << 30  # sin tope aqui: el tope de 1 Mpx se aplica al construir texturas\


def load_src(it):
    im = Image.open(HERE.parent / 'dump' / f"{it['key']}.png").convert('RGBA')
    return im.crop((0, 0, it['w'], it['h']))  # atlas: solo filas 0..383


bu.load_src = load_src

if __name__ == '__main__':
    plan = json.loads((HERE / 'plan.json').read_text())
    items = [dict(id=n, key=k, kind='tex', rel=f'x4/{k}.png', w=e['w'], h=384 if e['atlas'] else e['h'], status='upscale')
             for n, (k, e) in enumerate(sorted(plan.items())) if e['accion'] == 'escalar']
    secs = bu.run(items)
    bad = [it['key'] for it in items if 'error' in it]
    print(f'{len(items)} items, {secs/60:.1f} min, errores: {bad}', [(it['key'], it.get('aviso'), it.get('retry_tile')) for it in items if it.get('aviso') or it.get('retry_tile')])
