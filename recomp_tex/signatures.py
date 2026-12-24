"""textures_check.tsv: huella del contenido completo de cada textura original (picture_hash de gpu.cpp), para no confundir dos con la misma clave.
Uso: python signatures.py [carpeta de texturas]"""
import csv, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'static-recomp/texturas'
# atlas de personaje: las filas 384..511 son restos de otras cargas (ver match_hd.py)
filas = {r['key']: 384 for r in csv.DictReader(open(HERE / 'match_report.tsv', encoding='utf8'), delimiter='\t') if r.get('region') == 'filas_0_383'}


def huella(p):
    v = p.astype('<u4').ravel().astype(np.uint64)
    with np.errstate(over='ignore'):
        v = v + np.arange(1, v.size + 1, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        v = (v ^ (v >> np.uint64(32))) * np.uint64(0xBF58476D1CE4E5B9)
        return int((v ^ (v >> np.uint64(29))).sum(dtype=np.uint64) + np.uint64(v.size))


for carpeta in (OUT, OUT / 'botones_xbox'):
    claves = sorted({l.split('\t')[0] for f in carpeta.glob('textures_index*.tsv') for l in open(f, encoding='utf8') if not l.startswith('#')})
    lineas = ['# clave\tfilas\thuella']
    for k in claves:
        a = np.array(Image.open(HERE / 'dump' / f'{k}.png').convert('RGBA'))
        n = min(filas.get(k, a.shape[0]), a.shape[0])
        lineas.append(f"{k}\t{n}\t{huella(np.ascontiguousarray(a[:n]).view('<u4')):016x}")
    open(carpeta / 'textures_check.tsv', 'w', newline='\n').write('\n'.join(lineas) + '\n')
    print(carpeta.name, len(claves))
