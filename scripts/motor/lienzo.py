"""Composición de capas: SVG -> sprites premultiplicados, transformaciones afines y mezcla rápida."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FUENTES = Path(__file__).resolve().parents[2] / "fuentes"


# ---------------------------------------------------------------- SVG
def rasterizar(svg, ancho=None, alto=None):
    """SVG (texto) -> RGBA uint8 premultiplicado."""
    import resvg_py
    kw = {}
    if ancho:
        kw["width"] = int(ancho)
    if alto:
        kw["height"] = int(alto)
    png = resvg_py.svg_to_bytes(svg_string=svg, font_files=[str(FUENTES / "Montserrat-Variable.ttf")],
                                font_family="Montserrat", sans_serif_family="Montserrat", **kw)
    img = cv2.imdecode(np.frombuffer(bytes(png), np.uint8), cv2.IMREAD_UNCHANGED)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
    elif img.shape[2] == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    rgba = cv2.cvtColor(img, cv2.COLOR_BGRA2RGBA)
    return premultiplicar(rgba)


def premultiplicar(rgba):
    a = rgba[..., 3:4].astype(np.uint16)
    rgb = ((rgba[..., :3].astype(np.uint16) * a + 127) // 255).astype(np.uint8)
    return np.dstack([rgb, rgba[..., 3]])


def desenfocar(spr, radio):
    """Desenfoque gaussiano (sprite premultiplicado o imagen RGB)."""
    if radio <= 0.3:
        return spr
    if radio > 6:  # a un cuarto de tamaño, mucho más rápido
        h, w = spr.shape[:2]
        f = 4
        peq = cv2.resize(spr, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
        peq = cv2.GaussianBlur(peq, (0, 0), radio / f)
        return cv2.resize(peq, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(spr, (0, 0), radio)


def ampliar_borde(spr, m):
    """Agrega m píxeles transparentes alrededor (para que el desenfoque no se corte)."""
    return cv2.copyMakeBorder(spr, m, m, m, m, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))


# ---------------------------------------------------------------- sprites con pirámide (evita aliasing al reducir)
class Sprite:
    def __init__(self, img):
        self.niveles = [img]

    @property
    def img(self):
        return self.niveles[0]

    def para_escala(self, s):
        """Devuelve (imagen, factor) adecuados para dibujar a escala s."""
        k = 0
        while s * (2 ** k) < 0.55 and min(self.niveles[k].shape[:2]) > 8:
            k += 1
            if k >= len(self.niveles):
                self.niveles.append(cv2.pyrDown(self.niveles[k - 1]))
        return self.niveles[k], 2 ** k


# ---------------------------------------------------------------- matrices
def mat(a=1, b=0, c=0, d=0, e=1, f=0):
    return np.array([[a, b, c], [d, e, f], [0, 0, 1]], np.float64)


def traslacion(x, y):
    return mat(1, 0, x, 0, 1, y)


def escala(sx, sy=None):
    return mat(sx, 0, 0, 0, sy if sy is not None else sx, 0)


def rotacion(grados):
    r = np.deg2rad(grados)
    c, s = np.cos(r), np.sin(r)
    return mat(c, -s, 0, s, c, 0)


# ---------------------------------------------------------------- mezcla
def mezclar(dst, src, alfa=1.0):
    """dst RGB uint8 (vista), src RGBA premultiplicado del mismo tamaño."""
    rgb = src[..., :3].astype(np.uint16)
    a = src[..., 3:4].astype(np.uint16)
    if alfa < 0.999:
        g = int(max(0.0, alfa) * 256)
        rgb = (rgb * g) >> 8
        a = (a * g) >> 8
    out = rgb + ((dst.astype(np.uint16) * (255 - a) + 128) >> 8)
    np.minimum(out, 255, out=out)
    dst[:] = out


def componer(frame, spr, M, alfa=1.0):
    """Dibuja un Sprite (o array RGBA premultiplicado) con la matriz 3x3 M (píxel del sprite -> píxel del cuadro)."""
    if alfa <= 0.004:
        return
    if isinstance(spr, Sprite):
        s = float(np.sqrt(abs(np.linalg.det(M[:2, :2]))))
        img, f = spr.para_escala(s)
        if f != 1:
            M = M @ escala(f)
    else:
        img = spr
    h, w = img.shape[:2]
    H, W = frame.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64).T
    tp = (M @ pts)[:2]
    x0, x1 = max(0, int(np.floor(tp[0].min()))), min(W, int(np.ceil(tp[0].max())) + 1)
    y0, y1 = max(0, int(np.floor(tp[1].min()))), min(H, int(np.ceil(tp[1].max())) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    M2 = traslacion(-x0, -y0) @ M
    roi = cv2.warpAffine(img, M2[:2], (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    mezclar(frame[y0:y1, x0:x1], roi, alfa)


def desenfocar_cuadro(frame, radio):
    if radio <= 0.5:
        return frame
    H, W = frame.shape[:2]
    f = 4
    peq = cv2.resize(frame, (W // f, H // f), interpolation=cv2.INTER_AREA)
    peq = cv2.GaussianBlur(peq, (0, 0), max(0.5, radio / f))
    return cv2.resize(peq, (W, H), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- texto
@lru_cache(maxsize=32)
def fuente(size, peso=800):
    f = ImageFont.truetype(str(FUENTES / "Montserrat-Variable.ttf"), int(size))
    try:
        f.set_variation_by_axes([peso])
    except Exception:
        pass
    return f


def texto_sprite(texto, size, color=(255, 255, 255), peso=800, sombra=0.55, alfa=255):
    """Una palabra o frase en una línea, con sombra suave. Devuelve RGBA premultiplicado."""
    f = fuente(size, peso)
    x0, y0, x1, y1 = f.getbbox(texto)
    m = int(size * 0.35)
    w, h = x1 - x0 + 2 * m, int(size * 1.25) + 2 * m
    base_y = m - int(size * 0.02)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if sombra > 0:
        sh = Image.new("L", (w, h), 0)
        ImageDraw.Draw(sh).text((m - x0, base_y + size * 0.05), texto, font=f, fill=int(255 * sombra))
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.12))
        img.paste((10, 18, 24, 255), (0, 0), sh)
    capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(capa).text((m - x0, base_y), texto, font=f, fill=tuple(color) + (alfa,))
    img = Image.alpha_composite(img, capa)
    return premultiplicar(np.array(img))


def ancho_texto(texto, size, peso=800):
    return fuente(size, peso).getlength(texto)


def caja_redondeada(w, h, r, color=(18, 24, 30), alfa=0.72):
    img = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, int(w) - 1, int(h) - 1), radius=int(r),
                                          fill=tuple(color) + (int(255 * alfa),),
                                          outline=(255, 255, 255, 40), width=max(1, int(h * 0.025)))
    return premultiplicar(np.array(img))
