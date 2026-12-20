"""Fondos procedurales con profundidad de campo (SVG -> imagen desenfocada).

Sistema de coordenadas de escena: ancho 1000 unidades, alto 1000*H/W.
El fondo cubre x en [-250, 1250] y y en [-0.25*Hs, 1.25*Hs] para dejar margen al zoom de cámara.
"""
import math
import random

import cv2
import numpy as np

from .lienzo import desenfocar, rasterizar

MARGEN = 0.25
FONDOS = ("campo", "cielo", "estudio", "ciudad", "oceano", "noche", "interior", "escritorio", "carretera", "barrio", "escenario")
PRIMEROS_PLANOS = ("cultivo", "pasto", "hojas")


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix(c1, c2, t):
    a, b = _hex(c1), _hex(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _vb(Hs):
    x0, y0 = -1000 * MARGEN, -Hs * MARGEN
    return x0, y0, 1000 * (1 + 2 * MARGEN), Hs * (1 + 2 * MARGEN)


def _svg(Hs, cuerpo, defs=""):
    x0, y0, w, h = _vb(Hs)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}">'
            f'<defs>{defs}</defs>{cuerpo}</svg>')


def _cielo(Hs, arriba="#5b9bd5", horizonte="#e4f1f8", hasta=0.45):
    x0, y0, w, h = _vb(Hs)
    defs = (f'<linearGradient id="cielo" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{arriba}"/><stop offset="{(hasta * Hs - y0) / h:.3f}" stop-color="{horizonte}"/>'
            f'<stop offset="1" stop-color="{horizonte}"/></linearGradient>'
            '<radialGradient id="sol" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#fffbe8" stop-opacity="0.9"/>'
            '<stop offset="1" stop-color="#fffbe8" stop-opacity="0"/></radialGradient>'
            '<filter id="nube" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>')
    cuerpo = (f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#cielo)"/>'
              f'<ellipse cx="820" cy="{0.05 * Hs:.0f}" rx="420" ry="420" fill="url(#sol)"/>')
    return defs, cuerpo


