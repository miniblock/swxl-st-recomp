"""Rotulo HD de la fila "PC SETTINGS" de Options (runtime/src/pc_options.cpp): label_pc.py, tras package_labels.py.
No esta en los discos: se arma igual que en el juego, con las formas HD de SETTINGS, CHARACTER RESET y DISPLAY, se colorea como
Artwork.cs (Words.Draw) y queda ya pintado en launcher/gui/<clave>.png (una por paleta; package-gui.py las lista). Sirve a XL y SW1."""
import struct, sys, os; from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2]); sys.path[:0] = ['recomp_tex/letras']
import numpy as np; from PIL import Image
from label_keys import rotulo, con_paleta

G = Path('static-recomp/source/launcher/gui')
T = [l.split('\t') for l in (G/'labels.tsv').read_text().split('\n') if l]
ISO = open('static-recomp/discos/SW-XL.iso', 'rb')
H = 40

def fuente(n):
    """rotulo n de labels.tsv: indices, paletas del disco y forma HD (gris, 128 = borde, menos = dentro)"""
    k = next(a for a in T if a[0] == 'K' and a[2] == str(n) and a[3] == 'xl')
    L = next(a for a in T if a[0] == 'L' and a[1] == str(n)); page, px, py, x0, y0, x1, y1, w, h = map(int, L[2:])
    ISO.seek(int(k[4], 16)); head = ISO.read(48); tot, cs, im, hs = struct.unpack_from('<IIIH', head, 16); ISO.seek(int(k[4], 16)); b = ISO.read(16+hs+im+cs)
    img = np.frombuffer(b, 'u1', im, 16+hs); p = np.stack([img & 15, img >> 4], 1).reshape(h, w)
    pals = [np.frombuffer(b, '<u4', 16, 16+hs+im+64*j) for j in range(2)]
    shape = np.full((h*4, w*4), 255, 'u1'); P = np.array(Image.open(G/f'labels-{page}.png').convert('L'))
    shape[y0*4:y1*4, x0*4:x1*4] = P[py:py+(y1-y0)*4, px:px+(x1-x0)*4]
    return p, pals, shape

