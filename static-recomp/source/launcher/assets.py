"""Recursos locales del usuario. No descarga ni modifica originales."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import shutil, math, struct, io

HERE = Path(__file__).resolve().parent
OUT = HERE / "resources"
OUT.mkdir(exist_ok=True)
SRC = Path("C:/sw-port")
for source, name in [
    (SRC / "swlogo.png", "logo.png"),
    (SRC / "STZhongsongI-Italic.ttf", "titulo.ttf"),
    (SRC / "work/formats/out/ui/fondos_menu/bns0013_000.png", "pincel.png"),
    (SRC / "work/formats/out/ui/retratos_cuerpo/ens3777.png", "yukimura.png"),
    (SRC / "work/formats/out/ui/escudos_clan/bns0023_011.png", "sanada-original.png"),
]:
    shutil.copyfile(source, OUT / name)

def icon(size, blue=False):
    # Seis monedas del original; redibujo geométrico legible a tamaño pequeño.
    s = size * 4
    im = Image.new("RGBA", (s, s))
    d = ImageDraw.Draw(im)
    edge = (115, 171, 220) if blue else (210, 166, 79)
    dark = (8, 19, 36) if blue else (65, 9, 18)
    d.rounded_rectangle((s*.035, s*.035, s*.965, s*.965), radius=s*.19, fill=dark, outline=edge, width=max(4, int(s*.025)))
    if size >= 32:
        sheen=Image.new("RGBA",(s,s))
        sd=ImageDraw.Draw(sheen)
        for y in range(s):
            a = (y / s)
            color = (int(13+12*(1-a)), int(25+20*(1-a)), int(43+28*(1-a))) if blue else (int(67+45*(1-a)), 13, 21)
            sd.line((0,y,s,y), fill=color)
        mask=Image.new("L",(s,s))
        ImageDraw.Draw(mask).rounded_rectangle((s*.08,s*.08,s*.92,s*.92),radius=s*.14,fill=255)
        im.paste(sheen,(0,0),mask)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((s*.075, s*.075, s*.925, s*.925), radius=s*.14, outline=(*edge,100), width=max(2,int(s*.007)))
    if blue:
        def curve(a,b,c,e):
            return [tuple(((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*e[j])*s for j in (0,1)) for t in [k/24 for k in range(25)]]
        for i in range(6):
            x = .19+i*.125
            top = .19+(i%3)*.055
            left=curve((x-.075,.82),(x-.15,.54),(x+.07,.47),(x+.015,top))
            right=curve((x+.015,top),(x+.18,.50),(x-.04,.59),(x+.08,.82))
            base=curve((x+.08,.82),(x+.06,.91),(x-.09,.91),(x-.075,.82))
            d.polygon(left+right+base,fill=(23,87+i*13,175+i*9))
    r = s*(.106 if size <= 24 else .115)
    for cy in (.37, .64):
        for cx in (.235,.5,.765):
            x,y = cx*s,cy*s
            d.ellipse((x-r,y-r,x+r,y+r), fill=(240,198,91), outline=(255,225,147), width=max(2,int(s*.009)))
            if size >= 32:
                d.ellipse((x-r*.79,y-r*.79,x+r*.79,y+r*.79), outline=(154,100,35), width=max(2,int(s*.009)))
                d.arc((x-r*.7,y-r*.7,x+r*.7,y+r*.7),200,325,fill=(255,237,177),width=max(2,int(s*.01)))
            h = r*(.30 if size <= 24 else .25)
            d.rectangle((x-h,y-h,x+h,y+h),fill=dark)
    return im.resize((size,size),Image.Resampling.LANCZOS)

for blue,name in [(False,"samurai"),(True,"purgatory")]:
    icon(512,blue).save(OUT / (name+".png"))
    sizes=[16,20,24,32,40,48,64,128,256]
    blobs=[]
    for size in sizes:
        b=io.BytesIO()
        icon(size,blue).save(b,format="PNG")
        blobs.append(b.getvalue())
    offset=6+16*len(sizes)
    with (OUT/(name+".ico")).open("wb") as f:
        f.write(struct.pack("<HHH",0,1,len(sizes)))
        for size,b in zip(sizes,blobs):
            f.write(struct.pack("<BBBBHHII",size%256,size%256,0,0,1,32,len(b),offset))
            offset+=len(b)
        for b in blobs: f.write(b)

# Fondo sobrio: conserva arte auténtico, sin texto horneado.
w,h=1120,720
bg=Image.new("RGB",(w,h))
p=bg.load()
for y in range(h):
    for x in range(w):
        grain=((x*73+y*151+x*y*7)%29)/29
        glow=max(0,1-math.hypot((x-850)/900,(y-230)/650))
        p[x,y]=(int(13+glow*23+grain*3),int(15+glow*19+grain*3),int(20+glow*14+grain*3))
bg.save(OUT/"fondo.jpg",quality=93)
print("Recursos preparados:",OUT)
