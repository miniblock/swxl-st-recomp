"""Menu artwork only. Approved icons are intentionally never opened for writing."""
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageDraw, ImageChops
import json, math

HERE=Path(__file__).resolve().parent
OUT=HERE/"resources"
SRC=Path("C:/sw-port/work/formats/out")
used=[]
def source(rel):
    hd=SRC/"upscale/ui"/rel
    path=hd if hd.exists() else SRC/"ui"/rel
    a=Image.open(path).convert("RGBA")
    used.append({"source":str(path),"pixels":a.size})
    return a
def portrait(rel,name):
    a=source(rel)
    alpha=a.getchannel("A")
    a=ImageEnhance.Brightness(a).enhance(1.38)
    a=ImageEnhance.Color(a).enhance(1.12)
    a=a.filter(ImageFilter.UnsharpMask(1.2,125,3))
    a.putalpha(alpha)
    a=a.crop(a.getbbox())
    a.thumbnail((1100,1600),Image.Resampling.LANCZOS)
    a.save(OUT/name)
portrait("retratos_cuerpo/ens3777.png","art-xl.png")
portrait("retratos_cuerpo/ens3779.png","art-sw1.png")
paper=source("fondos_menu/bns0016_000.png").convert("RGB").resize((1280,840),Image.Resampling.LANCZOS)
gray=ImageOps.grayscale(paper)
paper=ImageOps.colorize(gray,(13,18,16),(108,103,77))
paper=ImageEnhance.Contrast(paper).enhance(1.18)
paper.save(OUT/"menu-paper.jpg",quality=95)
castle=source("fondos_menu/bns0042.png").resize((840,720),Image.Resampling.LANCZOS)
castle=ImageOps.colorize(ImageOps.grayscale(castle),(5,16,34),(118,165,190)).convert("RGBA")
castle=ImageEnhance.Contrast(castle).enhance(1.3)
castle=ImageEnhance.Brightness(castle).enhance(1.25)
flames=Image.new("RGBA",castle.size)
d=ImageDraw.Draw(flames)
def bezier(a,b,c,e):
    return [((1-t)**3*a[0]+3*(1-t)**2*t*b[0]+3*(1-t)*t*t*c[0]+t**3*e[0],
             (1-t)**3*a[1]+3*(1-t)**2*t*b[1]+3*(1-t)*t*t*c[1]+t**3*e[1]) for t in [j/32 for j in range(33)]]
for i in range(11):
    x=22+i*78; top=390-(i%4)*67
    points=bezier((x-48,720),(x-82,540),(x+45,top+90),(x+20,top))
    points+=bezier((x+20,top),(x+136,top+140),(x+18,605),(x+70,720))
    d.polygon(points,fill=(21,117+i*5,228,105))
glow=flames.filter(ImageFilter.GaussianBlur(14))
castle=Image.alpha_composite(castle,glow)
castle=Image.alpha_composite(castle,flames.filter(ImageFilter.GaussianBlur(2)))
# Fade only left edge; preserve bright castle silhouette and blue flame detail.
mask=Image.new("L",castle.size,255); md=ImageDraw.Draw(mask)
for x in range(190):md.line((x,0,x,720),fill=int(255*x/190))
top=Image.new("L",castle.size,255);td=ImageDraw.Draw(top)
for y in range(145):td.line((0,y,840,y),fill=int(255*y/145))
mask=ImageChops.multiply(mask,top)
castle.putalpha(mask)
castle.save(OUT/"art-purgatory.png")
(OUT/"art-sources.json").write_text(json.dumps(used,indent=2))
print(json.dumps(used,indent=2))
