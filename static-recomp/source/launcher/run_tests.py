"""End-to-end checks with the real packages: fresh install, HD pack, migration from both old layouts, rollback, interruption, uninstall.
Everything happens in recomp_tex/work/launcher/tests with fictional saves and --test-system. Usage: run_tests.py <package folder> [HD pack zip]
The first installation compiles everything; the others take the objects from pruebas-cache (a hidden option for tests)."""
import subprocess,sys,os,shutil,hashlib,zipfile,time,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; O=ROOT/'recomp_tex/work/launcher'; D=Path(sys.argv[1]).resolve(); K=O/'pruebas-cache'
SETUP=D/'Samurai Warriors Setup.exe'; PACK=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT/'recomp_tex/notas13/dist/Samurai Warriors HD Pack.zip'; T=O/'tests'; SYS=T/'system'
SR=ROOT/'static-recomp'; EN=Path(r'C:\sw\sw-static-recomp'); rep=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m,flush=True); rep.append((bool(c),m))
def run(exe,*a,wait=True):
    log=T/'log.txt'; log.unlink(missing_ok=True); t=time.time()
    p=subprocess.Popen([str(exe),*map(str,a),'--log',str(log),'--test-system',str(SYS),'--test-cache',str(K)],cwd=T)
    if not wait: return p
    r=p.wait(1500); return r,(log.read_text(encoding='utf-8') if log.exists() else ''),time.time()-t
def h(p):
    s=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): s.update(b)
    return s.hexdigest()
def snap(r,skip=('save-backups','discs','discos')):
    return {str(p.relative_to(r)):h(p) for p in r.rglob('*') if p.is_file() and p.relative_to(r).parts[0] not in skip}
