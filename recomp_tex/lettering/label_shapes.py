"""Forma en HD de cada rotulo suelto: label_shapes.py <salida.pkl> [cuantos]   (lee rotulos.pkl, de merge_texts.py)"""
import sys,os,pickle; from pathlib import Path
R_=Path(__file__).resolve().parents[2]; os.chdir(R_); os.environ['OMP_NUM_THREADS']='1'
import numpy as np
src=open('recomp_tex/notas18/rotulos.py',encoding='utf8').read().replace("shutil.rmtree(O,ignore_errors=True); O.mkdir();","")
if os.environ.get('SEGUNDO'): src=src.replace('(-.09,-.06,-.03,0,.03,.06,.09)','(-.24,-.21,-.18,-.15,-.12,-.09,-.06,-.03,0,.03,.06,.09,.13,.17,.21)')
ns={'__name__':'r'}; exec(compile(src,'rotulos','exec'),ns); ajustar,tinta,dist=ns['ajustar'],ns['tinta'],ns['dist']
F={'B':(ns['BK'],(.12,.18,.24,.32,.38)+((.46,.54,.62,.7) if os.environ.get('SEGUNDO') else ())),'U':(ns['BK'],(0,)),'H':(ns['HG'],(0,.06,.12)),'P':(ns['PF'],(-.03,.03,.12,.2)),'M':(ns['g']('12-M*'),(0,.06,.12)),'F':('recomp_tex/notas17/libres/LF500.ttf',(0,))}
def tintas(z):
    r={}; a=z[...,3].astype(float)/255; c=z[...,:3].astype(float)
    for m in('claro','nucleo','oscuro'):
        try: r[m]=tinta(z,m)
        except Exception: pass
    v=c.max(2)*a; s=np.percentile(v[a>.3],99) if (a>.3).any() else 1; r['brillo']=np.clip((v/max(s,1)-.45)/.5,0,1)
    r['suave']=np.clip((v/max(s,1)-.2)/.6,0,1)
    # letters darker than the ring of light around them
    u=v/max(s,1)
    for m,cor in(('anillo',.62),('anillo2',.45),('anillo3',.3),('anillo4',.8),('anillo5',.9)):
        den=~ns['fuera'](u<cor); k=u[den&(u<cor)]
        if len(k)>30: lo=np.percentile(k,30); q=np.clip((1-(u-lo)/max(1-lo,.1))/.8,0,1)*den; r[m]=ns['limpia'](q)
    l=c.max(2); n=l[a>.15]
    if len(n)>30:   # dark letters on a flat light glow
        lo,hi=np.percentile(n,(4,60))
        if hi-lo>40: r['crudo']=np.clip(((hi-l)/(hi-lo)-.12)/.76,0,1)*(a>.15)*ns['fuera'](~((a>.15)&(l>lo+.8*(hi-lo))))*0+np.clip(((hi-l)/(hi-lo)-.12)/.76,0,1)*(~ns['fuera']((a<=.15)|(l<lo+.55*(hi-lo))))
    osc=(l<70)&(a>.5); r['centro']=ns['limpia'](np.clip((l/255-.17)/.3,0,1)*~ns['fuera'](~osc))   # light letter, dark line, light glow
    mx=np.maximum(np.percentile(v,98.5,axis=1),.3*s)[:,None]; r['fila']=np.clip((v/mx-.3)/.55,0,1)
    return {m:q for m,q in r.items() if q.max()>.5}
