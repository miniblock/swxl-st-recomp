"""Empareja el volcado de texturas del recomp (PS2_TEX_DUMP) con el pack HD de la comunidad (nombres de PCSX2) y con
texturas Xbox decodificadas, por contenido. Solo lee: dump/, HD Patches/ (via la cache reducida de work/formats/out/hd/_cache),
work/formats/out/ui y converted/textures/xbox_sw_base.

Uso: python work/recomp_tex/match_hd.py   -> work/recomp_tex/match_report.tsv, match.json

Regla: candidatos HD = archivos cuyo sufijo PCSX2 (bits bajos de TEX0: PSM, TW, TH) da las MISMAS dimensiones que el volcado
y escala entera potencia de 2. Se compara a la resolucion menor de ambos (BOX), RGB ponderado por alfa del volcado.
Aceptado si rmse <= RMSE_OK, alfa coherente y sin rival distinto cercano (ambiguo -> rechazado)."""
import csv, json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DUMP = HERE / 'dump'
HDC = ROOT / 'work' / 'formats' / 'out' / 'hd' / '_cache'
HD = ROOT / 'HD Patches' / 'SLUS-21080' / 'replacements'
XB_DIRS = [ROOT / 'work' / 'formats' / 'out' / 'ui', ROOT / 'converted' / 'textures' / 'xbox_sw_base']
RMSE_OK = 14.0      # error RGB medio (0..255) a la resolucion comun
ALPHA_OK = 40.0     # error de alfa (0..255)
MARGIN = 1.6        # el rival distinto debe ser >= MARGIN x peor
NCC_OK = 0.75      # correlacion de detalle (luminancia) minima
BLOCK_OK = 45.0    # ningun bloque 8x8 puede diferir mas que esto (contenido distinto en una zona)
MIN_STD = 6.0       # texturas casi planas: no aportan, riesgo de falso positivo


def small(a, w, h):
    if a.shape[1] == w and a.shape[0] == h: return a.astype(np.float32)
    return np.asarray(Image.fromarray(a).resize((w, h), Image.BOX), np.float32)


def err(q, c):
    """rmse RGB ponderado por alfa de q, rmse alfa."""
    wgt = q[..., 3] / 255.0 + 1e-3
    d = ((q[..., :3] - c[..., :3]) ** 2).sum(-1) / 3
    return float(np.sqrt((d * wgt).sum() / wgt.sum())), float(np.sqrt(((q[..., 3] - c[..., 3]) ** 2).mean()))


def hd_index():
    idx = json.loads((HDC / 'index.json').read_text())
    by = {}
    for rel, (w, h, fn) in idx.items():
        p = rel.rsplit('/', 1)[-1][:-4].split('-')
        if len(p) != 3: continue  # regiones parciales (r....): no son la textura completa
        v = int(p[2], 16)
        tw, th = 1 << ((v >> 6) & 15), 1 << ((v >> 10) & 15)
        if w % tw or h % th or w // tw != h // th: continue
        s = w // tw
        if s not in (1, 2, 4, 8, 16): continue
        by.setdefault((tw, th), []).append((rel, s, fn))
    return by


def xbox_index():
    by = {}
    for d in XB_DIRS:
        for f in d.rglob('*.png'):
            if 'upscale' in f.parts: continue
            with Image.open(f) as im: w, h = im.size
            by.setdefault((w, h), []).append(f)
    return by


_arr = {}
def x2alpha(a):
    """El pack HD suele guardar el alfa en el rango PS2 (0..128 = opaco); el volcado y el runtime usan 0..255."""
    a = a.copy(); a[..., 3] = np.minimum(255, a[..., 3].astype(np.uint16) * 2).astype(np.uint8)
    return a


def load_hd(fn):
    if fn not in _arr: _arr[fn] = np.load(HDC / fn)
    return _arr[fn]


_thumb = {}
def thumb(a, key=None):
    if key is not None and key in _thumb: return _thumb[key]
    if callable(a): a = a()
    t = small(a, 16, 16)
    if key is not None: _thumb[key] = t
    return t


def best_of(q, cands, getimg, top=8):
    """cands -> lista ordenada [(rmse, aerr, cand, img_small)] comparando a la resolucion comun (prefiltro por miniatura 16x16)."""
    qt = thumb(q); wq = qt[..., 3:] / 255.0 + 0.05
    cands = sorted(cands, key=lambda c: (np.abs(thumb(lambda: getimg(c), str(c))[..., :3] - qt[..., :3]) * wq).mean())[:top]
    out = []
    for c in cands:
        a = getimg(c)
        w, h = min(q.shape[1], a.shape[1]), min(q.shape[0], a.shape[0])
        qs = small(q, w, h)
        # alfa: se prueba tal cual y x2 (rango PS2) y se queda la que coincide con el volcado
        r, ae, cs, dbl = min((err(qs, cs) + (cs, dbl) for dbl, cs in ((False, small(a, w, h)), (True, small(x2alpha(a), w, h)))), key=lambda t: t[1])
        out.append((r, ae, c + (dbl,) if isinstance(c, tuple) else c, cs))
    out.sort(key=lambda t: t[0])
    return out


