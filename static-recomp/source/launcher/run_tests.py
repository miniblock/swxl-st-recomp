"""End-to-end checks with the real packages: fresh install, HD pack, migration from both old layouts, rollback, interruption, uninstall.
Everything happens in recomp_tex/work/launcher/tests with fictional saves and --test-system. Usage: run_tests.py [package folder]"""
import subprocess,sys,os,shutil,hashlib,zipfile,time,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; O=ROOT/'recomp_tex/work/launcher'; D=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else O/'prueba'
SETUP=D/'Samurai Warriors Setup.exe'; PACK=D/'Samurai Warriors HD Pack.zip'; T=O/'tests'; SYS=T/'system'
SR=ROOT/'static-recomp'; EN=Path(r'C:\sw\sw-static-recomp'); rep=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m,flush=True); rep.append((bool(c),m))
def run(exe,*a,wait=True):
    log=T/'log.txt'; log.unlink(missing_ok=True); t=time.time()
    p=subprocess.Popen([str(exe),*map(str,a),'--log',str(log),'--test-system',str(SYS)],cwd=T)
    if not wait: return p
    r=p.wait(600); return r,(log.read_text(encoding='utf-8') if log.exists() else ''),time.time()-t
def h(p):
    s=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): s.update(b)
    return s.hexdigest()
def snap(r,skip=('save-backups','discs','discos')):
    return {str(p.relative_to(r)):h(p) for p in r.rglob('*') if p.is_file() and p.relative_to(r).parts[0] not in skip}
