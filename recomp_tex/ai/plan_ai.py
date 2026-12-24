"""Decide que hacer con cada volcado rechazado por el pack HD -> ai/plan.json {key: {accion, motivo, w, h, atlas}}
accion: reuso (UltraMix ya hecho en el port nativo cubre >=98% de lo visible) | escalar (UltraMix nuevo) | omitir.
Omitidos: casi planas, tope de memoria (ni 2x cabe en 1 Mpx), texto/HUD (lista a mano revisada en hojas _hojas/rech_*.png),
tiras anchas de UI/basura de VRAM (>=512 de ancho y <=128 de alto, o 1024 de ancho: texto de menus o copias de pantalla).
Atlas de personaje/soldado (128x512, 256x512): solo se escalan las filas 0..383; 384..511 (basura) se amplian con vecino."""
import csv, json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RT = HERE.parent
PIX_MAX = 1024 * 1024
MIN_STD = 6.0
COB = 0.98
# texto/HUD revisado a mano en las hojas (claves completas; ver _hojas/orden.txt)
TEXTO = set((HERE / 'texto_manual.txt').read_text().split())


def main():
    rep = list(csv.DictReader(open(RT / 'match_report.tsv'), delimiter='\t'))
    reu = json.loads((HERE / 'reuse.json').read_text())
    plan = {}
    for r in rep:
        if r['estado'] == 'ok': continue
        k, w, h = r['key'], int(r['w']), int(r['h'])
        a = np.asarray(Image.open(RT / 'dump' / f'{k}.png').convert('RGBA'))
        vis = a[..., 3] > 0
        std = float(a[..., :3][vis].std()) if vis.sum() > 16 else 0.0
        atlas = w in (128, 256) and h == 512
        e = dict(w=w, h=h, atlas=atlas)
        if w * h * 4 > PIX_MAX: e.update(accion='omitir', motivo='tope_memoria')
        elif r['estado'] == 'plana' or std < MIN_STD: e.update(accion='omitir', motivo='casi_plana')
        elif k in TEXTO: e.update(accion='omitir', motivo='texto_hud')
        elif w == 1024 or (w >= 512 and h <= 128): e.update(accion='omitir', motivo='tira_ui_texto_o_basura')
        elif reu.get(k, {}).get('cob', 0) >= COB: e.update(accion='reuso', fuentes=reu[k]['m'])
        else: e.update(accion='escalar')
        plan[k] = e
    (HERE / 'plan.json').write_text(json.dumps(plan, indent=0))
    from collections import Counter
    print(Counter((e['accion'], e.get('motivo', '')) for e in plan.values()))
    print('atlas a escalar:', sum(1 for e in plan.values() if e['atlas'] and e['accion'] != 'omitir'))


if __name__ == '__main__':
    main()