def structure(q, c):
    """(correlacion de luminancia sin media, peor error RGB por bloque 8x8) entre volcado y candidato ya reducidos."""
    m = q[..., 3] >= 64
    lq, lc = q[..., :3].mean(-1), c[..., :3].mean(-1)
    if m.sum() < 16: m = np.ones_like(m)
    a, b = lq[m] - lq[m].mean(), lc[m] - lc[m].mean()
    den = np.sqrt((a * a).sum() * (b * b).sum())
    ncc = float((a * b).sum() / den) if den > 1e-6 else 1.0
    d = np.sqrt(((q[..., :3] - c[..., :3]) ** 2).mean(-1)) * (q[..., 3] >= 64)
    H, W = d.shape; bs = 8 if min(H, W) >= 16 else max(1, min(H, W) // 2)
    blk = d[:H // bs * bs, :W // bs * bs].reshape(H // bs, bs, W // bs, bs).mean((1, 3))
    return ncc, float(blk.max())


def decide(q, ranked):
    if not ranked: return 'sin_candidato', None, None
    r, ae, c, cs = ranked[0]
    if r > RMSE_OK: return 'sin_parecido', ranked[0], None
    if ae > ALPHA_OK: return 'alfa_distinto', ranked[0], None
    w, h = cs.shape[1], cs.shape[0]
    ncc, blk = structure(small(q, w, h), cs)
    if ncc < NCC_OK or blk > BLOCK_OK: return f'estructura(ncc={ncc:.2f},bloque={blk:.0f})', ranked[0], None
    for r2, _, c2, cs2 in ranked[1:]:
        if r2 > r * MARGIN: break
        w, h = min(cs.shape[1], cs2.shape[1]), min(cs.shape[0], cs2.shape[0])
        if err(small(cs.astype(np.uint8), w, h), small(cs2.astype(np.uint8), w, h))[0] > max(4.0, r):
            return 'ambiguo', ranked[0], (r2, c2)  # rival con contenido distinto casi igual de cerca
    return 'ok', ranked[0], None


def main():
    hd = hd_index(); xb = xbox_index()
    rows = []; res = {}
    tsv = [l.rstrip('\n').split('\t') for l in open(DUMP / 'textures_index.tsv', encoding='utf8') if not l.startswith('#') and l.count('\t') == 5]
    for k, w, h, _, _, rel in tsv:
        w, h = int(w), int(h)
        q = np.asarray(Image.open(DUMP / rel).convert('RGBA'))
        std = float(q[..., :3][q[..., 3] > 0].std()) if (q[..., 3] > 0).any() else 0.0
        row = dict(key=k, w=w, h=h, std=round(std, 1))
        if std < MIN_STD:
            row.update(fuente='-', estado='plana'); rows.append(row); continue
        st, best, rival = decide(q, best_of(q, hd.get((w, h), []), lambda c: load_hd(c[2])))
        if rival: row.update(rival=rival[1][0], rival_rmse=round(rival[0], 2))
        if st != 'ok' and h == 512:
            # atlas de personaje/soldado: el modelo solo usa las filas 0..383 (README de work/formats); 384..511 son restos de
            # otras subidas que cambian de una carga a otra. Se compara solo esa parte.
            top = lambda a: a[:a.shape[0] * 3 // 4]
            st2, best2, rival2 = decide(top(q), best_of(top(q), hd.get((w, h), []), lambda c: top(load_hd(c[2]))))
            if st2 == 'ok': st, best, rival = 'ok', best2, None; row['region'] = 'filas_0_383'
        if best: row.update(hd=best[2][0], hd_escala=best[2][1], hd_rmse=round(best[0], 2), hd_alfa=round(best[1], 1))
        row['estado_hd'] = st
        if st == 'ok':
            row.update(fuente='hd', estado='ok'); res[k] = dict(src='hd', path=str(HD / best[2][0]), scale=best[2][1], alpha_x2=best[2][3], w=w, h=h)
        else:
            # Xbox: solo si es MAYOR (2x/4x/8x exacto) que el volcado; a 1x no aporta nada
            xc = [(f, s) for s in (2, 4, 8) for f in xb.get((w * s, h * s), [])]
            xst, xbest, _ = decide(q, best_of(q, xc, lambda c: np.asarray(Image.open(c[0]).convert('RGBA'))))
            row['estado_xbox'] = xst
            if xbest: row.update(xbox=str(xbest[2][0].relative_to(ROOT)), xbox_escala=xbest[2][1], xbox_rmse=round(xbest[0], 2))
            if xst == 'ok':
                row.update(fuente='xbox', estado='ok'); res[k] = dict(src='xbox', path=str(xbest[2][0]), scale=xbest[2][1], alpha_x2=xbest[2][2], w=w, h=h)
            else:
                row.update(fuente='-', estado=st)
        rows.append(row)
    cols = ['key', 'w', 'h', 'std', 'fuente', 'estado', 'region', 'estado_hd', 'hd', 'hd_escala', 'hd_rmse', 'hd_alfa', 'rival', 'rival_rmse',
            'estado_xbox', 'xbox', 'xbox_escala', 'xbox_rmse']
    with open(HERE / 'match_report.tsv', 'w', newline='', encoding='utf8') as f:
        wr = csv.DictWriter(f, cols, delimiter='\t'); wr.writeheader(); wr.writerows(rows)
    (HERE / 'match.json').write_text(json.dumps(res, indent=1))
    from collections import Counter
    print(len(rows), 'volcadas;', Counter(r['estado'].split('(')[0] if r['estado'] != 'ok' else 'ok_' + r['fuente'] for r in rows))


if __name__ == '__main__':
    main()