def put(r,rel,size=3000):
    f=r/rel; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes((('fictional '+rel+' ').encode()*(size//10))[:size]); return h(f)
def link(r,d):
    (r/d).mkdir(parents=True,exist_ok=True)
    for n in ('SW-XL.iso','SW1.iso'): os.link(SR/'discos'/n,r/d/n)
def copy(a,b,ign=()):
    shutil.copytree(a,b,ignore=shutil.ignore_patterns(*ign),dirs_exist_ok=True)
def words(r):
    bad=re.compile(r'ps2|ps5|playstation|memcard|memory.?card|mcd0',re.I)
    names=[str(p.relative_to(r)) for p in r.rglob('*') if bad.search(p.name)]
    texts=[str(p.relative_to(r)) for p in r.rglob('*') if p.is_file() and p.suffix in('.txt','.ini','.tsv','.log') and 'compiler' not in p.parts and p.name not in('migration-notes.txt','last.log') and bad.search(p.read_text(errors='replace'))]
    return names,texts
def tex(r):
    miss=[]
    for i in (r/'textures').rglob('textures_index*.tsv'):
        for l in i.read_text().splitlines():
            if l and l[0]!='#' and not (i.parent/l.split('\t')[5]).exists(): miss.append((i.name,l))
    return miss
shutil.rmtree(T,ignore_errors=True); T.mkdir(parents=True)
# 1. fresh, no pack
A=T/'Fresh install ñ'; r,l,t=run(SETUP,'--update-to',A); ok(r==0,f'fresh install without pack {t:.1f}s {l[:200]!r}')
n,x=words(A); ok(not n and not x,f'no forbidden words in names {n[:5]} or texts {x[:5]}')
ok(not (A/'textures/textures_index.tsv').exists() and not tex(A),'base textures complete, no HD index')
ok({p.name for p in A.iterdir()}<={'bin','data','textures','saves','config.ini','README.txt','Samurai Warriors.exe','samurai.ico','purgatory.ico','installed-files.tsv'},'top level: '+' '.join(sorted(p.name for p in A.iterdir())))
# 2. wrong packs leave everything as it was
before=snap(A); LA=A/'Samurai Warriors.exe'; B=T/'zips'; B.mkdir()
def variant(name,edit):
    with zipfile.ZipFile(PACK) as z,zipfile.ZipFile(B/name,'w') as w:
        lst=z.read('hd-pack.tsv').decode().splitlines(); items=[i for i in z.namelist() if i.endswith('.tsv') and i!='hd-pack.tsv']+[i for i in z.namelist() if i.endswith('.png')][:3]
        head=[s for s in lst if not s.startswith('textures/')]; rows=[s for s in lst if s.split('\t')[0] in items]
        data={i:z.read(i) for i in items}; edit(head,rows,data)
        w.writestr('hd-pack.tsv','\r\n'.join(head+rows))
        for k,v in data.items(): w.writestr(k,v)
def corrupt(h_,r_,d): k=[k for k in d if k.endswith('.png')][0]; b=bytearray(d[k]); b[-20]^=1; d[k]=bytes(b)
def extra(h_,r_,d): d['../evil.txt']=b'x'
def listed(h_,r_,d): d['textures/../../evil.txt']=b'x'; r_.append('textures/../../evil.txt\t1\t'+'-'.join(['00']*32))
def huge(h_,r_,d): r_[2]=r_[2].split('\t')[0]+'\t999999999999\t'+r_[2].split('\t')[2]
def missing(h_,r_,d): d.pop([k for k in d if k.endswith('.png')][0])
def bomb(h_,r_,d): k=[k for k in d if k.endswith('.png')][0]; d[k]=b'\0'*50_000_000
def newer(h_,r_,d): h_[1]='format\t2'
for name,e in dict(corrupt=corrupt,extra=extra,listed=listed,huge=huge,missing=missing,bomb=bomb,newer=newer).items(): variant(name+'.zip',e)
with zipfile.ZipFile(B/'other.zip','w') as w: w.writestr('photo.txt','x')
data=PACK.read_bytes(); (B/'truncated.zip').write_bytes(data[:len(data)//2]); del data
(B/'nozip.zip').write_bytes(b'hello')
for z in sorted(B.glob('*.zip')):
    r,l,t=run(LA,'--root',A,'--add-hd-pack',z); ok(r==1,f'{z.name}: {l[8:].strip()}')
ok(snap(A)==before and not (T/'evil.txt').exists() and not (T.parent/'evil.txt').exists(),'installation identical after every rejected ZIP')
shutil.rmtree(B)
# 3. add the pack later under another name; interrupted first
P=T/'renamed file.zip'; os.link(PACK,P)
r,l,t=run(LA,'--root',A,'--add-hd-pack',P,'--fail-after',700); ok(r==1 and snap(A)==before,'pack failure half way restores the installation')
(A/'config.ini').write_bytes((A/'config.ini').read_bytes().replace(b'HD_TEXTURES=1',b'HD_TEXTURES=0'))
r,l,t=run(LA,'--root',A,'--add-hd-pack',P); ok(r==0 and not tex(A) and b'HD_TEXTURES=1' in (A/'config.ini').read_bytes(),f'pack added later {t:.1f}s {l!r}')
s=snap(A); r,l,t=run(SETUP,'--update-to',A); a=snap(A); ok(r==0 and {k:v for k,v in s.items()}==a,f'update keeps the pack and everything else {t:.1f}s; changed: {[k for k in set(s)|set(a) if s.get(k)!=a.get(k)][:5]}')
run(LA,'--root',A,'--add-hd-pack',P); n,x=words(A); ok(not n and not x,f'words with pack {n[:3]} {x[:3]}')
# 4. uninstall
u=T/'uninst.exe'; shutil.copy(LA,u); sv=h(A/'saves/game.sav'); r,_,t=run(u,'--root',A,'--uninstall-test')
left=sorted({str(p.relative_to(A).parts[0]) for p in A.rglob('*') if p.is_file()}); ok(r==0 and h(A/'saves/game.sav')==sv and 'textures' not in left and 'bin' not in left,f'uninstall leaves only {left}')
shutil.rmtree(A)
# 5. migrations
def english(r):
    copy(EN,r,('discs','saves','save-backups','purgatory.sav','purgatory.backups','memcard','memcard-backups','compiler','logs','states','card.ps2','keys.ini','progress.txt','migration-notes.txt'))
    exp={}
    for old,new in {'memcard/Mcd001.ps2':'saves/game.sav','memcard/keys.ini':'saves/keys.ini','memcard/import-sw1.dat':'saves/import-sw1.dat','memcard/states/run_1.inputs.ps2':'saves/states/run_1.inputs.ps2','memcard/Mcd001.backups/Mcd001_2026.ps2':'saves/game.backups/game_2026.ps2',
      'memcard/my notes.txt':'saves/my notes.txt','data/purgatory/card.ps2':'data/purgatory/purgatory.sav','data/purgatory/progress.txt':'data/purgatory/progress.txt','data/purgatory/keys.ini':'data/purgatory/keys.ini','data/purgatory/card.backups/card_1.ps2':'data/purgatory/purgatory.backups/purgatory_1.ps2',
      'memcard-backups/20261223-1/memcard/Mcd001.ps2':'save-backups/20261223-1/saves/game.sav','data/xl/ee-live/abc.dll':'data/xl/ee-live/abc.dll'}.items(): exp[new]=put(r,old)
    link(r,'discs'); (r/'config.ini').write_bytes(b'; Samurai Warriors - settings\r\n; my own comment about PS2\r\n; xbox, ps5, ps2. Xbox also uses the original Xbox shoulder layout.\r\nBUTTONS=ps5\r\nINTERNAL_RESOLUTION=3\r\n')
    return exp
def spanish(r):
    copy(SR/'datos',r/'datos',('*.log',)); copy(SR/'texturas',r/'texturas',('*.bak',))
    (r/'bin').mkdir(); (r/'bin/SamuraiWarriorsXL.exe').write_bytes(b'old')
    for f in ('Jugar-XL.bat','Jugar-SW1.bat','Jugar-Purgatory.bat','LEEME.txt','config.ini'): shutil.copy(SR/f,r/f)
    f=r/'texturas/botones_xbox/048c6f5ce4aef577.png'; f.write_bytes(f.read_bytes()+b'older icon')
    exp={}
    for old,new in {'memcard/Mcd001.ps2':'saves/game.sav','memcard/keys.ini':'saves/keys.ini','memcard/logs/a.log':'saves/logs/a.log','memcard/states/run_1.inputs.ps2':'saves/states/run_1.inputs.ps2','memcard/Mcd001.backups/Mcd001_2026.ps2':'saves/game.backups/game_2026.ps2',
      'memcards-respaldo/Mcd001.ps2':'save-backups/game.sav','memcards-respaldo/Mcd002.ps2':'save-backups/game-2.sav','datos/purgatory/progreso.txt':'data/purgatory/progress.txt','datos/purgatory/keys.ini':'data/purgatory/keys.ini','datos/purgatory/tarjeta.ps2':'data/purgatory/purgatory.sav','datos/purgatory/tarjeta.backups/tarjeta_1.ps2':'data/purgatory/purgatory.backups/purgatory_1.ps2',
      'datos/xl/overlays/user.bin':'data/xl/overlays/user.bin'}.items(): exp[new]=put(r,old)
    link(r,'discos'); return exp
for name,make in (('english',english),('spanish',spanish)):
    r_=T/name; r_.mkdir(); exp=make(r_); old='textures' if name=='english' else 'texturas'
    hd={p.name:h(p) for p in (r_/old).glob('*.png') if not p.name.startswith('purgatory')}
    s0=snap(r_); inode=os.stat(r_/('discs' if name=='english' else 'discos')/'SW1.iso').st_ino
    for k in (5,1200,*((9300,) if name=='spanish' else ())):
        r,l,t=run(SETUP,'--update-to',r_,'--fail-after',k); s1=snap(r_); ok(r==1 and 'Simulated' in l and s1==s0,f'{name}: failure at step {k} restores all {len(s0)} files; differences {[x for x in set(s0)|set(s1) if s0.get(x)!=s1.get(x)][:4]}')
    # a real interruption: the process is killed while it replaces files
    p=run(SETUP,'--update-to',r_,wait=False); j=r_/'.setup-work/journal'; end=time.time()+300
    while not j.exists() and time.time()<end and p.poll() is None: time.sleep(.002)
    time.sleep(.15); p.kill(); p.wait(); part=j.exists() and not (j.parent/'complete').exists()
    subprocess.run([str(SETUP),'--recover-test',str(r_)]); (r_/'.setup.lock').unlink(missing_ok=True); ok(part and snap(r_)==s0,f'{name}: process killed during the commit, recovered (killed inside: {part})')
    shutil.rmtree(r_/'save-backups',ignore_errors=True)
    r,l,t=run(SETUP,'--update-to',r_); ok(r==0,f'{name}: updated {t:.1f}s {l!r}')
    bad=[k for k,v in exp.items() if not (r_/k).exists() or h(r_/k)!=v]; ok(not bad,f'{name}: {len(exp)} saved files identical by hash {bad}')
    now={p.name:h(p) for p in (r_/'textures').glob('*.png')}; ok(now==hd and not tex(r_),f'{name}: {len(now)} HD textures kept without the ZIP, indexes complete')
    ok(h(r_/'textures/buttons_xbox/048c6f5ce4aef577.png')==hashlib.sha256(zipfile.ZipFile(D/'Samurai Warriors.data').read('textures/buttons_xbox/048c6f5ce4aef577.png')).hexdigest(),f'{name}: button symbols updated')
    ok(os.stat(r_/'discs/SW1.iso').st_ino==inode,f'{name}: disc images not copied')
    rest=[d for d in ('datos','discos','texturas','memcard','memcard-backups','memcards-respaldo','textures/buttons_ps5','Jugar-XL.bat','LEEME.txt','legacy-source.tsv','.setup-work','migration-notes.txt') if (r_/d).exists()]; ok(not rest,f'{name}: old names gone {rest}')
    b=[p for p in (r_/'save-backups').rglob('game.sav') if h(p)==exp['saves/game.sav']]; ok(b,f'{name}: verified backup present')
    n,x=words(r_); n=[k for k in n if not re.search(r'\.backups|states',k)]; ok(not n,f'{name}: no forbidden words in names {n[:5]}'); print('   texts:',x)
    print('   config:',(r_/'config.ini').read_text().split('\n')[:9])
    s=snap(r_); r,l,t=run(SETUP,'--update-to',r_); a=snap(r_); ok(r==0 and s==a,f'{name}: repeating the update changes nothing {t:.1f}s {[x for x in set(s)|set(a) if s.get(x)!=a.get(x)][:4]}')
    if name=='english':
        # a blank new save never hides the old one; a different one is never overwritten
        shutil.move(r_/'saves/game.sav',r_/'x'); (r_/'memcard').mkdir(); shutil.move(r_/'x',r_/'memcard/Mcd001.ps2')
        import gzip; (r_/'saves/game.sav').write_bytes(gzip.decompress((Path(__file__).parent/'resources/empty-card.gz').read_bytes()))
        r,l,t=run(SETUP,'--update-to',r_); ok(r==0 and h(r_/'saves/game.sav')==exp['saves/game.sav'] and not (r_/'memcard').exists(),'old progress wins over an empty save')
        q=put(r_,'memcard/Mcd001.ps2',5000); r,l,t=run(SETUP,'--update-to',r_); ok(r==0 and h(r_/'saves/game.sav')==exp['saves/game.sav'] and h(r_/'memcard/Mcd001.ps2')==q,f'two different saves: both kept {l!r}')
        shutil.rmtree(r_/'memcard')
        r,l,t=run(SETUP,'--update-to',r_,'--hd-pack',PACK); ok(r==0 and 'HD pack added' in l and not tex(r_),f'update with --hd-pack {t:.1f}s')
        r,l,t=run(SETUP,'--update-to',r_,'--hd-pack',SETUP); ok(r==1,f'--hd-pack with a wrong file {l[:150]!r}')
        shutil.rmtree(r_)
(O/'test-results.json').write_text(json.dumps(rep,indent=1,ensure_ascii=False),encoding='utf-8'); print(sum(c for c,_ in rep),'of',len(rep))
