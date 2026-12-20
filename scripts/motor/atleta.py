"""Atleta articulado (vista de frente) que hace ejercicios: cada cuadro se arma un SVG con la pose del momento.

Pose (todos opcionales):
  brazo_i, brazo_d   abducción del brazo en grados (0 = abajo, 90 = horizontal, 180 = arriba)
  codo_i, codo_d     flexión del codo en grados
  corto_i, corto_d   escorzo del brazo (1 = de lado, 0.35 = apuntando a la cámara)
  pierna_i, pierna_d separación de la pierna en grados
  rodilla_i/_d       elevación de rodilla 0..1 (marcha)
  agachar            0..1 (sentadilla)
  salto              desplazamiento vertical en px del dibujo (negativo = arriba)
  inclinar           inclinación lateral del tronco en grados (+ hacia la izquierda del espectador)
  giro               -1..1 torsión del tronco
  cabeza             inclinación de la cabeza en grados
  hombros            px que suben los hombros
"""
import math

from .integrados import _e, _mix

SUELO = 585
L_MUSLO, L_PIERNA = 122, 118
L_BRAZO, L_ANTEBRAZO = 92, 86


def _rot(x, y, g):
    r = math.radians(g)
    return x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)


def _p(x, y):
    return f"{x:.1f},{y:.1f}"


# ---------------------------------------------------------------- ejercicios
def _ola(f):
    return math.sin(2 * math.pi * f)


def _ida(f):
    return 0.5 - 0.5 * math.cos(2 * math.pi * f)


def pose_ejercicio(nombre, f):
    """f = fase 0..1 del ciclo."""
    s = _ola(f)
    if nombre == "cuello":
        return dict(cabeza=24 * s, brazo_i=6, brazo_d=6)
    if nombre == "hombros":
        return dict(hombros=20 * _ida(f), brazo_i=6, brazo_d=6)
    if nombre == "circulos_brazos":
        return dict(brazo_i=90 + 12 * s, brazo_d=90 + 12 * s, corto_i=1 - 0.1 * (1 + math.cos(2 * math.pi * f)) / 2,
                    corto_d=1 - 0.1 * (1 + math.cos(2 * math.pi * f)) / 2, pierna_i=6, pierna_d=6)
    if nombre == "torsion":
        g = s
        return dict(giro=g, brazo_i=88, brazo_d=88, codo_i=0, codo_d=0, corto_i=1 - 0.5 * max(0, g),
                    corto_d=1 - 0.5 * max(0, -g), pierna_i=8, pierna_d=8)
    if nombre == "inclinacion":
        k = s
        return dict(inclinar=16 * k, brazo_d=20 + 150 * max(0, k), brazo_i=20 + 150 * max(0, -k),
                    codo_d=15 * max(0, k), codo_i=15 * max(0, -k), pierna_i=8, pierna_d=8)
    if nombre == "marcha":
        a, b = max(0, s), max(0, -s)
        return dict(rodilla_i=a, rodilla_d=b, brazo_i=12 + 30 * b, brazo_d=12 + 30 * a, codo_i=70 * b, codo_d=70 * a,
                    corto_i=1 - 0.4 * b, corto_d=1 - 0.4 * a, salto=-6 * abs(s))
    if nombre == "sentadilla":
        k = _ida(f)
        return dict(agachar=k, brazo_i=10 + 75 * k, brazo_d=10 + 75 * k, corto_i=1 - 0.6 * k, corto_d=1 - 0.6 * k,
                    pierna_i=10, pierna_d=10)
    if nombre == "tijeras":
        k = _ida(f)
        return dict(brazo_i=12 + 158 * k, brazo_d=12 + 158 * k, pierna_i=3 + 15 * k, pierna_d=3 + 15 * k,
                    salto=-28 * abs(math.sin(2 * math.pi * f)))
    if nombre == "estirar":
        k = _ida(f)
        return dict(brazo_i=150 + 25 * k, brazo_d=150 + 25 * k, salto=-10 * k, codo_i=10 - 10 * k, codo_d=10 - 10 * k)
    if nombre == "saludo":
        return dict(brazo_d=150 + 15 * s, codo_d=25 + 20 * s, brazo_i=8)
    if nombre == "trote":
        a, b = max(0, s), max(0, -s)
        return dict(rodilla_i=0.55 * a, rodilla_d=0.55 * b, brazo_i=18 + 25 * b, brazo_d=18 + 25 * a, codo_i=80, codo_d=80,
                    corto_i=1 - 0.35 * b, corto_d=1 - 0.35 * a, salto=-18 * abs(s))
    if nombre == "tocar_pies":
        k = _ida(f)
        return dict(agachar=0.25 * k, brazo_i=10 + 15 * k, brazo_d=10 + 15 * k, corto_i=1 - 0.5 * k, corto_d=1 - 0.5 * k,
                    cabeza=0, hombros=-10 * k)
    return dict(brazo_i=8, brazo_d=8)  # de pie


