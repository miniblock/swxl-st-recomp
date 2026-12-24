"""Developer-only: builds the selection highlight and the disc icons from the user's own local game textures."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[3]
DUMP = ROOT / "recomp_tex/dump"
HD = ROOT / "static-recomp/texturas"
OUT = Path(__file__).resolve().parent / "resources"
CORE = .24  # where the bright core sits: just left of the text, as in the game

def highlight(width=2048, height=160):
    # The light behind the selected option in the game's own menus: top half of a 512x64 texture.
    a = np.asarray(Image.open(DUMP / "558924a9b3d535e2.png").convert("RGBA").crop((0, 0, 512, 32))).astype(float)
    a[..., :3] *= a[..., 3:] / 255
    kernel = np.exp(-np.linspace(-2, 2, 13) ** 2); kernel /= kernel.sum()  # palette noise only: along the streaks, never across
    a = np.apply_along_axis(lambda row: np.convolve(np.pad(row, 6), kernel, "valid"), 1, a)
    x = np.linspace(0, 1, width)
    source = np.where(x < CORE, x / CORE * .5, .5 + (x - CORE) / (1 - CORE) * .5) * 511
    columns = np.stack([np.stack([np.interp(source, np.arange(512), a[y, :, c]) for c in range(4)], -1) for y in range(32)])
    big = np.stack([np.asarray(Image.fromarray(columns[..., c].astype("float32")).resize((width, height), Image.BICUBIC)) for c in range(4)], -1)
    y = np.linspace(0, 1, height)[:, None]
    edge = np.clip(x / .06, 0, 1) * np.clip((1 - x) / .08, 0, 1) * np.clip(y / .06, 0, 1) * np.clip((1 - y) / .06, 0, 1)
    alpha = np.clip(big[..., 3], 0, 255)
    rgb = np.where(alpha[..., None] > .5, big[..., :3] * 255 / np.maximum(alpha[..., None], .5), (24, 94, 235))
    out = np.dstack([np.clip(rgb, 0, 255), alpha * edge])
    Image.fromarray(np.uint8(out + .5), "RGBA").save(OUT / "highlight.png")

def frame(top, bottom, s=512):
    # Same plate as samurai.png.
    im = Image.new("RGBA", (s, s)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((s*.035, s*.035, s*.965, s*.965), radius=s*.19, fill=top, outline=(210, 166, 79), width=int(s*.025))
    mask = Image.new("L", (s, s)); ImageDraw.Draw(mask).rounded_rectangle((s*.075, s*.075, s*.925, s*.925), radius=s*.14, fill=255)
    fill = Image.new("RGBA", (1, 2)); fill.putpixel((0, 0), (*top, 255)); fill.putpixel((0, 1), (*bottom, 255))
    im.paste(fill.resize((s, s), Image.BILINEAR), (0, 0), mask)
    return im, mask

def save(im, name): im.resize((256, 256), Image.LANCZOS).save(OUT / name)

def legends():
    # The brushed steel X of the Xtreme Legends logo.
    im, mask = frame((36, 58, 92), (12, 21, 38))
    logo = Image.open(HD / "a50b3221eae30128.png").convert("RGBA").crop((0, 10, 262, 345))
    keep = Image.new("L", logo.size); ImageDraw.Draw(keep).polygon([(0, 0), (262, 0), (262, 85), (200, 118), (200, 215), (262, 262), (262, 335), (0, 335)], fill=255)
    keep = keep.filter(ImageFilter.GaussianBlur(5))
    logo.putalpha(Image.fromarray(np.uint8(np.asarray(logo.getchannel("A"), float) * np.asarray(keep) / 255)))
    logo.thumbnail((370, 370)); scale = 385 / logo.height
    logo = logo.resize((int(logo.width * scale), 385), Image.LANCZOS)
    im.alpha_composite(logo, ((512 - logo.width) // 2, 66)); save(im, "disc-xl.png")

def textures():
    # One of the game's painted scenes, coarse on one side and sharp on the other.
    im, mask = frame((40, 40, 28), (20, 20, 14))
    art = Image.open(HD / "69cc0dd03e115aac.png").convert("RGB"); u = art.width / 128
    art = art.crop((int(7*u), int(7*u), int(73*u), int(55*u)))
    side = min(art.size); left = (art.width - side) // 2; art = art.crop((left, 0, left + side, side))
    sharp = art.resize((512, 512), Image.LANCZOS).filter(ImageFilter.UnsharpMask(4, 90, 2))
    coarse = art.resize((9, 9), Image.BOX).resize((512, 512), Image.NEAREST)
    half = Image.new("L", (512, 512)); ImageDraw.Draw(half).polygon([(290, 0), (512, 0), (512, 512), (222, 512)], fill=255)
    sharp = Image.composite(sharp, coarse, half); ImageDraw.Draw(sharp).line([(290, 0), (222, 512)], fill=(240, 214, 140), width=12)
    im.paste(sharp, (0, 0), mask); save(im, "disc-hd.png")

if __name__ == "__main__": highlight(); legends(); textures()
