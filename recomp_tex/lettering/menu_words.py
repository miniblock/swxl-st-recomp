"""Redibuja en HD (4x) los rotulos de menu: menu_words.py <carpeta nueva> <volcado> [hojas|sueltos|todo]
La forma sale de la fuente ajustada a la tinta original; color, borde y sombra, del original (notas18/rotulos.py)."""
import sys, os, json; from pathlib import Path
R=Path(__file__).resolve().parents[2]; os.chdir(R)
import numpy as np; from PIL import Image
src=open('recomp_tex/notas18/rotulos.py',encoding='utf8').read().replace("shutil.rmtree(O,ignore_errors=True); O.mkdir();","")
ns={'__name__':'r'}; exec(compile(src,'rotulos','exec'),ns); ajustar,pintar,tinta=ns['ajustar'],ns['pintar'],ns['tinta']
exec('def huella'+open('recomp_tex/signatures.py',encoding='utf-8').read().split('def huella')[1].split('for carpeta')[0],globals())
B,H,Z,P,M=ns['BK'],ns['HG'],ns['HZ'],ns['PF'],ns['g']('12-M*'); INC=(.12,.18,.24)
O=Path(sys.argv[1]); V=Path(sys.argv[2]); QUE=sys.argv[3] if len(sys.argv)>3 else 'todo'; O.mkdir(parents=True); idx=[]; chk=[]; notas=[]
def lee(p): return np.ascontiguousarray(np.asarray(Image.open(p).convert('RGBA'))).copy()
def guarda(k,a,hd,comprueba=True):
    Image.fromarray(hd).save(O/f'{k}.png',optimize=True); idx.append(f"{k}\t{a.shape[1]}\t{a.shape[0]}\t0\t0\t{k}.png")
    if comprueba: chk.append(f"{k}\t{a.shape[0]}\t{huella(np.ascontiguousarray(a).view('<u4')):016x}")
def grande(a): return np.asarray(Image.fromarray(a).resize((a.shape[1]*4,a.shape[0]*4),Image.LANCZOS)).copy()
# menu sheet: each line is a strip, with its words and where each one is
def H_(y0,y1,s,sh): return [(y0,y1,sh,s)]
MEN=[
 (1,29,B,INC,'VICTORY 1 61 CONDITION 62 141 WEAPONS 147 248 ITEMS 258 334 BODYGUARDS 346 491 BODYGUARD 498 612 ORDERS 613 690 EXIT 697 771 SAVE 779 851'),
 (33,60,B,INC,'DEFEAT 1 57 CONDITION 58 136'),
 (41,60,H,(0,.06,.12),'RANGED 145 196 ATK 201 228 RANGED 233 284 DEF 289 316 HORSE 321 364 ATK 369 396 HORSE 401 444 DEF 449 476 AGILITY 481 540 JUMP 546 580 MUSOU 585 628 CHARGE 633 684 ATTACK 689 740 RANGE 745 788 LUCK 794 829 ELEMENT 834 892 EXP 898 927 CLASS 929 972'),
 (65,83,H,(0,.06,.12),'ATTACK 1 52 MORALE 57 102 TROOPS 106 150 LIFE 154 188'),
 (85,104,H,(0,.06,.12),'RANK 1 36 TITLE 42 84 MUSOU 89 132 DEFENSE 137 192'),
 (66,87,B,INC,'REPORTS 194 265 MISSION 274 341 IMPORTANT 354 443 RANK 525 576 EXP 581 620 TITLE 621 672 WEAPON 678 754 ITEM 755 803 BODYGUARDS 804 911'),
 (67,94,B,INC,'No 919 955 Item 959 1018'),
 (124,142,B,INC,'NONE 978 1022'),
 (149,173,B,INC,'UNIT 650 700 NUMBER 704 782 CLASS 787 855 COLOR 860 933 ORDERS 939 1014'),
 (176,195,H,(.12,.18,.24,.3,.36),'STORY 221 279 MODE 284 331 FREE 336 382 MODE 388 435 SURVIVAL 441 512 MODE 516 555 VS 557 583 MODE 588 635 CHALLENGE 640 720 MODE 724 763 2P 770 794 WAITING 796 860 2P 864 887 PRESS 890 937 START 941 988'),
 (201,229,B,INC,'LOADING 298 428 STORY 440 529'),
 (202,226,B,INC,'MEMBERS 543 634'),
 (202,221,H,(0,.06,.12),'OFFICERS 638 705 SPEED 709 753 POWER 757 800'),
 (202,221,B,(0,.03),'TIME 804 859 LEFT 865 918'),
 (226,244,H,(0,.06,.12),'SKILL 638 681 POINTS 685 737 BASE 741 775 ATTACK 777 826'),
 (226,244,B,(0,.03),'Castle 830 880 Field 888 928'),
 (207,226,B,INC,'NO 116 142 WEAPON 144 213'),
]
HUD=[(188,217,B,INC,'YES 13 67'),(218,246,B,INC,'NO 18 61')]
def palabras(s): t=s.split(); return [(t[i],int(t[i+1]),int(t[i+2])) for i in range(0,len(t),3)]
def formas(ref,lineas,modo='claro'):
    r=[]
    for y0,y1,fu,sh,s in lineas:
        w=palabras(s); x0=max(0,min(p[1] for p in w)-4); x1=min(ref.shape[1],max(p[2] for p in w)+4); z=ref[y0:y1,x0:x1]; ink=tinta(z,modo); cov=np.zeros((ink.shape[0]*8,ink.shape[1]*8))
        for t,a,b in w:
            q=np.zeros_like(ink); q[:,a-x0:b-x0]=ink[:,a-x0:b-x0]; q[q<.12]=0; n,c=ajustar(q,t,fu,sh); notas.append((round(float(n[0]),3),t,[round(float(v),3) for v in n[1:]])); cov=np.maximum(cov,c)
        r.append((x0,y0,x1,y1,cov)); print(s[:40],[n[0] for n in notas[-len(w):]],flush=True)
    return r