EJERCICIOS = {"cuello": 0.45, "hombros": 0.7, "circulos_brazos": 0.9, "torsion": 0.45, "inclinacion": 0.35,
              "marcha": 0.9, "sentadilla": 0.4, "tijeras": 1.1, "estirar": 0.35, "saludo": 0.8, "trote": 1.6,
              "tocar_pies": 0.4, "quieto": 0.5}


def cuantizar(p):
    out = {}
    for k, v in p.items():
        out[k] = round(v / 2) * 2 if k in ("brazo_i", "brazo_d", "codo_i", "codo_d", "pierna_i", "pierna_d",
                                            "inclinar", "cabeza") else round(v * 40) / 40 if k in (
            "corto_i", "corto_d", "rodilla_i", "rodilla_d", "agachar", "giro") else round(v)
    return tuple(sorted(out.items()))


# ---------------------------------------------------------------- dibujo
def svg_atleta(pose, d):
    P = dict(pose)
    g = lambda k, v=0.0: float(P.get(k, v))
    piel = d.get("piel", "#b97a4a")
    camisa = d.get("ropa", "#e5533d")
    short = d.get("pantalon", "#24314f")
    pelo = d.get("cabello", "#1d1611")
    tenis = d.get("tenis", "#f4f4f4")
    largo = bool(d.get("pantalon_largo"))
    sombra_piel = _mix(piel, "#000000", 0.18)
    cam_os = _mix(camisa, "#000000", 0.2)

    salto = g("salto")
    agachar = g("agachar")
    suelo = SUELO + salto
    cad = (200.0, 330 + 105 * agachar + salto)
    incl = g("inclinar")
    giro = g("giro")
    # hombros
    sx, sy = _rot(0, -158, -incl)
    hom = (cad[0] + sx, cad[1] + sy - g("hombros"))
    media = 58 * (1 - 0.3 * abs(giro))
    partes = []

    # ---- piernas
    for lado in (-1, 1):
        k = g("rodilla_i" if lado < 0 else "rodilla_d")
        sep = math.radians(g("pierna_i" if lado < 0 else "pierna_d", 6))
        cadera = (cad[0] + lado * 32, cad[1] + 12)
        base_x = cadera[0] + lado * math.sin(sep) * (L_MUSLO + L_PIERNA)
        if k > 0.01:
            rod = (cadera[0] + lado * 4 * k, cadera[1] + L_MUSLO * (1 - 0.78 * k))
            tob = (rod[0] - lado * 4 * k, rod[1] + L_PIERNA * (1 - 0.1 * k) + 0 * k)
            tob = (tob[0], min(tob[1], suelo - 8 - 120 * k))
        else:
            tob = (base_x, suelo - 8)
            dx, dy = tob[0] - cadera[0], tob[1] - cadera[1]
            dist = math.hypot(dx, dy)
            if dist >= L_MUSLO + L_PIERNA - 0.5:
                rod = (cadera[0] + dx * L_MUSLO / dist, cadera[1] + dy * L_MUSLO / dist)
            else:
                a = (L_MUSLO ** 2 - L_PIERNA ** 2 + dist ** 2) / (2 * dist)
                h = math.sqrt(max(0.0, L_MUSLO ** 2 - a ** 2))
                mx, my = cadera[0] + dx * a / dist, cadera[1] + dy * a / dist
                nx, ny = -dy / dist, dx / dist
                if nx * lado < 0:
                    nx, ny = -nx, -ny
                rod = (mx + nx * h, my + ny * h)
        col_pierna = short if largo else piel
        partes.append(f'<path d="M{_p(*rod)} L{_p(*tob)}" stroke="{col_pierna}" stroke-width="30" stroke-linecap="round"/>')
        partes.append(f'<path d="M{_p(*cadera)} L{_p(*rod)}" stroke="{short}" stroke-width="40" stroke-linecap="round"/>')
        if k > 0.3:  # rodilla hacia la cámara
            partes.append(f'<circle cx="{rod[0]:.1f}" cy="{rod[1]:.1f}" r="{20 + 6 * k:.1f}" fill="{piel if not largo else short}"/>')
        partes.append(f'<ellipse cx="{tob[0] + lado * 10:.1f}" cy="{tob[1] + 10:.1f}" rx="31" ry="14" fill="{tenis}" stroke="#8d969d" stroke-width="3"/>')
    # short (pelvis)
    partes.append(f'<rect x="{cad[0] - 58:.1f}" y="{cad[1] - 14:.1f}" width="116" height="56" rx="18" fill="{short}"/>')

    # ---- tronco
    def tr(x, y):
        rx, ry = _rot(x, y, -incl)
        return cad[0] + rx, cad[1] + ry
    hi, hd = tr(-50, 0), tr(50, 0)
    si = (hom[0] - media - 6, hom[1] + 6)
    sd = (hom[0] + media + 6, hom[1] + 6)
    partes.append(f'<path d="M{_p(*hi)} L{_p(*si)} L{_p(*sd)} L{_p(*hd)} Z" fill="{camisa}" stroke="{camisa}" '
                  f'stroke-width="26" stroke-linejoin="round"/>')
    partes.append(f'<path d="M{_p(hi[0] + 70, hi[1] - 6)} L{_p(sd[0] - 6, sd[1] + 6)} L{_p(*hd)} Z" fill="{cam_os}" opacity="0.35"/>')
    if d.get("numero"):
        cx, cy = tr(giro * 10, -95)
        partes.append(f'<text x="{cx:.1f}" y="{cy + 14:.1f}" text-anchor="middle" font-size="42" font-weight="800" '
                      f'font-family="Montserrat" fill="#ffffff" opacity="0.9">{_e(d["numero"])}</text>')

    # ---- cabeza
    cxh, cyh = _rot(giro * 12, -60, -incl)
    cabeza = (hom[0] + cxh, hom[1] + cyh + g("hombros") * 0.6)
    ang = g("cabeza") + incl
    partes.append(f'<path d="M{_p(hom[0], hom[1])} L{_p(cabeza[0], cabeza[1] + 30)}" stroke="{sombra_piel}" stroke-width="26"/>')
    gx = giro * 10
    partes.append(
        f'<g transform="rotate({-ang:.1f} {cabeza[0]:.1f} {cabeza[1]:.1f})">'
        f'<circle cx="{cabeza[0]:.1f}" cy="{cabeza[1]:.1f}" r="50" fill="url(#cara)"/>'
        f'<circle cx="{cabeza[0] - 17 + gx:.1f}" cy="{cabeza[1]:.1f}" r="5.5" fill="#1b1410"/>'
        f'<circle cx="{cabeza[0] + 17 + gx:.1f}" cy="{cabeza[1]:.1f}" r="5.5" fill="#1b1410"/>'
        f'<path d="M{cabeza[0] - 14 + gx:.1f},{cabeza[1] + 22:.1f} Q{cabeza[0] + gx:.1f},{cabeza[1] + 31:.1f} '
        f'{cabeza[0] + 14 + gx:.1f},{cabeza[1] + 22:.1f}" stroke="#4a2c1a" stroke-width="4" fill="none" stroke-linecap="round"/>'
        f'<path d="M{cabeza[0] - 50:.1f},{cabeza[1] - 10:.1f} Q{cabeza[0] - 50:.1f},{cabeza[1] - 56:.1f} {cabeza[0]:.1f},{cabeza[1] - 56:.1f} '
        f'Q{cabeza[0] + 50:.1f},{cabeza[1] - 56:.1f} {cabeza[0] + 50:.1f},{cabeza[1] - 10:.1f} '
        f'Q{cabeza[0] + 40:.1f},{cabeza[1] - 36:.1f} {cabeza[0]:.1f},{cabeza[1] - 36:.1f} '
        f'Q{cabeza[0] - 40:.1f},{cabeza[1] - 36:.1f} {cabeza[0] - 50:.1f},{cabeza[1] - 10:.1f} Z" fill="{pelo}"/>'
        + (f'<rect x="{cabeza[0] - 50:.1f}" y="{cabeza[1] - 30:.1f}" width="100" height="12" rx="6" fill="{d["banda"]}"/>'
           if d.get("banda") else "")
        + '</g>')

    # ---- brazos (encima del tronco)
    for lado in (-1, 1):
        a = g("brazo_i" if lado < 0 else "brazo_d", 8)
        codo = g("codo_i" if lado < 0 else "codo_d", 0)
        f = g("corto_i" if lado < 0 else "corto_d", 1)
        hx, hy = (si if lado < 0 else sd)
        hx -= lado * 4
        dxa, dya = _rot(lado * math.sin(math.radians(a)), math.cos(math.radians(a)), -incl)
        e = (hx + dxa * L_BRAZO * f, hy + dya * L_BRAZO * f)
        dxb, dyb = _rot(dxa, dya, -lado * codo)
        m = (e[0] + dxb * L_ANTEBRAZO * f, e[1] + dyb * L_ANTEBRAZO * f)
        partes.append(f'<path d="M{_p(hx, hy)} L{_p(*e)} L{_p(*m)}" stroke="{piel}" stroke-width="27" '
                      f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        manga = (hx + dxa * L_BRAZO * f * 0.45, hy + dya * L_BRAZO * f * 0.45)
        partes.append(f'<path d="M{_p(hx, hy)} L{_p(*manga)}" stroke="{camisa}" stroke-width="36" stroke-linecap="round"/>')
        partes.append(f'<circle cx="{m[0]:.1f}" cy="{m[1]:.1f}" r="{17 * (0.85 + 0.15 * f):.1f}" fill="{piel}"/>')

    sl = _mix(piel, "#ffffff", 0.25)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -80 400 700">
<defs><radialGradient id="cara" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="{sl}"/>
<stop offset="0.6" stop-color="{piel}"/><stop offset="1" stop-color="{sombra_piel}"/></radialGradient></defs>
{"".join(partes)}
</svg>'''
