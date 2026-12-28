"""Hoja de nombres (1024x512, clave 07cd3c19bf631a35: nombres de los globos de dialogo) con Libre Franklin Medium. Posicion y ancho de cada
palabra: tablas de SLUS_210.80. python name_sheet.py <original.png> <salida.png>"""
import struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = Path(__file__).resolve().parents[2]
P = """Akao Akashi Akechi Amakasu Anayama Ando Arabian Araki Archer Asahina Asakura Atsuji Azai Baba Baisetsu Ban Bokuzen Bu Cannon
Cannoneer Captain Chestnut Chuukou Clan Chosokabe Danemon Date Defense Destroyer Ebony Endo Fire Force Fujitaka Fukushima Fuuma
Gamo Genba Goemon Goto Gray Guard Hachisuka Hachiya Hanbei Hanzo Hara Harada Harunaga Hasekura Hashiba Hattori Head
Hidemasa Hidemitsu Hidetada Hidetaka Hideyori Hideyoshi High Hineno Hirano Hirate Hirohide Hironari Hojo Honda Honganji Honjo Hori
Horiuchi Hosokawa Ido Ieyasu Iga Ii Ikeda Imagawa Inaba Infantry Irobe Ishida Ishikawa Isono Ittetsu Ivory Iyo Jojo Junkei Kageie
Kagekatsu Kagenobu Kagenori Kagetake Kagetora Kagetsugu Kagetsuna Kaihou Kakizaki Kanamori Kanbei Kaneko Kanesuke Kanetsugu
Kansuke Karasawa Kasuya Katagiri Katakura Kato Katsuie Katsumoto Katsunaga Katsurayama Katsuyori Kawajiri Kazumasa Kazuuji Keiji Keijun
Kennyo Kenshin Kimura Kitajo Kiyohide Kiyomasa Kiyotsuna Konishi Konokage Koroku Kosaka Kuki Kunoichi Kuroda Kurohabaki Kusa-no-Mono
Kyoudan Ladder Lady Lead Leader Lu Maeba Maeda Magoichi Masachika Masakage Masamune Masanobu Masanori Masashige Masatane
Masatoyo Masatsugu Masayuki Masazumi Master Matabei Matsuda Matsudaira Matsui Matsukaze Messenger Michitoshi Mino Miscreant Mistress
Mitsuhide Mitsumono Mitsunari Miyabe Monk Mori Morichika Morinari Morinobu Morishige Motonobu Mototada Motoyasu Mouri Munenobu
Munetoki Murakami Murashige Musket Nagachika Nagahide Nagai Nagamasa Nagateru Nagayasu Nagayori Naito Nakagawa Nakamura Naoe
Naomasa Naomori Naotaka Naotsune Naoyori Narimasa Ninja Nishina Niwa Nobufusa Nobuharu Nobukado Nobukimi Tadayo Nobumori
Nobunaga Nobushige Nobutada Nobuyasu Nobuyuki Noh Nokizaru Norihide Oda Ohno Oichi Oka Okabe Okubo Okudaira Okuni
Onikojima Oniniwa Otani Oyamada Peasant Pilgrim Rairen Rairyu Ranmaru Reserve Rider Rusu Sadamitsu Sadayuki Saika Saito Sakai
Sakakibara Sakazaki Sakuma Sanada Sassa Sergeant Shibata Shichiri Shigemasa Shigenaga Shigenari Shigenori Shigetomo Shigezane
Shimozuma Shingen Shinjo Shoukei Siege Sky Spear Spy Strike Supply Susukida Suzuki Tadakatsu Tadamasa Tadanao Tadaoki
Tadasuke Tadateru Tadatsugu Takahiro Takatora Takayama Takeda Takenaka Takenori Takigawa Tatsuoki Teruzumi Todo Toki Tokugawa
Tomizawa Tomonobu Tomosada Torii Toshiie Toshimitsu Toshitsune Toyotomi Troop Tsuchihashi Tsuchiya Tsuda Tsunachika Tsunamoto Tsunashige
Tsunenaga Tsuneoki Tsutsui Udono Uesugi Ujiie Ujikuni Ujimasa Ujimoto Ujinao Ujinori Ujisato Ujiteru Ujiyoshi Usami Wakisaka Wild
Wind Yamagata Yamamoto Yasuharu Yasumasa Yasutomo Yataro Yazawa Yorichika Yorisada Yoritaka Yoritsuna Yoshiaki Yoshihiro Yoshikage
Yoshikiyo Yoshimasa Yoshimoto Yoshinari Yoshinobu Yoshitaka Yoshitatsu Yoshitsugu Yukimura Yukinaga Army Snare Barrier Trap Tower
Kazumasu Player1 Player2
Abe Hidenaga Ina Ise Kojyuuro Moritsuna Motozane Nagayoshi Namikawa Nobukatsu Sadamasa Sadaoki Sadatsugu Ujiyasu Ujizane Watanabe
Yasuie Yorimoto Dokkimaru Raiden Target Fence Tree""".split('\n')
d = (R / 'static-recomp/datos/xl/programa-16x9/SLUS_210.80').read_bytes()
L = [struct.unpack('<2i', d[o:o + 8]) for o in range(0x213e48 + 23 * 8, 0x214b10, 8)]
A = struct.unpack('<%di' % len(L), d[0x214ab4 + 23 * 4:0x214ab4 + 23 * 4 + 4 * len(L)])
S, Q = 4, 4; K = S * Q


