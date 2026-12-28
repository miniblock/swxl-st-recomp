"""Recetas: describen cada archivo derivado del juego como trozos de la ISO del usuario (posicion y largo), ceros y bytes propios (los parches).
Uso: python recipes.py <salida.txt>. Falla si un archivo que no es un programa parcheado necesita bytes que no estan en el disco."""
import sys, hashlib, os, struct
import numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[2]; P=R/'ps2-native-recomp/games'; S=R/'static-recomp'
ISO={'sw1':S/'discos/SW1.iso','xl':S/'discos/SW-XL.iso'}
# programa de arranque y zona con los modulos de codigo, por juego
def raiz(iso):
    f=open(iso,'rb'); f.seek(16*2048); v=f.read(2048); at,n=struct.unpack_from('<I',v,158)[0],struct.unpack_from('<I',v,166)[0]; f.seek(at*2048); d=f.read(n); i=0; r={}
    while i<len(d):
        l=d[i]
        if not l: i=(i//2048+1)*2048; continue
        r[d[i+33:i+33+d[i+32]].decode('latin1').split(';')[0]]=(struct.unpack_from('<I',d,i+2)[0]*2048,struct.unpack_from('<I',d,i+10)[0]); i+=l
    return r
def fuentes(g):
    prog={'sw1':'SLUS_208.78','xl':'SLUS_210.80'}[g]; at,n=raiz(ISO[g])[prog]; f=open(ISO[g],'rb'); f.seek(at); r=[(at,f.read(n))]
    if g=='xl': f.seek(0x3c00000); r.append((0x3c00000,f.read(0x2c00000)))
    return r
class Zona:
    """Un trozo de la ISO con indice de cada palabra doble alineada a 4."""
    def __init__(s,base,b):
        s.base,s.b=base,b; n=len(b)//4-1; w=np.frombuffer(b,'<u4',n+1).astype(np.uint64); k=w[:-1]|(w[1:]<<np.uint64(32)); s.orden=np.argsort(k,kind='stable'); s.k=k[s.orden]
    def busca(s,clave,tope=64):
        i,j=np.searchsorted(s.k,clave,'left'),np.searchsorted(s.k,clave,'right'); return [int(x)*4 for x in s.orden[i:min(j,i+tope)]]
def largo(b,q,t,p):
    m=min(len(b)-q,len(t)-p); n=0; paso=65536
    while n<m:
        s=min(paso,m-n)
        if t[p+n:p+n+s]==b[q+n:q+n+s]: n+=s
        elif s==1: break
        else: paso=max(1,s//2)
    return n
def receta(t,zs):
    ops=[]; p=0; lit=bytearray(); ult=None
    def suelta():
        if lit: ops.append(('L',bytes(lit))); lit.clear()
    while p<len(t):
        z=p
        while z<len(t) and t[z]==0: z+=1
        if z-p>=16 or z==len(t) and z>p: suelta(); ops.append(('Z',z-p)); p=z; continue
        mejor=(0,0)
        if ult: # el mismo sitio que sigue al ultimo trozo copiado
            zo,q0,p0=ult; q=q0+p-p0
            if 0<=q<len(zo.b): mejor=max(mejor,(largo(zo.b,q,t,p),0)); sitio=(zo,q)
        if mejor[0]<64 and p%4==0 and p+8<=len(t):
            c=np.uint64(int.from_bytes(t[p:p+8],'little'))
            for zo in zs:
                for q in zo.busca(c):
                    n=largo(zo.b,q,t,p)
                    if n>mejor[0]: mejor=(n,1); sitio=(zo,q)
        if mejor[0]>=8: suelta(); ops.append(('C',sitio[0].base+sitio[1],mejor[0])); ult=(sitio[0],sitio[1],p); p+=mejor[0]
        else: lit.append(t[p]); p+=1
    suelta(); return ops
def arma(ops,zs):
    r=bytearray()
    for o in ops:
        if o[0]=='C': z=next(z for z in zs if z.base<=o[1]<z.base+len(z.b)); r+=z.b[o[1]-z.base:o[1]-z.base+o[2]]
        else: r+=bytes(o[1]) if o[0]=='Z' else o[1]
    return bytes(r)
def main():
    out=[]; total={}
    def pon(g,rel,t,parche,fs):
        ops=receta(t,fs)
        if rel.startswith('overlays/'): # restos de la memoria en marcha, no codigo: en cero la traduccion sale igual
            ops=[('Z',len(o[1])) if o[0]=='L' else o for o in ops]; t=arma(ops,fs)
        lit=sum(len(o[1]) for o in ops if o[0]=='L'); total.setdefault((g,rel.split('/')[0] if not parche else rel),[0,0,0]); e=total[(g,rel.split('/')[0] if not parche else rel)]; e[0]+=1; e[1]+=len(t); e[2]+=lit
        out.append(f'F\t{g}\t{rel}\t{len(t)}\t{hashlib.sha256(t).hexdigest()}')
        for o in ops: out.append({'C':lambda:f'C\t{o[1]:x}\t{o[2]:x}','Z':lambda:f'Z\t{o[1]:x}','L':lambda:'L\t'+o[1].hex()}[o[0]]())
        return lit
    malos=[]
    for g,gg,prog,vs in (('xl','swxl','SLUS_210.80',('16x9','4x3','purgatory')),('sw1','sw1','SLUS_208.78',('16x9','4x3'))):
        fs=[Zona(*x) for x in fuentes(g)]
        for v in vs: pon(g,f'program-{v}/{prog}',(S/f'datos/{g}/programa-{v}/{prog}').read_bytes(),True,fs[:1])
        for d in ('overlays','vu0','vu1'):
            vistos={}
            for base in (P/gg/d,S/f'datos/{g}/{d}'):
                for f in sorted(base.glob('*.bin')): vistos.setdefault(f.name,f)
            for n,f in sorted(vistos.items()):
                lit=pon(g,f'{d}/{n}',f.read_bytes(),False,fs)
                if lit: malos.append((g,d,n,lit))
    # las 120 batallas de Purgatory Castle: trozos de cinco batallas de XL y numeros nuestros
    f=open(ISO['xl'],'rb'); f.seek(0x7ffb000); pon('xl','purgatory/tower.bin',(S/'datos/purgatory/torre.bin').read_bytes(),False,[Zona(0x7ffb000,f.read(0x6b800))])
    for k,v in total.items(): print(k,'archivos',v[0],'bytes',v[1],'bytes propios',v[2])
    print('no salen enteros del disco:',malos); Path(sys.argv[1]).write_text('\n'.join(out)+'\n'); print('receta',os.path.getsize(sys.argv[1]),'bytes')
main()