def cortes(ink,ws,sh,path):
    n=len(ws)
    H,W=ink.shape; X=np.arange(W)[None]+sh*(np.arange(H)[:,None]-H*.6); p=np.zeros(W*2+40); np.maximum.at(p,(np.round(X*2)+20).astype(int).ravel(),ink.ravel()); p=np.maximum(p[:-1],p[1:])
    x=np.nonzero(p>.35)[0]
    if len(x)<2: return None
    g=[(b-a,a,b) for a,b in zip(x,x[1:]) if b-a>1]
    if len(g)<n-1: return None
    fo=ns['ImageFont'].truetype(path,100); T=' '.join(ws); tot=fo.getlength(T); el=[]; k=0
    for w_ in ws[:-1]:   # where the font would leave each space
        k+=len(w_); e_=x[0]+(x[-1]-x[0])*(fo.getlength(T[:k])+fo.getlength(' ')/2)/tot; k+=1
        q=max((h for h in g if h not in el and (not el or h[1]>el[-1][1])),key=lambda h:h[0]-abs((h[1]+h[2])/2-e_)*.22,default=None)
        if q is None: return None
        el.append(q)
    g=el
    e=[-1e9]+[((a+b)/2-20)/2 for _,a,b in sorted(g,key=lambda t:t[1])]+[1e9]; return [(X>=a)&(X<b) for a,b in zip(e,e[1:])]
def letras(q,w,path,shs,n):   # a word whose letters have widths or gaps of their own: each one is fitted alone
    H,W=q.shape
    for sh in(n[1],.18,.12,0):
        X=np.arange(W)[None]+sh*(np.arange(H)[:,None]-H*.6); p=np.zeros(W*2+80); np.maximum.at(p,(np.round(X*2)+40).astype(int).ravel(),q.ravel()); p=np.maximum(p[:-1],p[1:])
        for t in(.3,.45,.6):
            x=np.nonzero(p>t)[0]; g=[(a,b) for a,b in zip(x,x[1:]) if b-a>1]
            if len(g)!=len(w)-1: continue
            e=[-1e9]+[((a+b)/2-40)/2 for a,b in g]+[1e9]; cov=np.zeros((H*8,W*8)); N=[]
            for ch,a,b in zip(w,e,e[1:]):
                k,c=ajustar(q*((X>=a)&(X<b)),ch,path,(n[1],) if ch.isdigit() else shs[:3]); N.append(float(k[0])); cov=np.maximum(cov,c)
            z=cov.reshape(H,8,W,8).mean((1,3)); return float((z*q).sum()/np.sqrt((z*z).sum()*(q*q).sum())),cov
def afina(q,c,k):   # letters set by hand: slides them sideways, a little each, along their slant
    H,W=q.shape; Y=np.arange(H*8)/8-H*.6; xs=np.nonzero(q.max(0)>.3)[0]; best=(-1,c)
    for sl in(.12,.2,.28):
        K=np.linspace(xs[0]-1,xs[-1]+1,k+1); D=np.zeros(k+1); X=np.arange(W*8)/8
        def pon(D):
            o=np.empty_like(c)
            for y in range(H*8): u=X+sl*Y[y]; o[y]=np.interp(X+np.interp(u,K,D),X,c[y])
            return o
        def nota(o): z=o.reshape(H,8,W,8).mean((1,3)); return float((z*q).sum()/np.sqrt((z*z).sum()*(q*q).sum()))
        b=nota(c)
        for paso in(1,.5,.25,.12):
            for _ in range(2):
                for j in range(k+1):
                    for g in(-paso,paso):
                        E=D.copy(); E[j]+=g; v=nota(pon(E))
                        if v>b+1e-5: b,D=v,E
        if b>best[0]: best=(b,pon(D))
    return best
