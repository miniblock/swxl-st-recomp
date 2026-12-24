"""Carga (con cache .npz) los originales 1x de las texturas que el port nativo ya escalo con UltraMix
(work/formats/out/upscale/manifest.json, solo lectura). -> lista de dict(rel, out, kind, w, h) y arrays RGBA."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path('C:/sw-port')
F = ROOT / 'work/formats'
sys.path.insert(0, str(F / 'upscale')); sys.path.insert(0, str(F / 'tex'))
import batch_upscale as bu  # noqa: E402

CACHE = Path(__file__).resolve().parent / '_fuentes.npz'


def load():
    ents = json.loads((F / 'out/upscale/manifest.json').read_text())['entries']
    src = [e for e in ents if e['status'] == 'upscale' and e.get('output')]
    meta = [dict(rel=e['rel'], out=str(F / 'out/upscale' / e['output']), kind=e['kind'], w=e['w'], h=e['h'], wrap=e.get('wrap', False))
            for e in src]
    if CACHE.exists():
        z = np.load(CACHE, allow_pickle=True)
        return meta, list(z['arrs'])
    arrs = []
    for e in src:
        it = dict(kind=e['kind'], src=e['source'] if e['kind'] == 'tex' else str(F / e['source']))
        arrs.append(np.asarray(bu.load_src(it)))
    np.savez(CACHE, arrs=np.array(arrs, dtype=object))
    return meta, arrs


if __name__ == '__main__':
    m, a = load()
    print(len(m), sum(x.size for x in a) // 4, 'px')
