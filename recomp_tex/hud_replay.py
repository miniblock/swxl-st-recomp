"""Repite una partida grabada sin ventana, con capturas y la lista de figuras 2D de cada cuadro.  python hud_replay.py <salida> <.inputs> [cada] [ultimo] [exe]"""
import os, shutil, subprocess, sys, time
from pathlib import Path
R=Path(__file__).resolve().parents[1]; P=R/'static-recomp'; O=Path(sys.argv[1]).resolve(); I=Path(sys.argv[2]).resolve()
cada=sys.argv[3] if len(sys.argv)>3 else '60'; ultimo=sys.argv[4] if len(sys.argv)>4 else '62600'
exe=Path(sys.argv[5]).resolve() if len(sys.argv)>5 else P/'bin/SamuraiWarriorsXL.exe'
shutil.rmtree(O,ignore_errors=True); (O/'cap').mkdir(parents=True); shutil.copytree(P/'datos/xl',O/'xl'); shutil.copy2(str(I)+'.ps2',O/'card.ps2'); shutil.copy2(I,O/'p.inputs')
env={k:v for k,v in os.environ.items() if not k.startswith('PS2_')}
env.update(PS2_SCALE=os.environ.get('ESCALA','1'),PS2_HUD_43='2',PS2_HUD_BG='1',PS2_AUTO_IMPORT='1',PS2_DISC2=str(P/'discos/SW1.iso'),PS2_HUD_LOG=os.environ.get('HUDLOG','0-99999999'),PS2_AA=os.environ.get('AA','0'),PS2_PAD_XBOX='1',PS2_TEX_OVERRIDES=str(P/'texturas/textures_index_xbox.tsv'),PS2_TEX_PRELOAD='1')
g=P/'datos/xl/programa-16x9'
c=[exe,g/'SLUS_210.80','--disc',P/'discos/SW-XL.iso','--game-dir',O/'xl','--memcard',O/'card.ps2','--patches',g/'parches.txt','--widescreen','--window','--no-record','--replay',O/'p.inputs','--replay-continue','--frames',ultimo,'--frames-dir',O/'cap','--frame-every',cada]
if os.environ.get('ESTADO'): c+=['--save-state',os.environ['ESTADO']]  # cuadro:archivo
t=time.time()
with open(O/'run.log','wb') as l: print('exit',subprocess.run([str(x) for x in c],cwd=P,env=env,stdout=l,stderr=subprocess.STDOUT).returncode,round(time.time()-t),'s')
