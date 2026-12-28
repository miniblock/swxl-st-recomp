"""Builds Samurai Warriors Setup.exe: one file with our tools and code, and nothing from the games.
Usage: python package.py <new output folder>
Setup makes the games and the launcher on the player's PC, from their own discs (Forge.cs, Artwork.cs)."""
import sys, os, re, hashlib, zipfile, subprocess, shutil, struct, json, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; SR = ROOT/'static-recomp'; P = ROOT/'ps2-native-recomp'; RES = HERE/'resources'
OUT = Path(sys.argv[1]).resolve(); assert not OUT.exists() or not any(OUT.iterdir()), 'Choose a new folder'; OUT.mkdir(parents=True, exist_ok=True)
BUILD = P/'build/pack-swxl'; RUNTIME = P/'build/runtime-native-1626055707/libps2runtime.a'; hashes = []; t0 = time.time()
HOST = 'main crash switch_file cpu_check profile_win window keymap quickmenu stretch'.split()
LIBS = '-lws2_32 -luserenv -lntdll -lsynchronization -lpthread -lm -ldinput8 -ldxguid -ldxerr8 -luser32 -lgdi32 -lwinmm -limm32 -lole32 -loleaut32 -lshell32 -lsetupapi -lversion -luuid -lkernel32 -lwinspool -lcomdlg32 -ladvapi32'.split()
for f in HOST: # what is packed is what the sources say
    assert (BUILD/f'CMakeFiles/ps2run.dir/host/{f}.cpp.obj').stat().st_mtime >= (P/f'host/{f}.cpp').stat().st_mtime, f'{f}.cpp is newer than its object: run build_game.ps1'
assert RUNTIME.stat().st_mtime >= max(f.stat().st_mtime for f in (P/'runtime').rglob('*') if f.is_file()), 'the runtime is newer than its library: run build_game.ps1'
z = zipfile.ZipFile(OUT/'data.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
def add(name, data):
    if isinstance(data, Path): data = data.read_bytes()
    elif isinstance(data, str): data = data.encode()
    z.writestr(name, data); hashes.append(name+'\t'+re.sub('(..)(?!$)', r'\1-', hashlib.sha256(data).hexdigest().upper()))
def crlf(p): return re.sub('\r?\n', '\r\n', p.read_text(encoding='utf-8-sig'))
# --- the installation
C = SR/'bin/compiler'; skip = re.compile(r'aarch64|armv7|arm64ec|i386|i686|ps5ui|asan|ubsan|tsan|fuzzer|\bpython', re.I)
tools = 'clang++.exe clang.exe clang-23.exe ld.lld.exe llvm-windres.exe libLLVM-23.dll libclang-cpp.dll libc++.dll libunwind.dll libwinpthread-1.dll'.split()
files = [C/'bin'/n for n in tools]+list((C/'bin').glob('*.cfg'))+[C/'LICENSE.TXT']
for d in ('include', 'x86_64-w64-mingw32', 'lib/clang'): files += [f for f in (C/d).rglob('*') if f.is_file()]
for f in files:
    rel = f.relative_to(C).as_posix()
    if not skip.search(rel) and '/linux/' not in rel: add('bin/compiler/'+rel, f)
for n in ('dxcompiler.dll', 'dxil.dll'): add('bin/'+n, SR/'bin'/n)
for f in (ROOT/'recomp_tex/upscaler').rglob('*'): # HdMaker.cs
    if f.is_file(): add('bin/upscaler/'+f.relative_to(ROOT/'recomp_tex/upscaler').as_posix(), f)
for g in ('xl', 'sw1'):
    add(f'data/{g}/entries.txt', SR/f'datos/{g}/entries.txt')
    for d in sorted((SR/f'datos/{g}').glob('programa-*')): # our patches, without comments
        add(f'data/{g}/{d.name.replace("programa", "program")}/patches.txt', '\r\n'.join(l for l in (d/'parches.txt').read_text(encoding='utf-8', errors='replace').splitlines() if not l.lstrip().startswith(('//', '#'))))
head = '# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path'
rows = lambda p: [l for l in p.read_text().splitlines() if l and l[0] != '#']
signs = [l for l in rows(SR/'texturas/textures_index_purgatory.tsv') if re.search(r'\tpurgatory_[0-9a-f]{16}\.png$', l)]; assert len(signs) == 2
add('textures/purgatory/textures_index.tsv', '\n'.join([head, *signs])+'\n'); add('textures/purgatory/textures_check.tsv', SR/'texturas/textures_check.tsv')
for n in ('samurai.ico', 'purgatory.ico'): add(n, RES/n)
add('config.ini', crlf(RES/'default.ini')); add('README.txt', crlf(RES/'README.txt'))
# --- kit: only used while Setup works
recipe = ROOT/'recomp_tex/notas15/receta.txt'; subprocess.run([sys.executable, str(SR/'fuente/recipes.py'), str(recipe)], check=True, stdout=subprocess.DEVNULL); add('kit/recipe.txt', recipe)
for g, d in (('xl', 'swxl'), ('sw1', 'sw1')): add(f'kit/entries-{g}.txt', P/f'games/{d}/entries.txt')
for n in ('eerecomp.exe', 'vurecomp.exe'): add('kit/bin/'+n, P/'build/tools'/n)
for n in HOST: add(f'kit/host/{n}.o', BUILD/f'CMakeFiles/ps2run.dir/host/{n}.cpp.obj')
link = []
for f in (RUNTIME, P/'third_party/sdl2/lib/libSDL2.a', P/'third_party/wgpu-native/lib/libwgpu_native.a'): add('kit/lib/'+f.name, f); link.append('kit/lib/'+f.name)
add('kit/link.txt', '\n'.join(link[:1]+['-lwinmm']+link[1:]+LIBS)+'\n')
for f in (P/'runtime/include').rglob('*'):
    if f.is_file(): add('kit/include/'+f.relative_to(P/'runtime/include').as_posix(), f)
for f in [*HERE.glob('*.cs'), HERE/'app.manifest']: add('kit/launcher/'+f.name, f)
for f in RES.iterdir(): add('kit/launcher/resources/'+f.name, f)
z.writestr('package-sha256.tsv', '\r\n'.join(hashes)+'\r\n'); z.close()
# --- one file: the program, the package and where it starts
subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE/'build.ps1'), '-Salida', str(OUT/'bin')], check=True)
exe = (OUT/'bin/Samurai Warriors.exe').read_bytes(); data = (OUT/'data.zip').read_bytes(); setup = OUT/'Samurai Warriors Setup.exe'
setup.write_bytes(exe+data+b'SWXLPACK'+struct.pack('<qq', len(exe), len(data))); shutil.rmtree(OUT/'bin'); (OUT/'data.zip').unlink()
print(json.dumps(dict(setup=str(setup), MB=round(setup.stat().st_size/2**20, 1), files=len(hashes), seconds=round(time.time()-t0)), indent=1))