def around(x, y, w, h):
    return [(x+dx, y+dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if 0 <= x+dx < w and 0 <= y+dy < h]

def letters(p):
    """como letters() de pc_options.cpp"""
    h, w = p.shape; of = np.zeros((h, w), int); seen = np.zeros((h, w), bool); found = []
    for y in range(h):
        for x in range(w):
            if seen[y, x] or p[y, x] < 11: continue
            body = [(x, y)]; seen[y, x] = True
            for q in body:
                for X, Y in around(*q, w, h):
                    if not seen[Y, X] and p[Y, X] >= 11: seen[Y, X] = True; body.append((X, Y))
            if len(body) > 6: found.append(body)
    found.sort(key=lambda c: min(q[0] for q in c)); nxt = []
    for i, c in enumerate(found):
        for x, y in c: of[y, x] = i+1; nxt.append((x, y))
    for x, y in nxt:
        for X, Y in around(x, y, w, h):
            if not of[Y, X] and p[Y, X]: of[Y, X] = of[y, x]; nxt.append((X, Y))
    return of

# 642 DISPLAY (su letra 4, la P), 459 CHARACTER RESET (la 1, la C), 458 SETTINGS entero
settings, display, character = fuente(458), fuente(642), fuente(459)
parts = [(display, letters(display[0]) == 4), (character, letters(character[0]) == 1), (settings, np.ones(settings[0].shape, bool))]
ext = []
for (p, _, _), m in parts:
    xs = np.nonzero((m & (p >= 8)).any(0))[0]; ext.append((int(xs[0]), int(xs[-1]-xs[0]+1)))
at = [6, 6+ext[0][1]+1, 6+ext[0][1]+1+ext[1][1]+9]; W = (at[2]+ext[2][1]+12+7) & ~7
out = np.zeros((H, W), 'u1'); hd = np.full((H*4, W*4), 255, 'u1')
for ((p, _, shape), m), (left, _), a in zip(parts, ext, at):
    dx = a-left
    # la forma de una letra sola: lo de las otras letras del rotulo se quita
    others = (p > 0) & ~m; mine = shape.copy(); mine[np.kron(others, np.ones((4, 4), bool))] = 255
    for x in range(p.shape[1]):
        if 0 <= x+dx < W:
            out[:, x+dx] = np.maximum(out[:, x+dx], np.where(m[:, x], p[:, x], 0))
            hd[:, (x+dx)*4:(x+dx)*4+4] = np.minimum(hd[:, (x+dx)*4:(x+dx)*4+4], mine[:, x*4:x*4+4])
face = out >= 8
for y in range(H):
    for x in range(W):
        if out[y, x] < 7 and any(face[y+dy, x+dx] for dy in range(-2, 3) for dx in range(-2, 3) if dx*dx+dy*dy <= 5 and 0 <= x+dx < W and 0 <= y+dy < H): out[y, x] = 7
data = (out[:, 0::2] | out[:, 1::2] << 4).astype('u1').tobytes()

def pinta(small):
    """Words.Draw de Artwork.cs sobre todo el rotulo"""
    pre = small.astype(float); pre[..., :3] *= pre[..., 3:]/255
    big = np.stack([np.array(Image.fromarray(pre[..., c].astype('f4'), 'F').resize((W*4, H*4), Image.BICUBIC)) for c in range(4)], 2)
    big = np.clip(big, 0, 255); ba = big[..., 3]/255; rgb = np.where(ba[..., None] > 1/512, big[..., :3]/np.maximum(ba[..., None], 1e-6), 0)
    far = (hd.astype(float)-128)/24; ys = np.nonzero((far < 0).any(1))[0]; top, end = ys[0], ys[-1]+1
    d = far.reshape(H, 4, W, 4).mean((1, 3)); v = np.broadcast_to(np.clip(((np.arange(H)+.5)*4-top)/(end-top), 0, 1)[:, None], d.shape)
    sel = np.abs(d) < 3.2; d_, v_ = d[sel], v[sel]; s = small[sel].astype(float); al = s[:, 3]/255
    u = d_[:, None]-(np.arange(49)/8-3); t = v_[:, None]-np.arange(13)/12
    near, wide = np.exp(-u*u/(2*.16*.16)), 1e-5*np.exp(-u*u/(2*.5*.5)); nr, wr = np.exp(-t*t/(2*.09*.09)), np.exp(-t*t/(2*.4*.4))
    K = near[:, :, None]*nr[:, None, :]+wide[:, :, None]*wr[:, None, :]+1e-12
    val = np.concatenate([al[:, None]*s[:, :3], al[:, None]], 1)
    tab = np.einsum('nij,nc->ijc', K, val)/K.sum(0)[..., None]
    fj = np.minimum(11.999, 12*np.clip((np.arange(H*4)+.5-top)/(end-top), 0, 1))[:, None]*np.ones((1, W*4)); j = fj.astype(int); fj = (fj-j)[..., None]
    e = np.abs(far); e = np.where(e < .3, e*.62/.3, np.where(e < 1.2, .62+(e-.3)*.58/.9, e))
    fi = np.clip((np.where(far < 0, -e, e)+3)*8, 0, 47.999); i = fi.astype(int); fi = (fi-i)[..., None]
    q = (tab[i, j]*(1-fi)+tab[i+1, j]*fi)*(1-fj)+(tab[i, j+1]*(1-fi)+tab[i+1, j+1]*fi)*fj
    t = np.clip((far-1.3)/.9, 0, 1)[..., None]
    under = np.concatenate([rgb*ba[..., None], ba[..., None]], 2); q = q*(1-t)+under*t; a = q[..., 3:]
    return np.clip(np.concatenate([np.where(a < 1/512, 0, q[..., :3]/np.maximum(a, 1e-9)+.5), a*255+.5], 2), 0, 255).astype('u1')

for j, pal in enumerate(settings[1]):
    key = f'{con_paleta(rotulo(data, W, H), pal):016x}'
    rgba = np.frombuffer(pal.tobytes(), 'u1').reshape(16, 4).copy(); rgba[:, 3] = np.minimum(255, rgba[:, 3].astype(int)*2)
    Image.fromarray(pinta(rgba[out])).save(G/f'{key}.png', optimize=True)
    print('paleta', j, key, W, H)