def _nubes(rng, Hs, n=6, y_max=0.32, opac=0.95):
    out = []
    for _ in range(n):
        cx, cy = rng.uniform(-200, 1200), rng.uniform(-0.15, y_max) * Hs
        esc = rng.uniform(0.6, 1.4)
        bolas = []
        for k in range(rng.randint(4, 7)):
            bx = cx + (k - 3) * 55 * esc + rng.uniform(-20, 20)
            r = rng.uniform(40, 85) * esc
            bolas.append(f'<circle cx="{bx:.0f}" cy="{cy - r * 0.35 + rng.uniform(-15, 10):.0f}" r="{r:.0f}"/>')
        out.append(f'<g fill="#ffffff" opacity="{opac * rng.uniform(0.75, 1):.2f}" filter="url(#nube)">'
                   f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{200 * esc:.0f}" ry="{38 * esc:.0f}"/>{"".join(bolas)}</g>')
    return "".join(out)


def _cordillera(rng, Hs, base_y, alto, color, suave=0.5, pasos=14):
    x0 = -300
    pts = [(x0, base_y + 400)]
    y = base_y - alto * rng.uniform(0.3, 0.8)
    for i in range(pasos + 1):
        x = x0 + i * (1600 / pasos)
        y = base_y - alto * (0.25 + 0.75 * abs(math.sin(i * 0.9 + rng.uniform(0, 3)))) * rng.uniform(0.7, 1)
        pts.append((x, y))
    pts.append((1300, base_y + 400))
    d = f"M{pts[0][0]:.0f},{pts[0][1]:.0f} "
    for (xa, ya), (xb, yb) in zip(pts[1:-1], pts[2:-1]):
        mx = (xa + xb) / 2
        d += f"Q{xa:.0f},{ya:.0f} {mx:.0f},{(ya + yb) / 2:.0f} "
    d += f"L{pts[-2][0]:.0f},{pts[-2][1]:.0f} L{pts[-1][0]:.0f},{pts[-1][1]:.0f} Z"
    return f'<path d="{d}" fill="{color}"/>'


def _hoja(x, y, largo, ancho, ang, c1, c2, gid):
    # hoja lanceolada con nervio central
    r = math.radians(ang)
    dx, dy = math.sin(r) * largo, -math.cos(r) * largo
    nx, ny = math.cos(r) * ancho, math.sin(r) * ancho
    tx, ty = x + dx, y + dy
    d = (f"M{x:.1f},{y:.1f} Q{x + dx * 0.45 + nx:.1f},{y + dy * 0.45 + ny:.1f} {tx:.1f},{ty:.1f} "
         f"Q{x + dx * 0.45 - nx:.1f},{y + dy * 0.45 - ny:.1f} {x:.1f},{y:.1f}Z")
    return (f'<path d="{d}" fill="url(#{gid})"/>'
            f'<path d="M{x:.1f},{y:.1f} Q{x + dx * 0.5 + nx * 0.15:.1f},{y + dy * 0.5 + ny * 0.15:.1f} {tx:.1f},{ty:.1f}" '
            f'stroke="{c2}" stroke-opacity="0.45" stroke-width="{max(0.6, ancho * 0.08):.1f}" fill="none"/>')


def _planta(rng, x, y, tam, gid, c2):
    hojas = []
    n = rng.randint(4, 7)
    for k in range(n):
        ang = -70 + 140 * k / (n - 1) + rng.uniform(-10, 10)
        largo = tam * rng.uniform(0.7, 1.15) * (1 - abs(ang) / 260)
        hojas.append(_hoja(x, y, largo, largo * 0.16, ang, None, c2, gid))
    return "".join(hojas)


def _defs_hojas():
    return ('<linearGradient id="hoja" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8fd36a"/>'
            '<stop offset="0.55" stop-color="#4caf50"/><stop offset="1" stop-color="#2e7d32"/></linearGradient>'
            '<linearGradient id="hoja2" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a5e07c"/>'
            '<stop offset="0.6" stop-color="#5cb85c"/><stop offset="1" stop-color="#2f6f34"/></linearGradient>')


# ---------------------------------------------------------------- fondos
def svg_campo(rng, Hs, color=None):
    hz = 0.47 * Hs
    defs, cuerpo = _cielo(Hs, "#5d9fd6", "#e6f2f7", 0.47)
    defs += _defs_hojas() + (
        '<linearGradient id="suelo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a9a5a"/>'
        '<stop offset="0.12" stop-color="#8a6b4c"/><stop offset="1" stop-color="#4a3222"/></linearGradient>'
        '<linearGradient id="monte" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f9a74"/>'
        '<stop offset="1" stop-color="#3f7a55"/></linearGradient>')
    cuerpo += _nubes(rng, Hs, 7, 0.3)
    cuerpo += _cordillera(rng, Hs, hz, 0.16 * Hs, "#a9c9cf", pasos=10)
    cuerpo += _cordillera(rng, Hs, hz + 0.01 * Hs, 0.1 * Hs, "url(#monte)", pasos=12)
    x0, y0, w, h = _vb(Hs)
    cuerpo += f'<rect x="{x0}" y="{hz:.0f}" width="{w}" height="{Hs * 1.3 - hz:.0f}" fill="url(#suelo)"/>'
    # franja verde lejana
    cuerpo += f'<rect x="{x0}" y="{hz:.0f}" width="{w}" height="{0.035 * Hs:.0f}" fill="#6f9e4f" opacity="0.9"/>'
    # surcos con plantas en perspectiva
    y = hz + 0.03 * Hs
    fila = 0
    while y < Hs * 1.3:
        p = (y - hz) / (Hs - hz)  # 0 lejos, 1 cerca
        tam = 8 + 140 * p ** 1.6
        esp = tam * 0.9
        cuerpo += f'<rect x="{x0}" y="{y - tam * 0.05:.0f}" width="{w}" height="{tam * 0.12:.1f}" fill="#3b2a1c" opacity="0.35"/>'
        x = x0 + rng.uniform(0, esp)
        while x < 1300:
            cuerpo += _planta(rng, x + rng.uniform(-esp * 0.2, esp * 0.2), y, tam, "hoja" if fila % 2 else "hoja2", "#1e4d22")
            x += esp
        y += max(6, tam * 0.42)
        fila += 1
    return _svg(Hs, cuerpo, defs)


def svg_cielo(rng, Hs, color=None):
    defs, cuerpo = _cielo(Hs, color or "#4f93d2", "#dcecf7", 1.0)
    cuerpo += _nubes(rng, Hs, 10, 1.1)
    return _svg(Hs, cuerpo, defs)


def svg_estudio(rng, Hs, color=None):
    c = color or "#6fbf73"
    claro, oscuro = _mix(c, "#ffffff", 0.55), _mix(c, "#0b1a12", 0.55)
    x0, y0, w, h = _vb(Hs)
    defs = (f'<radialGradient id="fondo" cx="0.5" cy="0.42" r="0.75"><stop offset="0" stop-color="{claro}"/>'
            f'<stop offset="1" stop-color="{oscuro}"/></radialGradient>'
            '<linearGradient id="arriba" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8ec5f0" stop-opacity="0.85"/>'
            '<stop offset="0.45" stop-color="#8ec5f0" stop-opacity="0"/></linearGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#fondo)"/>'
    cuerpo += f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#arriba)"/>'
    for _ in range(70):
        cy = rng.uniform(0.35, 1.25) * Hs
        col = _mix(c, "#ffffff", rng.uniform(0.0, 0.7)) if rng.random() < 0.7 else _mix(c, "#000000", 0.3)
        cuerpo += (f'<circle cx="{rng.uniform(-250, 1250):.0f}" cy="{cy:.0f}" r="{rng.uniform(20, 110):.0f}" '
                   f'fill="{col}" opacity="{rng.uniform(0.12, 0.5):.2f}"/>')
    return _svg(Hs, cuerpo, defs)


def svg_ciudad(rng, Hs, color=None):
    hz = 0.62 * Hs
    defs, cuerpo = _cielo(Hs, color or "#5a8fc9", "#f2e6d8", 0.62)
    cuerpo += _nubes(rng, Hs, 5, 0.3, 0.8)
    for capa, (tono, alto, ancho) in enumerate([("#a7b8c8", 0.32, 90), ("#7f93a8", 0.24, 120), ("#5b6e83", 0.16, 150)]):
        x = -300 + rng.uniform(0, 60)
        while x < 1300:
            bw = ancho * rng.uniform(0.6, 1.3)
            bh = alto * Hs * rng.uniform(0.4, 1.0)
            y = hz + capa * 0.05 * Hs - bh
            cuerpo += f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw:.0f}" height="{bh + 0.5 * Hs:.0f}" fill="{tono}"/>'
            for vy in np.arange(y + 15, y + bh, 28):
                for vx in np.arange(x + 10, x + bw - 14, 22):
                    if rng.random() < 0.35:
                        cuerpo += f'<rect x="{vx:.0f}" y="{vy:.0f}" width="9" height="13" fill="#fff6d5" opacity="0.5"/>'
            x += bw + rng.uniform(4, 20)
    cuerpo += f'<rect x="-250" y="{hz + 0.12 * Hs:.0f}" width="1500" height="{Hs:.0f}" fill="#4a5560"/>'
    return _svg(Hs, cuerpo, defs)


def svg_oceano(rng, Hs, color=None):
    hz = 0.48 * Hs
    defs, cuerpo = _cielo(Hs, "#4f98d8", "#e9f4fa", 0.48)
    mar = color or "#1f7fb5"
    defs += (f'<linearGradient id="mar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mix(mar, "#ffffff", 0.35)}"/>'
             f'<stop offset="1" stop-color="{_mix(mar, "#001020", 0.45)}"/></linearGradient>')
    cuerpo += _nubes(rng, Hs, 6, 0.3)
    cuerpo += f'<rect x="-250" y="{hz:.0f}" width="1500" height="{Hs:.0f}" fill="url(#mar)"/>'
    y = hz + 8
    while y < Hs * 1.25:
        p = (y - hz) / Hs
        for _ in range(int(6 + 10 * (1 - p))):
            x, l = rng.uniform(-250, 1250), 20 + 120 * p
            cuerpo += f'<rect x="{x:.0f}" y="{y:.0f}" width="{l:.0f}" height="{1 + 4 * p:.1f}" fill="#ffffff" opacity="{0.15 + 0.2 * rng.random():.2f}"/>'
        y += 6 + 60 * p
    return _svg(Hs, cuerpo, defs)


def svg_noche(rng, Hs, color=None):
    c = color or "#1b2a5a"
    x0, y0, w, h = _vb(Hs)
    defs = (f'<linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05070f"/>'
            f'<stop offset="1" stop-color="{c}"/></linearGradient>'
            '<radialGradient id="luna" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#dfe8ff" stop-opacity="0.6"/>'
            '<stop offset="1" stop-color="#dfe8ff" stop-opacity="0"/></radialGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#n)"/>'
    cuerpo += f'<circle cx="760" cy="{0.15 * Hs:.0f}" r="260" fill="url(#luna)"/>'
    for _ in range(260):
        cuerpo += (f'<circle cx="{rng.uniform(-250, 1250):.0f}" cy="{rng.uniform(-0.25, 1.25) * Hs:.0f}" '
                   f'r="{rng.uniform(0.8, 3.2):.1f}" fill="#ffffff" opacity="{rng.uniform(0.3, 1):.2f}"/>')
    return _svg(Hs, cuerpo, defs)


def svg_interior(rng, Hs, color=None):
    c = color or "#e8e1d6"
    hz = 0.66 * Hs
    x0, y0, w, h = _vb(Hs)
    defs = (f'<linearGradient id="pared" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mix(c, "#000000", 0.12)}"/>'
            f'<stop offset="1" stop-color="{_mix(c, "#ffffff", 0.3)}"/></linearGradient>'
            f'<linearGradient id="piso" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mix(c, "#6b4f3a", 0.55)}"/>'
            f'<stop offset="1" stop-color="{_mix(c, "#2b1d14", 0.7)}"/></linearGradient>'
            '<radialGradient id="luz" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#fff8e6" stop-opacity="0.7"/>'
            '<stop offset="1" stop-color="#fff8e6" stop-opacity="0"/></radialGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#pared)"/>'
    cuerpo += f'<rect x="120" y="{0.12 * Hs:.0f}" width="340" height="{0.3 * Hs:.0f}" rx="14" fill="#cfe6f5" opacity="0.8"/>'
    cuerpo += f'<ellipse cx="300" cy="{0.3 * Hs:.0f}" rx="600" ry="{0.4 * Hs:.0f}" fill="url(#luz)"/>'
    cuerpo += f'<rect x="{x0}" y="{hz:.0f}" width="{w}" height="{Hs:.0f}" fill="url(#piso)"/>'
    return _svg(Hs, cuerpo, defs)


def svg_escritorio(rng, Hs, color=None):
    """Mesa de madera vista desde arriba con luz de lámpara."""
    c = color or "#8a5a32"
    x0, y0, w, h = _vb(Hs)
    defs = ('<radialGradient id="luz" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffd9a0" stop-opacity="0.45"/>'
            '<stop offset="1" stop-color="#ffd9a0" stop-opacity="0"/></radialGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{c}"/>'
    y = y0
    while y < y0 + h:
        alto = rng.uniform(110, 170)
        tono = _mix(c, "#000000", rng.uniform(0.0, 0.2)) if rng.random() < 0.5 else _mix(c, "#ffffff", rng.uniform(0.0, 0.08))
        cuerpo += f'<rect x="{x0}" y="{y:.0f}" width="{w}" height="{alto:.0f}" fill="{tono}"/>'
        for _ in range(9):
            yy = y + rng.uniform(5, alto - 5)
            cuerpo += (f'<path d="M{x0},{yy:.0f} Q{rng.uniform(0, 500):.0f},{yy + rng.uniform(-12, 12):.0f} 500,{yy + rng.uniform(-6, 6):.0f} '
                       f'T{x0 + w},{yy + rng.uniform(-10, 10):.0f}" stroke="{_mix(c, "#000000", 0.35)}" stroke-width="{rng.uniform(1, 3):.1f}" '
                       f'fill="none" opacity="{rng.uniform(0.15, 0.4):.2f}"/>')
        cuerpo += f'<rect x="{x0}" y="{y + alto - 3:.0f}" width="{w}" height="4" fill="#2a160a" opacity="0.5"/>'
        y += alto
    cuerpo += f'<ellipse cx="500" cy="{0.5 * Hs:.0f}" rx="800" ry="{0.6 * Hs:.0f}" fill="url(#luz)"/>'
    return _svg(Hs, cuerpo, defs)


def _arbolitos(rng, Hs, base, color, n=10):
    out = ""
    for _ in range(n):
        x, a = rng.uniform(-250, 1250), rng.uniform(140, 260)
        out += (f'<rect x="{x - 6:.0f}" y="{base - 40:.0f}" width="12" height="60" fill="{color}"/>'
                f'<ellipse cx="{x:.0f}" cy="{base - a * 0.6:.0f}" rx="{a * 0.38:.0f}" ry="{a * 0.6:.0f}" fill="{color}"/>')
    return out


def svg_carretera(rng, Hs, color=None):
    """Carretera de noche con árboles, ideal para retenes, viajes y tránsito."""
    cielo = color or "#1b2a6b"
    x0, y0, w, h = _vb(Hs)
    hz = 0.6 * Hs
    defs = (f'<linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070b1e"/>'
            f'<stop offset="0.6" stop-color="{cielo}"/><stop offset="1" stop-color="{_mix(cielo, "#ffffff", 0.15)}"/></linearGradient>'
            '<linearGradient id="via" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3d48"/>'
            '<stop offset="1" stop-color="#22242b"/></linearGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{hz - y0 + 10:.0f}" fill="url(#n)"/>'
    for _ in range(120):
        cuerpo += (f'<circle cx="{rng.uniform(-250, 1250):.0f}" cy="{rng.uniform(-0.25, 0.5) * Hs:.0f}" r="{rng.uniform(0.8, 2.4):.1f}" '
                   f'fill="#ffffff" opacity="{rng.uniform(0.3, 0.9):.2f}"/>')
    cuerpo += _cordillera(rng, Hs, hz, 0.08 * Hs, _mix(cielo, "#000000", 0.35), pasos=8)
    cuerpo += _arbolitos(rng, Hs, hz + 5, _mix(cielo, "#000000", 0.55), 12)
    cuerpo += f'<rect x="{x0}" y="{hz:.0f}" width="{w}" height="{0.04 * Hs:.0f}" fill="#2b3a2e"/>'
    cuerpo += f'<rect x="{x0}" y="{hz + 0.04 * Hs:.0f}" width="{w}" height="{Hs * 1.3:.0f}" fill="url(#via)"/>'
    cuerpo += f'<rect x="{x0}" y="{hz + 0.045 * Hs:.0f}" width="{w}" height="8" fill="#e8e8e8"/>'
    x = x0
    while x < 1250:
        cuerpo += f'<rect x="{x:.0f}" y="{0.93 * Hs:.0f}" width="90" height="12" rx="3" fill="#f2c14e"/>'
        x += 160
    return _svg(Hs, cuerpo, defs)


def svg_barrio(rng, Hs, color=None):
    """Calle de ciudad con edificios de colores y vitrinas iluminadas."""
    x0, y0, w, h = _vb(Hs)
    acera = 0.66 * Hs
    defs = ('<linearGradient id="vit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3c4"/>'
            '<stop offset="1" stop-color="#ffd27a"/></linearGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#1a1630"/>'
    colores = ["#d98a2b", "#2f8f94", "#c94a5a", "#6b4fb3", "#3d7fc4", "#d46a3a"]
    x = x0
    k = rng.randint(0, 5)
    while x < 1250:
        bw = rng.uniform(230, 330)
        c = colores[k % len(colores)]
        k += 1
        top = rng.uniform(-0.3, -0.05) * Hs
        cuerpo += f'<rect x="{x:.0f}" y="{top:.0f}" width="{bw:.0f}" height="{acera - top:.0f}" fill="{_mix(c, "#000000", 0.25)}"/>'
        for vy in np.arange(top + 60, acera - 0.17 * Hs, 120):
            for vx in np.arange(x + 30, x + bw - 60, 85):
                luz = rng.random() < 0.55
                cuerpo += (f'<rect x="{vx:.0f}" y="{vy:.0f}" width="52" height="66" rx="4" '
                           f'fill="{"#f7d58a" if luz else _mix(c, "#000000", 0.55)}" opacity="{0.9 if luz else 1}"/>')
        cuerpo += f'<rect x="{x + 12:.0f}" y="{acera - 0.15 * Hs:.0f}" width="{bw - 24:.0f}" height="20" fill="{_mix(c, "#ffffff", 0.35)}"/>'
        cuerpo += f'<rect x="{x + 22:.0f}" y="{acera - 0.14 * Hs:.0f}" width="{bw - 44:.0f}" height="{0.14 * Hs:.0f}" fill="url(#vit)" opacity="0.9"/>'
        x += bw
    cuerpo += f'<rect x="{x0}" y="{acera:.0f}" width="{w}" height="{0.04 * Hs:.0f}" fill="#9a9aa6"/>'
    cuerpo += f'<rect x="{x0}" y="{acera + 0.04 * Hs:.0f}" width="{w}" height="{Hs:.0f}" fill="#4a4b57"/>'
    for _ in range(30):
        cx, cy = rng.uniform(-250, 1250), rng.uniform(acera + 0.06 * Hs, 1.2 * Hs)
        cuerpo += f'<path d="M{cx:.0f},{cy:.0f} l{rng.uniform(20, 60):.0f},{rng.uniform(-10, 10):.0f} l{rng.uniform(10, 40):.0f},{rng.uniform(5, 20):.0f}" stroke="#3a3b45" stroke-width="3" fill="none"/>'
    return _svg(Hs, cuerpo, defs)


def svg_escenario(rng, Hs, color=None):
    """Fondo institucional: cortina azul a franjas con un foco de luz (ruedas de prensa, anuncios)."""
    c = color or "#1d4fa8"
    x0, y0, w, h = _vb(Hs)
    defs = ('<radialGradient id="foco" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#9cc4ff" stop-opacity="0.75"/>'
            '<stop offset="1" stop-color="#9cc4ff" stop-opacity="0"/></radialGradient>')
    cuerpo = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{_mix(c, "#000000", 0.35)}"/>'
    x = x0
    while x < 1250:
        cuerpo += f'<rect x="{x:.0f}" y="{y0}" width="62" height="{h}" fill="{c}"/><rect x="{x + 62:.0f}" y="{y0}" width="6" height="{h}" fill="{_mix(c, "#ffffff", 0.25)}" opacity="0.5"/>'
        x += 120
    cuerpo += f'<ellipse cx="500" cy="{0.45 * Hs:.0f}" rx="420" ry="{0.4 * Hs:.0f}" fill="url(#foco)"/>'
    return _svg(Hs, cuerpo, defs)


# ---------------------------------------------------------------- primeros planos (capa delante de los objetos)
def svg_primer_plano(tipo, rng, Hs):
    """Franja de follaje para la parte baja de la escena, con fondo transparente."""
    defs = _defs_hojas()
    cuerpo = ""
    if tipo == "cultivo":
        for _ in range(14):
            x, y = rng.uniform(-250, 1250), rng.uniform(1.0, 1.2) * Hs
            cuerpo += _planta(rng, x, y, rng.uniform(330, 520), rng.choice(["hoja", "hoja2"]), "#1e4d22")
    elif tipo == "pasto":
        for _ in range(500):
            x, y = rng.uniform(-250, 1250), rng.uniform(1.0, 1.25) * Hs
            l, a = rng.uniform(80, 220), rng.uniform(-25, 25)
            cuerpo += _hoja(x, y, l, l * 0.05, a, None, "#1e4d22", rng.choice(["hoja", "hoja2"]))
    elif tipo == "hojas":
        for _ in range(9):
            lado = rng.choice([-1, 1])
            x = 500 + lado * rng.uniform(450, 720)
            y = rng.uniform(0.75, 1.2) * Hs
            cuerpo += _hoja(x, y, rng.uniform(260, 420), rng.uniform(55, 90), -lado * rng.uniform(30, 75), None, "#1e4d22", "hoja")
    return _svg(Hs, cuerpo, defs)


GENERADORES = {"campo": svg_campo, "cielo": svg_cielo, "estudio": svg_estudio, "ciudad": svg_ciudad,
               "oceano": svg_oceano, "noche": svg_noche, "interior": svg_interior, "escritorio": svg_escritorio,
               "carretera": svg_carretera, "barrio": svg_barrio, "escenario": svg_escenario}
DESENFOQUE = {"campo": 1.0, "cielo": 1.0, "estudio": 2.2, "ciudad": 1.2, "oceano": 1.0, "noche": 0.6, "interior": 1.5,
              "escritorio": 0.35, "carretera": 0.3, "barrio": 0.45, "escenario": 0.6}


def crear_fondo(spec, W, H, semilla, svg_propio=None):
    """Devuelve la imagen RGB del fondo (1.5W x 1.5H) ya desenfocada según la profundidad."""
    spec = spec if isinstance(spec, dict) else {"tipo": spec or "estudio"}
    tipo = "propio" if svg_propio else spec.get("tipo", "estudio")
    rng = random.Random(semilla)
    Hs = 1000 * H / W
    Wb, Hb = int(W * (1 + 2 * MARGEN)), int(H * (1 + 2 * MARGEN))
    svg = svg_propio if svg_propio else GENERADORES[tipo](rng, Hs, spec.get("color"))
    img = rasterizar(svg, Wb) if svg_propio else rasterizar(svg, Wb, Hb)
    if img.shape[1] != Wb or img.shape[0] != Hb:
        img = cv2.resize(img, (Wb, Hb), interpolation=cv2.INTER_AREA)
    # componer sobre negro (el SVG suele ser opaco)
    rgb = np.ascontiguousarray(img[..., :3])
    fuerza = float(spec.get("desenfoque", 1.0)) * DESENFOQUE.get(tipo, 1.0)
    if fuerza > 0:
        base = W / 1080
        lejos = desenfocar(rgb, 14 * fuerza * base)
        cerca = desenfocar(rgb, 3.5 * fuerza * base)
        # más desenfoque arriba (lejos) que abajo (cerca)
        ys = np.linspace(-MARGEN, 1 + MARGEN, Hb)
        m = np.clip((ys - 0.42) / 0.45, 0, 1).astype(np.float32)
        if tipo in ("estudio", "noche", "interior", "cielo", "propio", "escritorio", "escenario"):
            m[:] = 0.2
        elif tipo in ("carretera", "barrio"):
            m = np.clip(m + 0.5, 0, 1)
        m3 = np.repeat(m[:, None, None], 1, 0)
        rgb = (lejos * (1 - m3) + cerca * m3).astype(np.uint8)
    return rgb


def crear_primer_plano(tipo, W, H, semilla, desenfoque=1.0):
    if not tipo:
        return None
    rng = random.Random(semilla + 99)
    Hs = 1000 * H / W
    Wb, Hb = int(W * (1 + 2 * MARGEN)), int(H * (1 + 2 * MARGEN))
    img = rasterizar(svg_primer_plano(tipo, rng, Hs), Wb, Hb)
    if img.shape[1] != Wb or img.shape[0] != Hb:
        img = cv2.resize(img, (Wb, Hb), interpolation=cv2.INTER_AREA)
    return desenfocar(img, 5 * desenfoque * W / 1080)
