"""sbs3.py <frame> <tipo sel|bat> <salida.png> [x0 y0 x1 y1]: original | pack HD | pack HD + IA, misma escena."""
import sys
from PIL import Image, ImageDraw
f, t, out = sys.argv[1:4]
D = 'C:/projects/swxl-static/recomp_tex/run/out'
ims = [Image.open(f'{D}/ai_{c}_{t}/frame_{int(f):05d}.ppm').convert('RGB') for c in ('orig', 'hd', 'ia')]
if len(sys.argv) > 4: ims = [i.crop(tuple(map(int, sys.argv[4:8]))) for i in ims]
w, h = ims[0].size
s = Image.new('RGB', (3 * w + 16, h + 26))
d = ImageDraw.Draw(s)
for n, (im, l) in enumerate(zip(ims, ('Original PS2', 'Pack HD (antes)', 'Pack HD + IA UltraMix (ahora)'))):
    s.paste(im, (n * (w + 8), 26)); d.text((n * (w + 8) + 6, 7), l, fill=(255, 255, 0))
s.save(out); print(out, s.size)
