"""Utilidades: composición de sprites, curvas de animación y colores."""
import math
import shutil

import cv2
import numpy as np
from PIL import Image


# ---------------------------------------------------------------- colores
def hex_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mezcla(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- curvas
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out_cubic(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_out_back(p, s=1.70158):
    p = clamp(p)
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


def ease_in_out(p):
    p = clamp(p)
    return 0.5 - 0.5 * math.cos(math.pi * p)


def pop(t, inicio, dur=0.35):
    """Escala de entrada con rebote. 0 antes de `inicio`, ~1 después."""
    if t < inicio:
        return 0.0
    return max(0.0, ease_out_back((t - inicio) / dur))


def aparecer(t, inicio, dur=0.3):
    return ease_out_cubic((t - inicio) / dur) if t >= inicio else 0.0


# ---------------------------------------------------------------- sprites
def pil_a_sprite(img):
    """PIL RGBA -> numpy premultiplicado (h, w, 4) uint8."""
    if img.mode != "RGBa":
        img = img.convert("RGBA").convert("RGBa")
    return np.asarray(img).copy()


def reducir(img, factor):
    """Reduce una imagen RGBA dibujada a escala `factor` (antialias)."""
    w, h = img.size
    pm = img.convert("RGBa")
    pm = pm.resize((max(1, round(w / factor)), max(1, round(h / factor))), Image.LANCZOS)
    return np.asarray(pm).copy()


def escalar(spr, sx, sy=None):
    sy = sx if sy is None else sy
    h, w = spr.shape[:2]
    nw, nh = max(1, int(round(w * sx))), max(1, int(round(h * sy)))
    if nw == w and nh == h:
        return spr
    interp = cv2.INTER_AREA if (sx < 1 and sy < 1) else cv2.INTER_LINEAR
    return cv2.resize(spr, (nw, nh), interpolation=interp)


def pegar(frame, spr, cx, cy, escala=1.0, alfa=1.0, escala_y=None, ancla="centro"):
    """Compone un sprite premultiplicado sobre `frame` (RGB uint8) en su lugar."""
    if alfa <= 0.004 or escala <= 0.01:
        return
    sy = escala if escala_y is None else escala_y
    if abs(escala - 1) > 1e-3 or abs(sy - 1) > 1e-3:
        spr = escalar(spr, escala, sy)
    h, w = spr.shape[:2]
    x0 = int(round(cx - w / 2))
    y0 = int(round(cy - h / 2)) if ancla == "centro" else int(round(cy - h))
    H, W = frame.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x1, y1 = min(W, x0 + w), min(H, y0 + h)
    x0, y0 = max(0, x0), max(0, y0)
    if x1 <= x0 or y1 <= y0:
        return
    s = spr[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    a = s[..., 3:4].astype(np.uint16)
    rgb = s.astype(np.uint16) if frame.shape[2] == 4 else s[..., :3].astype(np.uint16)
    if alfa < 0.999:
        g = int(alfa * 256)
        rgb = (rgb * g) >> 8
        a = (a * g) >> 8
    d = frame[y0:y1, x0:x1]
    out = rgb + ((d.astype(np.uint16) * (255 - a) + 128) >> 8)
    np.minimum(out, 255, out=out)
    d[:] = out


def tamano(spr):
    return spr.shape[1], spr.shape[0]


# ---------------------------------------------------------------- ffmpeg
def ruta_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None
