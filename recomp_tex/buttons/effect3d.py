"""Efecto 3D para las caras de los botones, con la forma del original: cara inclinada, canto con grosor, bisel y brillo.
Lo usa button_icons.py."""
import numpy as np
from PIL import Image, ImageFilter


def en_gris(cara, gris):
    """Cambia el plastico negro por el gris del boton original; el simbolo conserva su color."""
    a = np.asarray(cara.convert('RGB')).astype(float)
    m = np.clip((a.max(2) - a.min(2) - 25) / 90, 0, 1)[..., None]  # el simbolo es lo unico con color
    H, W = m.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    m = m * (np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) < .85)[..., None]
    vivo = np.median(a[m[..., 0] > .95], 0)
    return Image.fromarray((np.array(gris) * (1 - m) + vivo * m).astype(np.uint8))


def gris_original(casilla):
    """El gris de la tapa del boton original (casilla de 20 x 20): el tono mas comun sin color."""
    a = np.asarray(casilla.convert('RGBA')).astype(float)[2:12, 3:17]
    a = a[(a[..., 3] > 200) & (a[..., :3].max(2) - a[..., :3].min(2) < 16)][:, :3]
    return np.median(a, 0)


def volumen(cara, C=80, z=6):
    """cara: RGBA del boton visto de frente, recortado a su circulo. Devuelve la casilla C x C con volumen."""
    n = C * z
    w, h, grosor = round(n * .97), round(n * .60), round(n * .17)
    x0, y0 = (n - w) // 2, (n - h - grosor) // 2
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    cx, cy = x0 + w / 2, y0 + h / 2
    r = np.hypot((xx - cx) / (w / 2), (yy - cy) / (h / 2))
    tapa = r <= 1
    abajo = np.hypot((xx - cx) / (w / 2), (yy - cy - grosor) / (h / 2)) <= 1
    cuerpo = tapa | abajo | ((abs(xx - cx) <= w / 2) & (yy >= cy) & (yy <= cy + grosor))
    a = np.asarray(cara.convert('RGBA')).astype(float)
    H, W = a.shape[:2]
    marco = np.hypot((np.mgrid[0:H, 0:W][1] - W / 2) / (W / 2), (np.mgrid[0:H, 0:W][0] - H / 2) / (H / 2))
    base = np.median(a[(marco > .80) & (marco < .88)][:, :3], 0)  # color del plastico junto al borde
    # la cara se amplia un 8% para que el contorno de la hoja quede fuera: el borde lo pone el bisel
    m = .04
    plano = cara.convert('RGB').crop((int(W * m), int(H * m), int(W * (1 - m)), int(H * (1 - m)))).resize((w, h), Image.LANCZOS)
    img = np.zeros((n, n, 3))
    u = (xx - cx) / (w / 2)
    claro = np.clip(base, 38, 255)
    luz = .60 - .30 * u + .25 * np.exp(-((u + .55) / .16) ** 2)  # canto: luz por la izquierda y un reflejo vertical
    img[:] = claro * np.clip(luz, .15, 1)[..., None]
    fondo = np.zeros((n, n, 3))
    fondo[y0:y0 + h, x0:x0 + w] = np.asarray(plano).astype(float)
    v = (yy - cy) / (h / 2)
    sombra = 1.12 - .16 * v - .10 * u
    arriba = fondo * sombra[..., None]
    brillo = np.clip(1 - np.hypot((u + .18) / .80, (v + .58) / .40), 0, 1) ** .8 * 62
    arriba += brillo[..., None]
    aro = np.clip((r - .89) / .03, 0, 1)
    lado = np.clip(.5 - .45 * u - .55 * v, 0, 1)  # bisel: claro arriba a la izquierda, oscuro abajo a la derecha
    bisel = claro * (.55 + .5 * lado)[..., None] + 125 * (lado ** 1.5)[..., None]
    arriba = arriba * (1 - aro[..., None]) + bisel * aro[..., None]
    img = np.where(tapa[..., None], arriba, img)
    alfa = Image.fromarray((cuerpo * 255).astype(np.uint8))
    borde = np.asarray(alfa.filter(ImageFilter.MinFilter(2 * (z // 2) + 3))) < 128
    img[borde] *= .35  # contorno oscuro: se lee sobre fondos claros
    al = cuerpo[..., None] * 255.0
    pm = np.dstack([np.clip(img, 0, 255) * (al / 255), al]).astype(np.uint8)
    b = np.asarray(Image.fromarray(pm, 'RGBA').resize((C, C), Image.LANCZOS)).astype(float)
    s = np.where(b[..., 3:] > 1, b[..., 3:], 1)
    return Image.fromarray(np.dstack([np.clip(b[..., :3] * 255 / s, 0, 255), b[..., 3:]]).astype(np.uint8), 'RGBA')