def molde(nombre,w,h,f):   # what the launcher needs: distance to the edge of the letters (128 = edge, 24 per texel), and the strips
    d=np.full((h*4,w*4),255,'uint8'); filas=[]
    for x0,y0,x1,y1,c in f:
        q=ns['dist'](c); q=q.reshape(q.shape[0]//2,2,-1,2).mean((1,3)); d[y0*4:y1*4,x0*4:x1*4]=np.minimum(d[y0*4:y1*4,x0*4:x1*4],np.clip(128+q*24,0,255).round().astype('uint8')); filas.append(f'{nombre}\t{x0}\t{y0}\t{x1}\t{y1}')
    Image.fromarray(d).save(O/f'words-{nombre}.png',optimize=True)
    with open(O/'words.tsv','a',newline='') as g: g.write('\n'.join(filas)+'\n')
def paleta(ind,pal,a):
    q=a.view('<u4')[...,0]
    for k in range(len(pal)):
        v=pal[k].astype('<u4'); z=np.ascontiguousarray(v[ind]).view('u1').reshape(*ind.shape,4)
        if (np.abs(z[...,:3].astype(int)-a[...,:3]).max()<=1): return k
def hojas():
    from collections import defaultdict
    hud,men=np.load('recomp_tex/notas21/hud.npy'),np.load('recomp_tex/notas21/men.npy'); hoy={l.split('\t')[0] for l in open('static-recomp/texturas/textures_index_xbox.tsv') if l[0]!='#'}
    def variantes(ind):
        r=[]
        for p in sorted(V.glob('*.png')):
            with Image.open(p) as im:
                if im.size!=ind.shape[::-1]: continue
            a=lee(p); q=a.view('<u4')[...,0]; lut=np.zeros(256,'<u4'); lut[ind.ravel()]=q.ravel()
            if (lut[ind]==q).mean()>.97 and len(np.unique(lut))>3: r.append((p.stem,a))
        return r
    pal=np.load('recomp_tex/notas21/men_pal.npy'); ref=np.ascontiguousarray(pal[0][men].astype('<u4')).view(np.uint8).reshape(*men.shape,4).copy(); ref[...,3]=255
    f=formas(ref,MEN)
    molde('menu',1024,256,f); claves=[]
    for k,a in variantes(men):
        claves.append(f'{k}:4:{paleta(men,pal,a)}')
        hd=grande(a)
        for x0,y0,x1,y1,c in f: hd[y0*4:y1*4,x0*4:x1*4]=pintar(a[y0:y1,x0:x1],c)
        guarda(k,a,hd)
    pal=np.load('recomp_tex/notas21/hud_pal.npy'); ref=np.ascontiguousarray(pal[0][hud].astype('<u4')).view(np.uint8).reshape(*hud.shape,4).copy()
    f=formas(ref,HUD); filas=[' !"#$%&\'','()*+,-./','01234567','89:;<=>?','@ABCDEFG','HIJKLMNO','PQRSTUVW','XYZ[\\]^_']
    for r,s in enumerate(filas):
        z=ref[r*16:r*16+16,:128]; ink=tinta(z); cov=np.zeros((128,1024))
        for c,ch in enumerate(s):
            q=ink[:,c*16:c*16+16]
            if ch==' ' or q.max()<.5: continue
            n,k=ajustar(q,ch,Z,(0,),(0,1)); cov[:,c*128:c*128+128]=k
        f.append((0,r*16,128,r*16+16,cov))
    molde('hud',512,256,f)
    for k,a in variantes(hud):
        if k in hoy: continue
        claves.append(f'{k}:3:{paleta(hud,pal,a)}')
        hd=grande(a)
        for x0,y0,x1,y1,c in f: hd[y0*4:y1*4,x0*4:x1*4]=pintar(a[y0:y1,x0:x1],c)
        guarda(k,a,hd)
    print('WordSheets',' '.join(claves))
if QUE in('hojas','todo'): hojas()
if QUE in('sueltos','todo') and Path('recomp_tex/lettering/rotulos_sueltos.json').exists():
    for g in json.load(open('recomp_tex/lettering/rotulos_sueltos.json',encoding='utf8')):
        fu={'B':B,'H':H,'P':P,'M':M}[g['f']]; c=None
        for k in g['k']:
            a=lee(V/f'{k}.png'); ys,xs=np.nonzero(a[...,3]); y1,x1=ys.max()+1,xs.max()+1; z=a[:y1,:x1]
            if c is None:
                ref=lee(V/f"{g['ref']}.png")[:y1,:x1] if 'ref' in g else z; ink=tinta(ref,g.get('m','claro')); X=np.nonzero(ink.max(0)>.3)[0]
                pass
                W=g['t'].split(' '); lo,hi=X[0],X[-1]+1; h=sorted(((b-a_,a_+1,b) for a_,b in zip(X,X[1:]) if b-a_>1),reverse=True)[:len(W)-1]; h=sorted((p,q) for _,p,q in h); lim=[(lo,h[0][0] if h else hi)]+[(h[i][1],h[i+1][0] if i+1<len(h) else hi) for i in range(len(h))]
                c=np.zeros((y1*8,x1*8))
                for t,(p,q) in zip(W,lim): e=np.zeros_like(ink); e[:,p:q]=ink[:,p:q]; n,cc=ajustar(e,t,fu,tuple(g.get('i',INC))); notas.append((round(float(n[0]),3),t,[round(float(v),3) for v in n[1:]])); c=np.maximum(c,cc)
                print(g['t'],notas[-len(W):],flush=True)
            hd=np.zeros((a.shape[0]*4,a.shape[1]*4,4),'uint8'); hd[:y1*4,:x1*4]=pintar(z,c); guarda(k,a,hd,False)
(O/'index.tsv').write_text('\n'.join(idx)+'\n'); (O/'check.tsv').write_text('\n'.join(chk)+'\n'); notas.sort(key=lambda t:t[0]); print('peores',notas[:14]); print(len(idx),'texturas',sum(p.stat().st_size for p in O.glob('*.png'))//1024,'KB')
