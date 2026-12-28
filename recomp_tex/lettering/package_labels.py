"""Formas de label_shapes.py -> piezas del ZIP: package_labels.py <formas.pkl> <carpeta nueva> [minimo]
labels-<n>.png: distancia al borde (128 = borde, 24 por texel, 4x). labels.tsv: 'L' rotulo pagina px py x0 y0 x1 y1 w h; 'K' clave rotulo disco posicion paleta"""
import sys,os,pickle; from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2]); sys.path[:0]=['recomp_tex/letras','recomp_tex/notas16']
import numpy as np; from PIL import Image
from label_keys import *; from rehacer import abrir,CSM1
S=pickle.load(open(sys.argv[1],'rb')); L=pickle.load(open('recomp_tex/lettering/rotulos.pkl','rb')); O=Path(sys.argv[2]); O.mkdir(parents=True); MIN=float(sys.argv[3]) if len(sys.argv)>3 else .88
M={i:abrir(Path(f'static-recomp/discos/{i}.iso').resolve()) for i in('SW-XL','SW1')}; W,HM=2624,4096
ok=sorted((i for i,r in S.items() if r and r['min']>=MIN),key=lambda i:-S[i]['d'].shape[0]); fuera=[(S[i]['id'],S[i]['t'],round(S[i]['min'],3)) if S[i] else L[i][0] for i in S if i not in ok]
pag=[]; x=y=h=0; cur=np.full((HM,W),255,'u1'); rows=[]; K={}
for n,i in enumerate(ok):
    r=S[i]; d=r['d']; H,A=d.shape
    if A>W: raise SystemExit(('ancho',r['t']))
    if x+A>W: x=0; y+=h; h=0
    if y+H>HM: pag.append(cur); cur=np.full((HM,W),255,'u1'); x=y=h=0
    cur[y:y+H,x:x+A]=d; t,f,w,hh,a,pal,en,ocho,_=L[i]; rows.append('\t'.join(map(str,('L',n,len(pag),x,y,*r['caja'],w,hh)))); x+=A; h=max(h,H)
    for iso,o in en:
        m=M[iso]; cs,im,hs=struct.unpack_from('<IIH',m,o+20); d8=bytes(m[o+16+hs:o+16+hs+im]); c=256 if ocho else 16; P=np.frombuffer(m[o+16+hs+im:o+16+hs+im+cs//(c*4)*c*4],'<u4').reshape(-1,c)
        bs=[rotulo(d8,w,hh)]+([content_key(d8)] if w&(w-1)==0 and hh&(hh-1)==0 else [])
        for j,p in enumerate(P):
            for b in bs: K.setdefault(f'{con_paleta(b,p[CSM1] if ocho else p):016x}',f'{n}\t{"xl" if iso=="SW-XL" else "sw1"}\t{o:x}\t{j}')
pag.append(cur[:max(4,(y+h+3)//4*4)])
for n,p in enumerate(pag): Image.fromarray(p).save(O/f'labels-{n}.png',optimize=True)
(O/'labels.tsv').write_bytes(('\n'.join(rows+[f'K\t{k}\t{v}' for k,v in K.items()])+'\n').encode())
print(len(ok),'rotulos',len(K),'claves',len(pag),'paginas',sum(p.stat().st_size for p in O.iterdir())>>10,'KB; HD',sum(16*4*L[ok[int(v.split(chr(9))[0])]][2]*L[ok[int(v.split(chr(9))[0])]][3] for v in K.values())>>20,'MB en RAM'); print('fuera',len(fuera),fuera)
