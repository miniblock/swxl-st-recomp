"""Une las imagenes de rotulos del disco con sus textos -> recomp_tex/lettering/rotulos.pkl  [(texto, letra, w, h, indices, {clave: paleta}, [(iso, posicion)], ocho_bits)]"""
import pickle,sys
T={}
for l in open('recomp_tex/lettering/rotulos_textos.txt',encoding='utf-8-sig'):
    l=l.rstrip('\n')
    if l.startswith('@@'): s=int(l[2:]); continue
    if not l or l[0]=='#': continue
    n,r=l.split(' ',1); f='B'
    if r[1:2]==' ' and r[0] in 'HPMFU': f,r=r[0],r[2:]
    for i,t in enumerate(r.split('|')): assert (s,int(n)+i) not in T,(s,n,t); T[s,int(n)+i]=(t,f)
R=[]
for s,(u,o) in enumerate((('rot_disco','orden'),('rot_disco2b','orden2')),1):
    U,O=[pickle.load(open(f'recomp_tex/notas21/{x}.pkl','rb')) for x in(u,o)]
    for i,k in enumerate(O):
        if (s,i) in T: v=U[k]; R.append((*T[s,i],v['w'],v['h'],v['a'],v['pal'],v['en'],v.get('ocho',False),(s,i)))
    print(s,len(O),'sin texto',[i for i in range(len(O)) if (s,i) not in T],'fuera',[i for a,i in T if a==s and i>=len(O)])
pickle.dump(R,open('recomp_tex/lettering/rotulos.pkl','wb')); print(len(R),sum(len(r[5]) for r in R))
print([(r[8],r[0],len(r[0])/((r[4]>0).any(0).sum())) for r in sorted(R,key=lambda r:len(r[0])/((r[4]>0).any(0).sum()))][-6:])
