"""Builds sw_hd_gui_elements.zip: our sharper letters (Libre Franklin) and the button symbols of Xbox and PlayStation controllers.
Usage: python package-gui.py <output folder>
Only pieces of our own: the launcher draws the symbols on the pictures of the player's disc (Install.AddGui). It knows the ZIP by its manifest."""
import sys, re, hashlib, zipfile, datetime
from pathlib import Path
HERE = Path(__file__).resolve().parent; G = HERE/'gui'; CHECK = HERE.parents[1]/'texturas/textures_check.tsv'
LETTERS = {'cb7a820f292fd4c8': (256, 256, None), '07cd3c19bf631a35': (1024, 512, '07cd3c19bf631a35\t512\t7534faa8706d6854'),
           '89dbf82831a66193': (256, 128, '89dbf82831a66193\t128\t1d00d424cfbf757a'),
           '815ad41c788f98c5': (168, 40, None), 'd998381d7e1aaec1': (168, 40, None)}  # the "PC SETTINGS" row of Options, chosen and not (recomp_tex/lettering/label_pc.py)  # dialogs and names of Xtreme Legends, letters of the first game; the last two checks are not in CHECK
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); target = out/'sw_hd_gui_elements.zip'; version = datetime.date.today().strftime('%Y.%m.%d')
files = {f.name: f.read_bytes() for f in sorted(G.iterdir())}
pages = {f'labels-{i}.png' for i in range(sum(n.startswith('labels-') for n in files))}  # shapes of the words (recomp_tex/lettering/menu_words.py, package_labels.py)
assert set(files) == {'icons-xbox.png', 'icons-shapes.png', 'OFL.txt', 'words-hud.png', 'words-menu.png', 'words.tsv', 'labels.tsv', *pages, *(k+'.png' for k in LETTERS)}, sorted(files)
files['textures_index.tsv'] = ('# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path\n'+''.join(f'{k}\t{w}\t{h}\t0\t0\t{k}.png\n' for k, (w, h, _) in LETTERS.items())).encode()
check = CHECK.read_text().rstrip('\n').splitlines(); files['textures_check.tsv'] = ('\n'.join(check+[c for *_, c in LETTERS.values() if c and c not in check])+'\n').encode()
rows = ['# Samurai Warriors HD GUI Elements: do not edit. Path, size and SHA-256 of every file.', 'format\t1', 'product\tSamurai Warriors HD GUI Elements', 'version\t'+version]
rows += [f'textures/gui/{n}\t{len(d)}\t'+re.sub('(..)(?!$)', r'\1-', hashlib.sha256(d).hexdigest().upper()) for n, d in files.items()]
readme = """SAMURAI WARRIORS HD GUI ELEMENTS

Optional sharper interface for the Samurai Warriors collection:
  - the letters of the dialogs and the names of the officers
  - the words of the menus: titles, modes, names, battles and results
  - the button symbols of Xbox and PlayStation controllers

How to add it
  1. Keep this ZIP as it is: do not unpack it.
  2. Open the Samurai Warriors launcher and choose Add Discs.
  3. Choose this file in the HD Interface card, or drag it there.

The button symbols follow Settings > Button Symbols.
It works with or without the HD textures. Version 1.4.0 of the launcher or later is needed.

The words of the menus come as shapes only: the launcher colors them with your own discs.
It takes about a minute.

The letters are drawn with Libre Franklin, a free font (SIL Open Font License, textures/gui/OFL.txt).
Unofficial fan work, free of charge. Nothing from the games is included.
"""
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.writestr('hd-pack.tsv', '\r\n'.join(rows)+'\r\n'); z.writestr('README.txt', readme.replace('\n', '\r\n'))
    for n, d in files.items(): z.writestr('textures/gui/'+n, d)
print(target, round(target.stat().st_size/1024), 'KB', len(files), 'files, version', version)
