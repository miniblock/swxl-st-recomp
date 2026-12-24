"""Atlas reproducible: Pillow, STZhongsongI-Italic (archivo local del usuario)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
font = ImageFont.truetype("C:/sw-port/STZhongsongI-Italic.ttf", 80)
chars = "".join(map(chr, range(32, 127))) + "áéíóúüñÁÉÍÓÚÑ¿¡×·←→↑↓–…"
data = bytearray()
rows = []
for ch in chars:
    left, top, right, bottom = font.getbbox(ch, anchor="ls")
    w, h = max(1, right-left+4), max(1, bottom-top+4)
    im = Image.new("L", (w, h))
    ImageDraw.Draw(im).text((2-left, 2-top), ch, font=font, fill=255, anchor="ls")
    # Explicit arrows: independent of the font's Unicode coverage.
    if ch in "←→↑↓":
        im = Image.new("L", (72, 68))
        d = ImageDraw.Draw(im)
        d.line((10, 34, 62, 34), fill=255, width=5)
        d.line((40, 12, 62, 34, 40, 56), fill=255, width=5)
        if ch == "←": im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if ch == "↑": im = im.rotate(90, expand=True)
        if ch == "↓": im = im.rotate(-90, expand=True)
        left, top, w, h = 0, -60, im.width, im.height
    levels = []
    for div in (1, 2, 4, 8):
        mip = im.resize((max(1, w//div), max(1, h//div)), Image.Resampling.LANCZOS)
        levels.append((len(data), mip.width, mip.height))
        a = [(v+8)//17 for v in mip.tobytes()]
        if len(a) % 2: a.append(0)
        data.extend((a[i] | a[i+1] << 4) for i in range(0, len(a), 2))
    rows.append((ord(ch), left-2, top-2, round(font.getlength(ch)), levels))
out = ["// Generado con make_menu_atlas.py; alfa de 4 bits y cuatro niveles de reducción.",
       "#pragma once", "#include <cstdint>", "namespace quickmenu::art {",
       "struct Mip { int offset, w, h; };",
       "struct Glyph { unsigned code; int left, top, advance; Mip mip[4]; };",
       "inline constexpr Glyph glyphs[] = {"]
for code, left, top, adv, levels in rows:
    out.append("{%d,%d,%d,%d,{%s}}," % (code, left, top, adv, ",".join("{%d,%d,%d}" % m for m in levels)))
out += ["};", "inline constexpr unsigned char alpha[] ="]
for i in range(0, len(data), 48):
    out.append('"' + "".join("\\%03o" % b for b in data[i:i+48]) + '"')
out += [";", "}"]
header = ROOT / "quickmenu_atlas.hpp"
header.write_text("\n".join(out)+"\n", encoding="utf-8")
assert header.stat().st_size < 1_500_000
assert len(rows) == len(set(chars))
print(header, header.stat().st_size, "bytes")
