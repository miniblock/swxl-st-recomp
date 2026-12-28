"""Busca en el paquete cualquier trozo de 32 bytes que exista en las ISOs (a cualquier posicion multiplo de 4). Uso: check_package.py <Setup.exe>"""
import sys,zipfile,io,struct,collections,numpy as np
from pathlib import Path
R=Path(r'C:\projects\swxl-static'); b=open(sys.argv[1],'rb').read(); off,n=struct.unpack('<qq',b[-16:]); z=zipfile.ZipFile(io.BytesIO(b[off:off+n]))
def mix(w): # w: (n,8) u4 -> u8
    h=np.zeros(len(w),np.uint64)
    for i in range(8): h=(h^w[:,i].astype(np.uint64))*np.uint64(0x9E3779B97F4A7C15); h^=h>>np.uint64(29)
    return h
names=[];H=[];I=[]
def meter(name,d):
    d=d[:len(d)//32*32]
    if not d: return
    a=np.frombuffer(d,np.uint8).reshape(-1,32); s=np.sort(a,1); ok=((s[:,1:]!=s[:,:-1]).sum(1)>=9) # al menos 10 valores distintos: descarta relleno y rampas
    v=a.view('<u2'); u=a.view('<u4') # tablas de conteo de cualquier programa
    ok&=((v[:,1:]-v[:,:-1])==(v[:,1:2]-v[:,:1])).mean(1)<.7; ok&=((u[:,1:]-u[:,:-1])==(u[:,1:2]-u[:,:1])).mean(1)<.7
    w=a[ok].copy().view('<u4'); names.append(name); H.append(mix(w)); I.append(np.full(len(w),len(names)-1,np.int32))
for e in z.namelist(): meter(e,z.read(e))
meter('Setup.exe',b[:off])
H=np.concatenate(H); I=np.concatenate(I); o=np.argsort(H); H=H[o]; I=I[o]; print('trozos',len(H))
B=np.zeros(1<<29,np.uint8); k=(H>>np.uint64(32)).astype(np.uint32); np.bitwise_or.at(B,k>>3,(1<<(k&7)).astype(np.uint8))
hits=collections.Counter(); ej={}
for iso in ('SW1.iso','SW-XL.iso'):
    f=open(R/'static-recomp/discos'/iso,'rb'); pos=0; C=1<<25
    while True:
        f.seek(pos); d=f.read(C+28)
        if len(d)<32: break
        d=d[:len(d)//4*4]; w=np.lib.stride_tricks.sliding_window_view(np.frombuffer(d,'<u4'),8)
        h=mix(w); k=(h>>np.uint64(32)).astype(np.uint32); m=np.flatnonzero(B[k>>3]>>(k&7).astype(np.uint8)&1)
        if len(m):
            q=np.searchsorted(H,h[m]); q[q==len(H)]=0; g=H[q]==h[m]
            for i,p in zip(I[q[g]],m[g]): hits[names[i]]+=1; ej.setdefault(names[i],(iso,hex(pos+int(p)*4),bytes(w[p]).hex()))
        pos+=C
print('coincidencias',sum(hits.values()))
for n_,c in hits.most_common(25): print(c,n_,ej[n_])
