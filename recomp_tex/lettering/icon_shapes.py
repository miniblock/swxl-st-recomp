"""Iconos redondos con palabra (WEAPON, HORSE...): anade su forma a <formas.pkl> y sus datos a rotulos.pkl. icon_shapes.py <formas.pkl|-> <hoja.png>"""
import sys,os,pickle; from pathlib import Path
A=sys.argv[1:]; sys.argv=['x']; sys.path.insert(0,'recomp_tex/letras')
import numpy as np, rotulos_formas as r; from PIL import Image; from rehacer import abrir,leer; from claves import *; from scipy.ndimage import label
M={i:abrir(Path(f'static-recomp/discos/{i}.iso').resolve()) for i in('SW-XL','SW1')}
xl=M['SW-XL']; F={0x608ba60:'WEAPON',0x608c7a0:'HORSE',0x608d4e0:'RANGED',0x608e220:'SPEED',0x608ef60:'SKILL',0x57971a0:'SWORD SPEAR NAGINATA HORSE RANGED'}; L=[l for l in r.L if l[8][0]!=3]; S=pickle.load(open(A[0],'rb')) if A[0]!='-' else {}; S={i:q for i,q in S.items() if i<len(L)}; prev=[]
for n,(o,t) in enumerate(F.items()):
    w,h=struct.unpack_from('<HH',xl,o+36); im,hs=struct.unpack_from('<IH',xl,o+24); d=xl[o:o+16+hs+im+1024]; en=[(i,p) for i,m in M.items() for p in [m.find(d[16:])-16] if p>0]
    a,p=leer(xl,o); z=np.ascontiguousarray(p[0][a]).view('u1').reshape(h,w,4); v=z[...,:3].max(2)/150.*(z[...,3]/255.)+(1-z[...,3]/255.); ink=np.clip((.75-v)/.5,0,1); ink[:32]=0; N=[]; cov=np.zeros((h*8,w*8))
    for j,s in enumerate(t.split()):
        q=np.zeros_like(ink); X=slice(j*48,j*48+48); q[:,X]=ink[:,X]
        k,c=label(q>.3); 
        for g in range(1,c+1):      # parts of the drawing: they come from above the word
            ys,xs=np.nonzero(k==g)
            if len(ys)<4 or (ys.min()==32 and ys.max()<38): q[k==g]=0
        q=np.where(k>0,q,np.minimum(q,.3)); nn,cc=r.ajustar(q[:,X],s,r.F['H'][0],(0,.06,.12)); N.append((float(nn[0]),s,[round(float(v),3) for v in nn[1:]])); cov[:,j*384:j*384+384]=np.maximum(cov[:,j*384:j*384+384],cc); prev.append((z[:,X],q[:,X],cc))
    print(t,en,N); d4=r.dist(cov).reshape(h*4,2,w*4,2).mean((1,3)); y0=31; i=len(L); L.append((t,'H',w,h,a,{},en,True,(3,n)))
    S[i]=dict(id=(3,n),t=t,min=min(q[0] for q in N),med=0,N=N,modo='icono',caja=(0,y0,w,h),d=np.clip(128+d4*24,0,255).round().astype('uint8')[y0*4:])
im=Image.new('RGB',(len(prev)*200,600),(70,75,90))
for j,(z,q,c) in enumerate(prev):
    e=Image.fromarray(z.copy()).resize((192,192),0); im.paste(e,(j*200,0),e); im.paste(Image.fromarray((q*255).astype('u1')).resize((192,192),0),(j*200,200)); e=Image.fromarray(r.ns['pintar'](z,c)); im.paste(e,(j*200,400),e)
im.save(A[1])
if A[0]!='-': pickle.dump(S,open(A[0],'wb')); pickle.dump(L,open('recomp_tex/lettering/rotulos.pkl','wb'))
