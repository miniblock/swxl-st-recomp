"""Our own pieces of artwork, embedded in Setup and in the launcher: nothing here is copied from the games.
Usage: python own_pieces.py   (writes icons-xbox.png, icons-shapes.png, flames.png, glow.png, disc-plate.png, disc-mask.png, sign-*.png and disc-hd.png in resources/, the icons in gui/)"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = Path(__file__).resolve().parent; OUT = HERE / 'resources'; TEX = HERE.parents[2] / 'recomp_tex'
sys.path.insert(0, str(TEX))
import button_icons as b
from menu_assets import frame

def icons():
    # 320x320: the four faces in colour, the same in grey (tinted later), the shoulder buttons, start and back
    for console, name in (('xbox', 'xbox'), ('ps5', 'shapes')):
        sheet = np.zeros((320, 320, 4), np.uint8)
        for i, (x, y, pal, colour, grey) in enumerate(b.caras(console).values()):
            sheet[0:80, i*80:i*80+80] = colour; sheet[80:160, i*80:i*80+80] = grey
        if console == 'xbox':
            for i, im in enumerate(b.gatillos()[n] for n in ('LT', 'LB', 'RT', 'RB')): sheet[160:240, i*80:i*80+80] = np.asarray(im)
        for x, cell in b.menu_y_vista(console).items(): sheet[240:320, x*4:x*4+160] = np.clip(cell, 0, 255).astype(np.uint8)
        Image.fromarray(sheet, 'RGBA').save(HERE / 'gui' / f'icons-{name}.png', optimize=True)

def flames(W=840, H=720):
    # warped fractal noise
    rng = np.random.default_rng(7)
    def noise(fx, fy):
        g = (rng.random((fy+3, fx+3))*255).astype('uint8'); return np.array(Image.fromarray(g).resize((W, H), Image.BICUBIC)).astype(float)/255
    def fbm(x, y, o=5): return sum(noise(x*2**i, y*2**i)*.5**i for i in range(o))/sum(.5**i for i in range(o))
    yy, xx = np.mgrid[0:H, 0:W]
    warp = (fbm(4, 3)-.5)*150; warp2 = (fbm(9, 5)-.5)*70
    n = fbm(13, 4, 5); sx = np.clip((xx+warp*(1-yy/H)*1.2+warp2*.6).astype(int), 0, W-1); sy = np.clip((yy+warp2*.8).astype(int), 0, H-1)
    n = n[sy, sx]; col = fbm(6, 1, 3)[0][None, :]
    i = np.clip((yy/577-.62+(col-.5)*.55)*2.0+(n-.5)*1.9-.10, 0, 1.25)
    stops = np.array([0, .2, .45, .7, .95, 1.25]); cols = np.array([[0, 8, 40], [4, 30, 120], [14, 84, 214], [52, 160, 250], [165, 226, 255], [245, 253, 255]], float)
    fire = np.stack([np.interp(i, stops, cols[:, k]) for k in range(3)], -1)
    Image.fromarray(np.dstack([fire, np.clip(i*1.9, 0, 1)*255]).astype('uint8'), 'RGBA').save(OUT / 'flames.png', optimize=True)
    Image.fromarray((np.clip(i, 0, 1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(45)).resize((W//4, H//4), Image.BICUBIC).save(OUT / 'glow.png', optimize=True)

def signs(E=4):
    # Purgatory Castle's army names (recomp_tex/purgatory/army_names.py), alone on a transparent picture
    font = ImageFont.truetype('C:/Windows/Fonts/timesbi.ttf', 25*E)
    for key, w, h, text, width, colour in (('f55f756805698c46', 256, 128, 'Player Army', 138, (158, 180, 232)), ('6116c08179e62a1c', 128, 64, 'Purgatory Army', 103, (186, 84, 84))):
        im = Image.new('RGBA', (w*E, h*E)); t = Image.new('L', (1400, 40*E))
        ImageDraw.Draw(t).text((40, 22*E), text, font=font, fill=255, anchor='ls'); x0, _, x1, _ = t.getbbox(); t = t.crop((x0-12, 0, x1+12, 28*E))
        if t.width > width*E: t = t.resize((width*E, t.height), Image.LANCZOS)
        edge = t.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(2.5))
        layer = Image.new('RGBA', t.size, (4, 4, 14, 0)); layer.paste(Image.new('RGBA', t.size, colour+(255,)), (0, 0), t); layer.putalpha(edge)
        im.paste(layer, ((width*E-layer.width)//2, 0)); im.save(OUT / f'sign-{key}.png', optimize=True)

def plate():
    # What goes around the X of the Xtreme Legends logo, which Artwork.cs takes from the disc
    im, mask = frame((36, 58, 92), (12, 21, 38)); im.save(OUT / 'disc-plate.png', optimize=True)
    keep = Image.new('L', (262, 335)); ImageDraw.Draw(keep).polygon([(0, 0), (262, 0), (262, 85), (200, 118), (200, 215), (262, 262), (262, 335), (0, 335)], fill=255)
    keep.filter(ImageFilter.GaussianBlur(5)).resize((301, 385), Image.LANCZOS).save(OUT / 'disc-mask.png', optimize=True)

def textures():
    # An evening landscape of our own, coarse on one side and sharp on the other
    im, mask = frame((40, 40, 28), (20, 20, 14)); s = 1024; rng = np.random.default_rng(3)
    y = np.linspace(0, 1, s)[:, None, None]; sky = np.array([38, 58, 96])*(1-y)+np.array([236, 158, 92])*y
    art = Image.fromarray(np.broadcast_to(sky, (s, s, 3)).astype('uint8')).convert('RGB'); d = ImageDraw.Draw(art)
    d.ellipse((560, 330, 800, 570), fill=(252, 226, 164))
    def ridge(base, amp, colour, seed):
        r = np.random.default_rng(seed); x = np.arange(0, s+1, 4); h = sum(amp/2**k*np.sin(x/s*2*math.pi*(1.3*2**k)+r.random()*6.3) for k in range(5))
        d.polygon([(0, s), *zip(x.tolist(), (base-h).tolist()), (s, s)], fill=colour)
    d.polygon([(120, 720), (420, 330), (470, 330), (800, 720)], fill=(86, 92, 124)); d.polygon([(352, 420), (420, 330), (470, 330), (546, 420), (500, 398), (468, 436), (432, 396), (396, 432)], fill=(238, 232, 226))
    ridge(690, 50, (70, 78, 92), 1); ridge(790, 42, (46, 62, 58), 2); ridge(890, 30, (27, 40, 34), 5)
    d.line([(1010, 1024), (940, 700), (900, 470), (930, 300), (880, 120)], fill=(30, 24, 26), width=34); d.line([(905, 500), (760, 360), (640, 300)], fill=(30, 24, 26), width=16); d.line([(925, 320), (800, 190), (700, 170)], fill=(30, 24, 26), width=14)
    for cx, cy, n in ((640, 300, 60), (760, 350, 60), (700, 165, 60), (820, 190, 70), (890, 110, 70)):
        for _ in range(n):
            px, py = rng.normal(cx, 52), rng.normal(cy, 34); r = rng.uniform(8, 17); c = int(rng.integers(0, 46)); d.ellipse((px-r, py-r, px+r, py+r), fill=(250-c//2, 176-c, 190-c))
    sharp = art.resize((512, 512), Image.LANCZOS); coarse = art.resize((11, 11), Image.BOX).resize((512, 512), Image.NEAREST)
    half = Image.new('L', (512, 512)); ImageDraw.Draw(half).polygon([(290, 0), (512, 0), (512, 512), (222, 512)], fill=255)
    out = Image.composite(sharp, coarse, half); ImageDraw.Draw(out).line([(290, 0), (222, 512)], fill=(240, 214, 140), width=12)
    im.paste(out, (0, 0), mask); im.resize((256, 256), Image.LANCZOS).save(OUT / 'disc-hd.png', optimize=True)

if __name__ == '__main__': icons(); flames(); signs(); plate(); textures()