def put(r,rel,size=3000):
    f=r/rel; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes((('fictional '+rel+' ').encode()*(size//10))[:size]); return h(f)
def PE(k): return k.endswith('.exe') or k=='installed-files.tsv' # programs carry the time they were built
def link(r,d):
    (r/d).mkdir(parents=True,exist_ok=True)
    for n in ('SW-XL.iso','SW1.iso'): os.link(SR/'discos'/n,r/d/n)
def copy(a,b,ign=()):
    shutil.copytree(a,b,ignore=shutil.ignore_patterns(*ign),dirs_exist_ok=True)
def same(a,b):
    from PIL import Image, ImageChops
    x,y=Image.open(a).convert('RGBA'),Image.open(b).convert('RGBA'); return x.size==y.size and max(e[1] for e in ImageChops.difference(x,y).getextrema())==0
def words(r):
    bad=re.compile(r'ps2|ps5|memcard|memory.?card|mcd0',re.I)
    names=[str(p.relative_to(r)) for p in r.rglob('*') if bad.search(p.name)]
    texts=[str(p.relative_to(r)) for p in r.rglob('*') if p.is_file() and p.suffix in('.txt','.ini','.tsv','.log') and 'compiler' not in p.parts and p.name not in('migration-notes.txt','last.log') and bad.search(p.read_text(errors='replace'))]
    return names,texts
def tex(r):
    miss=[]
    for i in [*(r/'textures').rglob('textures_index*.tsv'),*(r/'textures').rglob('index_*.tsv')]:
        for l in i.read_text().splitlines():
            if l and l[0]!='#' and not (i.parent/l.split('\t')[5]).exists(): miss.append((i.name,l))
    return miss
shutil.rmtree(T,ignore_errors=True); T.mkdir(parents=True); K.mkdir(exist_ok=True); ISO=('--sw1',SR/'discos/SW1.iso','--xl',SR/'discos/SW-XL.iso')
with open(SETUP,'rb') as f: f.seek(-16,2); at,size=__import__('struct').unpack('<qq',f.read(16)); f.seek(at); NAMES=zipfile.ZipFile(__import__('io').BytesIO(f.read(size))).namelist()
ok(not [n for n in NAMES if re.search(r'art-|menu-paper|highlight|disc-xl|logo\.png|tower|SLUS|\.dll$',n) and not n.startswith('bin/')],'the package has no artwork, programs or battles of the games')
# 0. the desktop already has a shortcut of another program with our name, and one of ours whose folder is gone
def lnk(f,target=None):
    q=lambda x:"'"+str(x).replace("'","''")+"'"; c=f"$l=(New-Object -ComObject WScript.Shell).CreateShortcut({q(f)});"+(f"$l.TargetPath={q(target)};$l.Save()" if target else "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$l.TargetPath")
    return subprocess.run(['powershell','-NoProfile','-Command',c],capture_output=True,check=True).stdout.decode('utf8').strip()
DESK=SYS/'Desktop'; DESK.mkdir(parents=True); OTHER=Path(os.environ['WINDIR'])/'System32/notepad.exe'; lnk(DESK/'Samurai Warriors.lnk',OTHER); lnk(DESK/'Purgatory Castle.lnk',T/'gone/Samurai Warriors.exe')
MENU=SYS/'Start Menu'; MENU.mkdir(); lnk(MENU/'Samurai Warriors.lnk',T/'Fresh install ñ'/'Samurai Warriors.exe'); lnk(MENU/'Purgatory Castle.lnk',T/'gone/Samurai Warriors.exe')
# 1. fresh, no pack
A=T/'Fresh install ñ'; r,l,t=run(SETUP,'--update-to',A,'--sw1',SR/'discos/SW1.iso'); ok(r==1 and 'Xtreme Legends disc' in l and not A.exists(),f'one disc is not enough: {l[8:150]!r}')
BAD=T/'bad.iso'; shutil.copyfile(SR/'discos/SW1.iso',BAD)
with open(BAD,'r+b') as f: f.seek(0x4FA058A0+5000); f.write(b'damage')
r,l,t=run(SETUP,'--update-to',A,'--sw1',BAD,'--xl',SR/'discos/SW-XL.iso'); ok(r==1 and 'does not match' in l and not A.exists(),f'a damaged disc stops before building {t:.1f}s'); BAD.unlink()
r,l,t=run(SETUP,'--update-to',A,*ISO); ok(r==0,f'fresh install without pack {t:.1f}s {l[:200]!r}')
opens=lambda x,y:x.lower()==str(y).lower()
ok(opens(lnk(DESK/'Samurai Warriors.lnk'),OTHER) and opens(lnk(DESK/'Samurai Warriors (Recomp).lnk'),A/'Samurai Warriors.exe') and not (DESK/'Purgatory Castle.lnk').exists(),'a shortcut of another program is kept and ours, the only one, gets a second name')
ok(not MENU.exists(),'nothing of ours stays in the Start menu')
n,x=words(A); ok(not n and not x,f'no forbidden words in names {n[:5]} or texts {x[:5]}')
ok(not (A/'textures/textures_index.tsv').exists() and not tex(A),'base textures complete, no HD index')
ok({p.name for p in A.iterdir()}<={'bin','data','textures','saves','discs','config.ini','README.txt','Samurai Warriors.exe','samurai.ico','purgatory.ico','installed-files.tsv'},'top level: '+' '.join(sorted(p.name for p in A.iterdir())))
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
s=snap(A); r,l,t=run(SETUP,'--update-to',A); a=snap(A); ok(r==0 and not [k for k in set(s)|set(a) if s.get(k)!=a.get(k) and not PE(k)],f'update keeps the pack and everything else {t:.1f}s; changed: {[k for k in set(s)|set(a) if s.get(k)!=a.get(k)][:5]}')
run(LA,'--root',A,'--add-hd-pack',P); n,x=words(A); ok(not n and not x,f'words with pack {n[:3]} {x[:3]}')
# 3b. the HD interface: rejected, interrupted, added on the HD pictures, kept by an update; Setup itself brings no symbols
GUI=D.parent/'sw_hd_gui_elements.zip'
def approved(r): return [d for d,o in (('xbox','botones_xbox'),('shapes','botones_ps5')) if (r/f'textures/buttons_{d}').is_dir() and len(l:=[*(r/f'textures/buttons_{d}').glob('*.png')])==29 and all(same(p,SR/'texturas'/o/p.name) for p in l)]
ok(not any('icons-' in n or 'buttons_' in n for n in NAMES) and not (A/'textures/buttons_xbox').exists(),'Setup brings no button symbols')
before=snap(A); bad=T/'bad-gui.zip'
with zipfile.ZipFile(GUI) as z,zipfile.ZipFile(bad,'w') as w:
    for n in z.namelist(): w.writestr(n,z.read(n)+(b'x' if n.endswith('icons-xbox.png') else b''))
r,l,t=run(LA,'--root',A,'--add-hd-pack',bad); ok(r==1 and snap(A)==before,f'damaged interface ZIP rejected {l[8:90]!r}')
r,l,t=run(LA,'--root',A,'--add-hd-pack',GUI,'--fail-after',30); ok(r==1 and snap(A)==before,'interface failure half way restores the installation')
r,l,t=run(LA,'--root',A,'--add-hd-pack',GUI); ok(r==0 and not tex(A) and len(approved(A))==2 and len([*(A/'textures/gui').glob('index_*.tsv')])==8,f'interface added {t:.1f}s {l!r}, symbols equal to the approved ones')
s=snap(A); r,l,t=run(SETUP,'--update-to',A); a=snap(A); ok(r==0 and not [k for k in set(s)|set(a) if s.get(k)!=a.get(k) and not PE(k)],f'update keeps the interface {t:.1f}s; changed: {[k for k in set(s)|set(a) if s.get(k)!=a.get(k)][:5]}')
# 4. uninstall
u=T/'uninst.exe'; shutil.copy(LA,u); sv=h(A/'saves/game.sav'); r,_,t=run(u,'--root',A,'--uninstall-test')
links=[f for f in SYS.rglob('*.lnk') if opens(lnk(f),A/'Samurai Warriors.exe')]; ok(not links and (DESK/'Samurai Warriors.lnk').exists(),f'uninstall removes only our shortcuts {[f.name for f in links]}')
left=sorted({str(p.relative_to(A).parts[0]) for p in A.rglob('*') if p.is_file()}); ok(r==0 and h(A/'saves/game.sav')==sv and (A/'discs/SW1.iso').exists() and 'textures' not in left and 'bin' not in left,f'uninstall leaves only {left}')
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
    for k in (5,1200,*((6300,) if name=='spanish' else ())):
        r,l,t=run(SETUP,'--update-to',r_,'--fail-after',k); s1=snap(r_); ok(r==1 and 'Simulated' in l and s1==s0,f'{name}: failure at step {k} restores all {len(s0)} files; differences {[x for x in set(s0)|set(s1) if s0.get(x)!=s1.get(x)][:4]}')
    # a real interruption: the process is killed while it replaces files
    p=run(SETUP,'--update-to',r_,wait=False); j=r_/'.setup-work/journal'; end=time.time()+900
    while not j.exists() and time.time()<end and p.poll() is None: time.sleep(.002)
    time.sleep(.15); p.kill(); p.wait(); part=j.exists() and not (j.parent/'complete').exists()
    subprocess.run([str(SETUP),'--recover-test',str(r_)]); (r_/'.setup.lock').unlink(missing_ok=True); ok(part and snap(r_)==s0,f'{name}: process killed during the commit, recovered (killed inside: {part})')
    shutil.rmtree(r_/'save-backups',ignore_errors=True)
    r,l,t=run(SETUP,'--update-to',r_); ok(r==0,f'{name}: updated {t:.1f}s {l!r}')
    bad=[k for k,v in exp.items() if not (r_/k).exists() or h(r_/k)!=v]; ok(not bad,f'{name}: {len(exp)} saved files identical by hash {bad}')
    now={p.name:h(p) for p in (r_/'textures').glob('*.png')}; ok(now==hd and not tex(r_),f'{name}: {len(now)} HD textures kept without the ZIP, indexes complete')
    ok(all(same(p,SR/'texturas'/o/p.name) for d,o in (('xbox','botones_xbox'),('shapes','botones_ps5')) for p in (r_/f'textures/buttons_{d}').glob('*.png')),f'{name}: button symbols on the HD pictures, equal to the approved ones')
    ok(os.stat(r_/'discs/SW1.iso').st_ino==inode,f'{name}: disc images not copied')
    rest=[d for d in ('datos','discos','texturas','memcard','memcard-backups','memcards-respaldo','textures/buttons_ps5','data/purgatory/pool.bin','Jugar-XL.bat','LEEME.txt','legacy-source.tsv','.setup-work','migration-notes.txt') if (r_/d).exists()]; ok(not rest,f'{name}: old names gone {rest}')
    b=[p for p in (r_/'save-backups').rglob('game.sav') if h(p)==exp['saves/game.sav']]; ok(b,f'{name}: verified backup present')
    n,x=words(r_); n=[k for k in n if not re.search(r'\.backups|states',k)]; ok(not n,f'{name}: no forbidden words in names {n[:5]}'); print('   texts:',x)
    print('   config:',(r_/'config.ini').read_text().split('\n')[:9])
    s=snap(r_); r,l,t=run(SETUP,'--update-to',r_); a=snap(r_); ok(r==0 and not [x for x in set(s)|set(a) if s.get(x)!=a.get(x) and not PE(x)],f'{name}: repeating the update changes nothing else {t:.1f}s {[x for x in set(s)|set(a) if s.get(x)!=a.get(x)][:4]}')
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
