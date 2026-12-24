"""Genera static-recomp/texturas/ completo: 1) pack HD (build_overrides.py, prioridad), 2) IA UltraMix para el resto segun plan.json:
'reuso' = salidas 4x del port nativo pegadas en su sitio; 'escalar' = ai/x4/<clave>.png. Mismo formato que build_overrides:
PNG RGBA 8 bit, escala 4x (o 2x si pasa de PIX_MAX_IA; 1x = se omite), alfa 0..255 del volcado escalado con Lanczos.
Atlas: filas 384..511 del volcado ampliadas con vecino (no se usan). Resumen -> ai/resultado.json."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RT = HERE.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else RT.parents[1] / 'static-recomp' / 'texturas'
PIX_MAX = 1024 * 1024
# IA: tope menor que el del pack HD; con 1 Mpx una batalla pedia 36 M px de overrides (> 28 M palabras del runtime) y vaciaba la cache (recargas)
PIX_MAX_IA = 512 * 1024
sys.path.insert(0, str(HERE))
import sources as fuentes  # noqa: E402
import batch_upscale as bu  # noqa: E402


def build(k, e, meta):
    d = np.asarray(Image.open(RT / 'dump' / f'{k}.png').convert('RGBA'))
    H, W = d.shape[:2]
    s = 4
    while s > 1 and W * s * H * s > PIX_MAX_IA: s //= 2
    if s == 1: return None, s
    rgb = Image.fromarray(np.ascontiguousarray(bu.bleed(d.copy())[..., :3])).resize((W * s, H * s), Image.LANCZOS)
    if e['atlas']:
        rgb = Image.fromarray(np.ascontiguousarray(d[..., :3])).resize((W * s, H * s), Image.NEAREST)
    if e['accion'] == 'escalar':
        big = Image.open(HERE / 'x4' / f'{k}.png').convert('RGB')
        hu = big.height // 4
        rgb.paste(big.resize((W * s, hu * s), Image.LANCZOS), (0, 0))
    else:
        for i, ox, oy, _ in e['fuentes']:
            m = meta[i]
            big = Image.open(m['out']).convert('RGB').resize((m['w'] * s, m['h'] * s), Image.LANCZOS)
            rgb.paste(big, (ox * s, oy * s))
    al = d[..., 3]
    a = np.asarray(Image.fromarray(al).resize((W * s, H * s), Image.LANCZOS)) if (al < 255).any() else np.full((H * s, W * s), 255, np.uint8)
    out = np.dstack([np.asarray(rgb), a])
    assert out.shape == (H * s, W * s, 4) and out.dtype == np.uint8
    return out, s


def main():
    subprocess.run([sys.executable, str(RT / 'build_overrides.py'), str(OUT)], check=True)
    plan = json.loads((HERE / 'plan.json').read_text())
    meta, _ = fuentes.load()
    idx = OUT / 'textures_index.tsv'
    hd = {l.split('\t')[0] for l in idx.read_text().splitlines()[1:]}
    lines, res = [], {}
    for k, e in sorted(plan.items()):
        if e['accion'] == 'omitir' or k in hd: res[k] = dict(accion=e['accion'], motivo=e.get('motivo', 'pack HD')); continue
        out, s = build(k, e, meta)
        if out is None: res[k] = dict(accion='omitir', motivo='tope_memoria'); continue
        Image.fromarray(out, 'RGBA').save(OUT / f'{k}.png', optimize=False, compress_level=6)
        lines.append(f"{k}\t{e['w']}\t{e['h']}\t0\t0\t{k}.png")
        res[k] = dict(accion=e['accion'], escala=s)
    with open(idx, 'a', newline='\n') as f: f.write('\n'.join(lines) + '\n')
    (HERE / 'resultado.json').write_text(json.dumps(res, indent=0))
    from collections import Counter
    print(Counter((v['accion'], v.get('motivo', v.get('escala'))) for v in res.values()))


if __name__ == '__main__':
    main()