def main(org, sal):
    o = np.asarray(Image.open(org).convert('RGBA')).astype(float); tinta = o[..., 3] / 255   # sin halo: un solo gris (192) y transparencia
    f = ImageFont.truetype(str(R / 'recomp_tex/notas17/libres/LF500.ttf'), 200); cap = -f.getbbox('H', anchor='ls')[1]
    sitio = {}
    for (x, y), w in zip(L, A):
        if x < 1000 and w > 0: sitio.setdefault(y // 20, set()).add((x, w))
    todo = np.zeros((512 * K, 1024 * K), np.uint8); malas = []; notas = []
    for r, fila in enumerate(P):
        fila = fila.split(); q = sorted(sitio[r]); assert len(q) == len(fila), (r, len(q), len(fila), q)
        for (x, w), t in zip(q, fila):
            m = tinta[r * 20:r * 20 + 20, x:x + w]; c = np.where(m.max(0) > .25)[0]; x0, x1 = max(c[0] - .1, .3), min(c[-1] + 1.1, w - .3)
            b = f.getbbox(t, anchor='ls'); im = Image.new('L', (b[2] - b[0], 320)); ImageDraw.Draw(im).text((-b[0], 220), t, font=f, fill=255, anchor='ls')
            k = ALTO / cap; im = im.resize((round((x1 - x0) * K), round(320 * k * K)), Image.LANCZOS); X, Y = round((x + x0) * K), round((r * 20 + BASE - 220 * k) * K)
            a0, a1 = max(0, r * 20 * K + 6 - Y), min(im.height, (r * 20 + 20) * K - 6 - Y); g = np.asarray(im)[a0:a1]
            z = todo[Y + a0:Y + a1, X:X + im.width]; np.maximum(z, g[:, :z.shape[1]], out=z)
            n = todo[r * 20 * K:(r * 20 + 20) * K, x * K:(x + w) * K].reshape(20, K, w, K).mean((1, 3)) / 255
            v = (n * m).sum() / np.sqrt((n * n).sum() * (m * m).sum()); notas.append(v)
            malas.append((round(float(v), 3), t))
    print(len(notas), 'palabras; ALTO %.1f BASE %.1f parecido medio %.4f' % (ALTO, BASE, np.mean(notas)), 'peores:', sorted(malas)[:14] if sal else '')
    c = todo.reshape(512 * S, Q, 1024 * S, Q).mean((1, 3)) / 255
    v = np.full_like(c, 192)
    if sal: Image.fromarray(np.dstack([v, v, v, c * 255]).round().astype(np.uint8), 'RGBA').save(sal, optimize=True)
    return np.mean(notas)


ALTO, BASE = 15.0, 15.8
if __name__ == '__main__': main(*sys.argv[1:3])