def ensaya(ink,t,f,fino=True):
    path,shs=F[f]; ws=t.split(' '); ms=cortes(ink,ws,shs[len(shs)//2] if f!='B' else .2,path)
    if ms is None:
        if not SEG: return None
        ws,ms=[t],[np.ones(ink.shape,bool)]
    H,W=ink.shape; cov=np.zeros((H*8,W*8)); N=[]
    for w,m in zip(ws,ms):
        q=ink*m; xs=np.nonzero(q.max(0)>.3)[0]
        if not len(xs) or q.max()<.46: return None
        a,b=max(0,xs[0]-3),min(W,xs[-1]+4); q=q[:,a:b]
        if fino: n,c=ajustar(q,w,path,shs)
        else: n,c=ajustar(q,w,path,shs[1:2] if len(shs)>1 else shs,(2,))
        if fino and n[0]<.93 and len(w)>1:
            try: k=letras(q,w,path,shs,n)
            except Exception: k=None
            if k and k[0]>n[0]+.01: n=(k[0],*n[1:]); c=k[1]
        if fino and SEG and n[0]<.95 and len(w)>1:
            k=afina(q,c,len(w))
            if k[0]>n[0]+.004: n=(k[0],*n[1:]); c=k[1]
        N.append((float(n[0]),w,[round(float(v),3) for v in n[1:]])); cov[:,a*8:b*8]=np.maximum(cov[:,a*8:b*8],c)
    return min(x[0] for x in N),sum(x[0]*len(x[1]) for x in N)/sum(len(x[1]) for x in N),N,cov
def uno(i):
    t,f,w,h,a,pal,en,ocho,ident=L[i]; best=None
    ps=list(pal.values()); z0=[np.ascontiguousarray(p[a]).view('u1').reshape(h,w,4) for p in ps]
    # palette with the most contrast
    z=max(z0,key=lambda z:float((z[...,:3].max(2)*(z[...,3]/255.)).std()))
    c=[]
    fz=os.environ.get('FORZAR')
    for m,ink in tintas(z).items():
        if fz and m!=fz: continue
        try: r=ensaya(ink,t.split(' ')[0] if False else t,f,False)
        except Exception: r=None
        if r: c.append((r[1],m,ink))
    if f=='M':   # VS: black letters inside a thin white line, on a dark disc
        from scipy.ndimage import label
        n_,k_=label(z[...,:3].max(2)<40); bo=set(np.r_[n_[0],n_[-1],n_[:,0],n_[:,-1]]); sz=np.bincount(n_.ravel()); g_=sorted((q for q in range(1,k_+1) if q not in bo),key=lambda q:-sz[q])[:2]; print('VS',sz[g_],flush=True); ink=np.isin(n_,g_).astype(float); c=[(1,'negro',ink)]
    c.sort(key=lambda q:-q[0])
    for _,m,ink in c[:4 if SEG else 2 if len(c)>1 and c[0][0]-c[1][0]<.03 else 1]:
        try: r=ensaya(ink,t,f)
        except Exception: r=None
        if r and (best is None or r[1]>best[1]): best=(*r,m)
    if best is None: return i,None
    mn,md,N,cov,m=best; ys=np.nonzero((cov>.5).any(1))[0]//8; xs=np.nonzero((cov>.5).any(0))[0]//8; x0,x1,y0,y1=max(0,xs[0]-4),min(w,xs[-1]+5),max(0,ys[0]-4),min(h,ys[-1]+5)
    d=dist(cov); d=d.reshape(h*4,2,w*4,2).mean((1,3)); d=np.clip(128+d*24,0,255).round().astype('uint8')[y0*4:y1*4,x0*4:x1*4]
    return i,dict(id=ident,t=t,min=mn,med=md,N=N,modo=m,caja=(x0,y0,x1,y1),d=d)
SEG=os.environ.get('SEGUNDO')
L=pickle.load(open('recomp_tex/lettering/rotulos.pkl','rb'))
if __name__=='__main__':
    from multiprocessing import Pool; import time
    SOLO=eval(sys.argv[3]) if len(sys.argv)>3 else None; n=int(sys.argv[2]) if len(sys.argv)>2 else 0; idx=[i for i in range(len(L)) if L[i][8] in SOLO] if SOLO else list(range(len(L)))[::max(1,len(L)//n)] if n else range(len(L)); s=time.time(); S={}
    with Pool(11) as p:
        for i,r in p.imap_unordered(uno,idx,chunksize=1): S[i]=r
    print(len(S),'en',round(time.time()-s),'s; sin forma',[(L[i][8],L[i][0]) for i,r in S.items() if r is None])
    q=sorted((round(r['min'],3),L[i][8],r['t'],r['modo']) for i,r in S.items() if r); print('peores',q[:45]); print('percentiles',np.percentile([x[0] for x in q],(5,25,50,75)))
    pickle.dump(S,open(sys.argv[1],'wb'))
