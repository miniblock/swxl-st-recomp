"""Genera purgatory_font.hpp desde una fuente propia: python make_font_header.py <fuente.ttf> <salida.hpp>
Letras ASCII 32..126 como tramos horizontales {linea, inicio, fin}; el dibujo empieza 2 pixeles a la izquierda."""
import sys
from PIL import Image, ImageDraw, ImageFont

ALTO = 34
fuente = ImageFont.truetype(sys.argv[1], 26)
sube, baja = fuente.getmetrics()
glifos, tramos = [], []
for c in map(chr, range(32, 127)):
    im = Image.new('L', (64, ALTO))
    ImageDraw.Draw(im).text((2, (ALTO - sube - baja) // 2), c, font=fuente, fill=255)
    primero = len(tramos)
    for y in range(ALTO):
        x = 0
        while x < 64:
            if im.getpixel((x, y)) < 128:
                x += 1
                continue
            a = x
            while x < 64 and im.getpixel((x, y)) >= 128:
                x += 1
            tramos.append((y, a, x))
    glifos.append((primero, len(tramos) - primero, round(fuente.getlength(c))))


def lista(filas):
    return ','.join('{' + ','.join(map(str, f)) + '}' for f in filas)


with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'''#pragma once
// Generado con make_font_header.py: tramos horizontales {{linea, inicio, fin}}; el dibujo empieza 2 a la izquierda.
#include <cstdint>
namespace ps2::purgatory_font {{
struct Glyph {{ std::uint16_t first, count; std::uint8_t advance; }};
inline constexpr int kHeight = {ALTO};
inline constexpr Glyph kGlyphs[95] = {{{lista(glifos)}}};
inline constexpr std::uint8_t kRuns[][3] = {{{lista(tramos)}}};
}}
''')
