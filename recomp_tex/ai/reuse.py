"""Busca, para cada textura volcada rechazada por el pack HD, los originales 1x del port nativo (ya escalados con UltraMix)
que aparecen DENTRO de ella pixel a pixel (igual tamano o sub-rectangulo). -> reuse.json {key: [[idx_fuente, x, y, rmse], ...], cobertura}
Ancla: 3 pixeles RGB consecutivos poco planos del original; se verifica todo el rectangulo (rmse RGB en pixeles visibles <= RMSE)."""
import csv, json
from pathlib import Path
import numpy as np
from PIL import Image
import sources as fuentes

HERE = Path(__file__).resolve().parent
RT = HERE.parent
RMSE = 3.0


def keys(rgb):
    """uint64 de 3 pixeles RGB consecutivos en horizontal para cada posicion (h, w-2)."""
    c = rgb.astype(np.uint64)
    p = c[..., 0] | (c[..., 1] << 8) | (c[..., 2] << 16)
    return p[:, :-2] | (p[:, 1:-1] << 24) | ((p[:, 2:] & 0xFFFF) << 48)


def anchors(a, n=6):
    """hasta n posiciones (y, x) con 3 pixeles distintos entre si y opacos."""
    h, w = a.shape[:2]
    if w < 3: return []
    rgb = a[..., :3].astype(int)
    d = (np.abs(rgb[:, 1:-1] - rgb[:, :-2]).sum(-1) > 12) & (np.abs(rgb[:, 2:] - rgb[:, 1:-1]).sum(-1) > 12)
    d &= (a[:, :-2, 3] > 200) & (a[:, 1:-1, 3] > 200) & (a[:, 2:, 3] > 200)
    ys, xs = np.nonzero(d)
    if len(ys) == 0: return []
    sel = np.linspace(0, len(ys) - 1, min(n, len(ys))).astype(int)
    return [(int(ys[i]), int(xs[i])) for i in sel]


def rmse_vis(d, s):
    m = (d[..., 3] > 0) & (s[..., 3] > 0)
    if m.sum() < 0.5 * m.size and m.sum() < 64: return 999.0, 0.0
    e = ((d[..., :3].astype(np.float32) - s[..., :3]) ** 2).sum(-1)[m] / 3
    ae = float(np.abs((d[..., 3] > 0).astype(int) - (s[..., 3] > 0)).mean())
    return float(np.sqrt(e.mean())) if m.any() else 999.0, ae


def main():
    meta, arrs = fuentes.load()
    rep = {r['key']: r for r in csv.DictReader(open(RT / 'match_report.tsv'), delimiter='\t')}
    rej = [k for k, r in rep.items() if r['estado'] != 'ok']
    tab = {}
    for i, a in enumerate(arrs):
        kk = keys(a[..., :3])
        for (y, x) in anchors(a):
            tab.setdefault(int(kk[y, x]), []).append((i, y, x))
    akeys = np.array(sorted(tab), dtype=np.uint64)
    out = {}
    for k in rej:
        d = np.asarray(Image.open(RT / 'dump' / f'{k}.png').convert('RGBA'))
        H, W = d.shape[:2]
        dk = keys(d[..., :3])
        hit = np.isin(dk, akeys)
        cand = set()
        for y, x in zip(*np.nonzero(hit)):
            for (i, ay, ax) in tab[int(dk[y, x])]:
                oy, ox = y - ay, x - ax
                h, w = arrs[i].shape[:2]
                if 0 <= oy and 0 <= ox and oy + h <= H and ox + w <= W: cand.add((i, int(ox), int(oy)))
        # mismo tamano: tambien casi exacto sin ancla (redondeo de paleta)
        for i, a in enumerate(arrs):
            if a.shape == d.shape: cand.add((i, 0, 0))
        found, cov = [], np.zeros((H, W), bool)
        for (i, ox, oy) in sorted(cand, key=lambda c: -arrs[c[0]].size):
            h, w = arrs[i].shape[:2]
            if cov[oy:oy + h, ox:ox + w].all(): continue
            r, ae = rmse_vis(d[oy:oy + h, ox:ox + w], arrs[i])
            if r <= RMSE and ae < 0.02:
                found.append([i, ox, oy, round(r, 2)]); cov[oy:oy + h, ox:ox + w] = True
        if found:
            vis = d[..., 3] > 0
            out[k] = dict(m=found, cob=round(float((cov & vis).sum() / max(1, vis.sum())), 4), cob_total=round(float(cov.mean()), 4))
    (HERE / 'reuse.json').write_text(json.dumps(out, indent=0))
    full = sum(1 for v in out.values() if v['cob'] >= 0.98)
    print(len(rej), 'rechazadas;', len(out), 'con algun reuso;', full, 'cubiertas >=98% de lo visible')


if __name__ == '__main__':
    main()
