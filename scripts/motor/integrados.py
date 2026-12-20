"""Objetos integrados que se generan desde parámetros (sin dibujar SVG a mano):
libro, sello, calendario y persona.
"""
import html
import textwrap


def _e(s):
    return html.escape(str(s), quote=True)


def _mix(c1, c2, t):
    a = [int(c1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(c2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- libro
def libro(d):
    c = d.get("color", "#2c4fa3")
    titulo = str(d.get("titulo", "LIBRO")).upper()
    letra = d.get("color_texto", "#f7d774")
    lineas = textwrap.wrap(titulo, width=int(d.get("ancho_linea", 13))) or [""]
    fs = 46 if len(lineas) <= 3 else 40 if len(lineas) <= 4 else 34
    alto_txt = len(lineas) * fs * 1.12
    y0 = 360 - alto_txt / 2 + fs * 0.8
    txt = "".join(f'<text x="250" y="{y0 + i * fs * 1.12:.0f}" text-anchor="middle" font-size="{fs}" font-weight="800" '
                  f'font-family="Montserrat" fill="{letra}">{_e(l)}</text>' for i, l in enumerate(lineas))
    etiqueta = ""
    if d.get("etiqueta"):
        etiqueta = (f'<rect x="95" y="105" width="310" height="52" fill="#fbfbf7"/>'
                    f'<text x="250" y="140" text-anchor="middle" font-size="21" font-weight="800" font-family="Montserrat" '
                    f'fill="#1f2a30">{_e(str(d["etiqueta"]).upper())}</text>')
    pie = ""
    if d.get("pie"):
        pie = (f'<text x="250" y="625" text-anchor="middle" font-size="26" font-weight="700" font-family="Montserrat" '
               f'fill="{_mix(letra, "#ffffff", 0.4)}">{_e(d["pie"])}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 720">
<defs>
<linearGradient id="tapa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{_mix(c, "#ffffff", 0.18)}"/>
<stop offset="0.6" stop-color="{c}"/><stop offset="1" stop-color="{_mix(c, "#000000", 0.35)}"/></linearGradient>
<linearGradient id="lomo" x1="0" x2="1"><stop offset="0" stop-color="{_mix(c, "#000000", 0.5)}"/>
<stop offset="1" stop-color="{_mix(c, "#000000", 0.2)}"/></linearGradient>
</defs>
<rect x="38" y="22" width="472" height="680" rx="10" fill="#efe6cf"/>
<path d="M480,30 V694" stroke="#cdbf9c" stroke-width="3"/><path d="M492,34 V690" stroke="#cdbf9c" stroke-width="3"/>
<rect x="10" y="10" width="470" height="690" rx="12" fill="url(#tapa)"/>
<rect x="10" y="10" width="34" height="690" rx="10" fill="url(#lomo)"/>
<rect x="72" y="52" width="380" height="606" rx="6" fill="none" stroke="{letra}" stroke-width="5" opacity="0.9"/>
<rect x="84" y="64" width="356" height="582" rx="4" fill="none" stroke="{letra}" stroke-width="1.5" opacity="0.6"/>
{etiqueta}{txt}{pie}
<rect x="52" y="18" width="420" height="10" rx="5" fill="#ffffff" opacity="0.25"/>
</svg>'''


# ---------------------------------------------------------------- sello
def sello(d):
    t = str(d.get("texto", "APROBADO"))
    c = d.get("color", "#e53935")
    w = max(300, 60 + len(t) * 46)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 150">
<rect x="8" y="8" width="{w - 16}" height="134" rx="18" fill="#ffffff" fill-opacity="0.35" stroke="{c}" stroke-width="10"/>
<rect x="22" y="22" width="{w - 44}" height="106" rx="10" fill="none" stroke="{c}" stroke-width="3"/>
<text x="{w / 2}" y="100" text-anchor="middle" font-size="72" font-weight="800" font-family="Montserrat" fill="{c}">{_e(t)}</text>
</svg>'''


# ---------------------------------------------------------------- calendario
def calendario(d):
    mes = str(d.get("mes", "ENERO")).upper()
    valor = str(d.get("valor", "1"))
    c = d.get("color", "#e53935")
    fs = 150 if len(valor) <= 2 else 120 if len(valor) <= 4 else 90
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
<defs><linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mix(c, "#ffffff", 0.15)}"/>
<stop offset="1" stop-color="{_mix(c, "#000000", 0.15)}"/></linearGradient>
<linearGradient id="p" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e6e9ec"/></linearGradient></defs>
<rect x="14" y="20" width="392" height="370" rx="26" fill="#000000" opacity="0.18"/>
<rect x="10" y="10" width="392" height="370" rx="26" fill="url(#p)"/>
<path d="M10,36 Q10,10 36,10 L376,10 Q402,10 402,36 L402,112 L10,112 Z" fill="url(#h)"/>
<text x="206" y="82" text-anchor="middle" font-size="50" font-weight="800" font-family="Montserrat" fill="#ffffff">{_e(mes)}</text>
<text x="206" y="{250 + fs * 0.35:.0f}" text-anchor="middle" font-size="{fs}" font-weight="800" font-family="Montserrat" fill="#1c1f22">{_e(valor)}</text>
</svg>'''


# ---------------------------------------------------------------- persona
def persona(d):
    piel = d.get("piel", "#b97a4a")
    ropa = d.get("ropa", "#f1f1f1")
    pantalon = d.get("pantalon", "#2f4a7a")
    pelo = d.get("cabello", "#1d1611")
    chaleco = d.get("chaleco")
    gorra = d.get("gorra")
    falda = d.get("falda")
    brazo = d.get("brazo", "abajo")  # abajo | extendido | arriba
    texto_chaleco = d.get("texto_chaleco", "")
    sh, sl = _mix(piel, "#000000", 0.25), _mix(piel, "#ffffff", 0.25)
    rs, rl = _mix(ropa, "#000000", 0.25), _mix(ropa, "#ffffff", 0.35)
    ps = _mix(pantalon, "#000000", 0.3)
    partes = []
    # piernas o falda
    if falda:
        partes.append(f'<path d="M70,300 L150,300 L172,430 L48,430 Z" fill="{falda}"/>'
                      f'<path d="M90,300 L80,430 M110,300 L110,430 M130,300 L140,430" stroke="{_mix(falda, "#000000", 0.3)}" stroke-width="4"/>'
                      f'<rect x="78" y="430" width="22" height="50" rx="8" fill="{piel}"/><rect x="120" y="430" width="22" height="50" rx="8" fill="{piel}"/>')
    else:
        partes.append(f'<rect x="72" y="290" width="36" height="190" rx="12" fill="{pantalon}"/>'
                      f'<rect x="112" y="290" width="36" height="190" rx="12" fill="{ps}"/>')
    partes.append('<ellipse cx="88" cy="486" rx="28" ry="13" fill="#4a2c1a"/><ellipse cx="132" cy="486" rx="28" ry="13" fill="#3a2214"/>')
    # brazo izquierdo (del espectador)
    partes.append(f'<rect x="32" y="172" width="34" height="140" rx="16" fill="{rs}"/><circle cx="49" cy="318" r="18" fill="{piel}"/>')
    # torso
    partes.append(f'<rect x="56" y="160" width="108" height="150" rx="26" fill="url(#torso)"/>')
    if chaleco:
        partes.append(f'<rect x="62" y="172" width="96" height="116" rx="14" fill="{chaleco}"/>'
                      f'<rect x="62" y="248" width="96" height="9" fill="#ffffff" opacity="0.9"/>'
                      f'<rect x="62" y="264" width="96" height="9" fill="#ffffff" opacity="0.9"/>')
        if texto_chaleco:
            partes.append(f'<text x="110" y="222" text-anchor="middle" font-size="{min(26, int(150 / max(1, len(texto_chaleco))))}" font-weight="800" font-family="Montserrat" '
                          f'fill="#1b2540">{_e(texto_chaleco)}</text>')
    # brazo derecho
    if brazo == "extendido":
        partes.append(f'<rect x="150" y="172" width="120" height="32" rx="16" fill="{rs}"/><circle cx="276" cy="188" r="18" fill="{piel}"/>')
    elif brazo == "arriba":
        partes.append(f'<rect x="156" y="60" width="32" height="140" rx="16" fill="{rs}"/><circle cx="172" cy="56" r="18" fill="{piel}"/>')
    else:
        partes.append(f'<rect x="154" y="172" width="34" height="140" rx="16" fill="{rl}"/><circle cx="171" cy="318" r="18" fill="{piel}"/>')
    # cuello y cabeza
    partes.append(f'<rect x="96" y="140" width="28" height="26" fill="{sh}"/>')
    partes.append(f'<circle cx="110" cy="100" r="52" fill="url(#cara)"/>')
    partes.append('<circle cx="92" cy="100" r="5.5" fill="#1b1410"/><circle cx="128" cy="100" r="5.5" fill="#1b1410"/>'
                  '<path d="M94,124 Q110,134 126,124" stroke="#4a2c1a" stroke-width="4" fill="none" stroke-linecap="round"/>')
    if gorra:
        partes.append(f'<path d="M56,78 Q60,36 110,34 Q160,36 164,78 Z" fill="{gorra}"/>'
                      f'<path d="M56,76 L176,76 Q184,84 170,88 L56,86 Z" fill="{_mix(gorra, "#000000", 0.35)}"/>'
                      f'<circle cx="110" cy="56" r="9" fill="{d.get("insignia", "#e6edf5")}"/>')
    elif d.get("pelo_largo"):
        partes.append(f'<path d="M58,100 Q56,40 110,42 Q164,40 162,100 L166,170 L140,170 Q150,110 140,70 L80,70 Q70,110 80,170 L54,170 Z" fill="{pelo}"/>')
    else:
        partes.append(f'<path d="M60,88 Q60,44 110,44 Q160,44 160,88 Q150,62 110,62 Q70,62 60,88 Z" fill="{pelo}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {300 if brazo == "extendido" else 220} 510">
<defs>
<radialGradient id="cara" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="{sl}"/><stop offset="0.6" stop-color="{piel}"/>
<stop offset="1" stop-color="{sh}"/></radialGradient>
<linearGradient id="torso" x1="0" x2="1"><stop offset="0" stop-color="{rl}"/><stop offset="0.5" stop-color="{ropa}"/>
<stop offset="1" stop-color="{rs}"/></linearGradient>
</defs>
{"".join(partes)}
</svg>'''


# ---------------------------------------------------------------- moneda
METALES = {"plata": ("#f4f6f8", "#b9c2ca", "#6e7a84"), "oro": ("#fff1a8", "#e8b923", "#9a6c0c"),
           "cobre": ("#f6c3a0", "#c8743f", "#7a3d17"), "niquel": ("#eef1f3", "#aab3ba", "#5f6870")}


def moneda(d):
    import math
    import random
    metal = d.get("metal", "plata")
    l, b, s = METALES.get(metal, METALES["plata"])
    texto = str(d.get("texto", "$"))
    sub = str(d.get("subtexto", ""))
    if d.get("irregular"):  # macuquina: borde recortado a mano
        rng = random.Random(len(texto) * 7 + 3)
        pts = []
        for i in range(14):
            a = 2 * math.pi * i / 14
            r = 140 * rng.uniform(0.86, 1.0)
            pts.append(f"{150 + r * math.cos(a):.0f},{150 + r * math.sin(a):.0f}")
        borde = f'<polygon points="{" ".join(pts)}" fill="url(#m)" stroke="{s}" stroke-width="6" stroke-linejoin="round"/>'
        aro = '<path d="M150,70 V230 M70,150 H230" stroke="{s}" stroke-width="10" opacity="0.5"/>'.replace("{s}", s)
    else:
        borde = f'<circle cx="150" cy="150" r="140" fill="url(#m)" stroke="{s}" stroke-width="6"/>'
        aro = f'<circle cx="150" cy="150" r="114" fill="none" stroke="{s}" stroke-width="4" stroke-dasharray="2 9" opacity="0.8"/>'
    centro = ""
    if metal == "bimetal" or d.get("centro"):
        cl, cb, cs = METALES.get(d.get("centro", "plata"), METALES["plata"])
        centro = (f'<defs><radialGradient id="c" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="{cl}"/>'
                  f'<stop offset="0.6" stop-color="{cb}"/><stop offset="1" stop-color="{cs}"/></radialGradient></defs>'
                  f'<circle cx="150" cy="150" r="92" fill="url(#c)" stroke="{cs}" stroke-width="4"/>')
    fs = 110 if len(texto) <= 2 else 84 if len(texto) <= 3 else 64 if len(texto) <= 4 else 52
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">
<defs><radialGradient id="m" cx="0.38" cy="0.32" r="0.75"><stop offset="0" stop-color="{l}"/><stop offset="0.55" stop-color="{b}"/>
<stop offset="1" stop-color="{s}"/></radialGradient></defs>
{borde}{aro}{centro}
<text x="150" y="{165 + fs * 0.3 - (18 if sub else 0):.0f}" text-anchor="middle" font-size="{fs}" font-weight="800" font-family="Montserrat" fill="{s}" opacity="0.92">{_e(texto)}</text>
{f'<text x="150" y="222" text-anchor="middle" font-size="28" font-weight="800" font-family="Montserrat" fill="{s}" opacity="0.85">{_e(sub)}</text>' if sub else ''}
<ellipse cx="108" cy="92" rx="46" ry="24" fill="#ffffff" opacity="0.35" transform="rotate(-30 108 92)"/>
</svg>'''


# ---------------------------------------------------------------- billete (diseño genérico, no copia billetes reales)
def billete(d):
    valor = str(d.get("valor", "1.000"))
    antiguo = bool(d.get("antiguo"))
    c = d.get("color", "#c9a46a" if antiguo else "#3f9a63")
    texto = str(d.get("texto", "PESOS"))
    claro, osc = _mix(c, "#ffffff", 0.55 if antiguo else 0.45), _mix(c, "#000000", 0.35)
    ondas = "".join(f'<path d="M30,{60 + i * 18} Q150,{40 + i * 18} 300,{60 + i * 18} T570,{60 + i * 18}" stroke="{osc}" '
                    f'stroke-width="1.5" fill="none" opacity="0.25"/>' for i in range(10))
    fs = 64 if len(valor) <= 5 else 54 if len(valor) <= 7 else 46
    marco = (f'<rect x="22" y="22" width="556" height="246" rx="10" fill="none" stroke="{osc}" stroke-width="4"/>'
             f'<rect x="32" y="32" width="536" height="226" rx="6" fill="none" stroke="{osc}" stroke-width="1.5" '
             f'stroke-dasharray="{"6 4" if antiguo else "0"}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 290">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{claro}"/><stop offset="0.6" stop-color="{c}"/>
<stop offset="1" stop-color="{_mix(c, "#000000", 0.15)}"/></linearGradient>
<radialGradient id="r" cx="0.5" cy="0.4" r="0.6"><stop offset="0" stop-color="#ffffff" stop-opacity="0.6"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient></defs>
<rect x="10" y="10" width="580" height="270" rx="16" fill="url(#g)"/>
{ondas}{marco}
<circle cx="150" cy="150" r="78" fill="url(#r)" stroke="{osc}" stroke-width="3" opacity="0.9"/>
<circle cx="150" cy="128" r="28" fill="{osc}" opacity="0.55"/>
<path d="M100,200 Q150,150 200,200 Z" fill="{osc}" opacity="0.55"/>
<text x="555" y="{85 if not antiguo else 95}" text-anchor="end" font-size="{fs}" font-weight="800" font-family="Montserrat" fill="{osc}">{_e(valor)}</text>
<text x="555" y="235" text-anchor="end" font-size="34" font-weight="800" font-family="Montserrat" fill="{osc}" opacity="0.85">{_e(texto)}</text>
<rect x="250" y="180" width="140" height="10" rx="5" fill="{osc}" opacity="0.35"/>
<rect x="18" y="16" width="560" height="8" rx="4" fill="#ffffff" opacity="0.3"/>
</svg>'''


# ---------------------------------------------------------------- frutas
def _corte(cascara, pulpa, centro, semillas, borde="#ffffff", n=0, gajos=None):
    """Fruta partida por la mitad (vista de frente)."""
    out = [f'<circle cx="200" cy="200" r="190" fill="{cascara}"/>',
           f'<circle cx="200" cy="200" r="172" fill="{borde}"/>',
           f'<circle cx="200" cy="200" r="160" fill="url(#pulpa)"/>']
    if gajos:
        import math
        for i in range(gajos):
            a = 2 * math.pi * i / gajos
            out.append(f'<path d="M200,200 L{200 + 160 * math.cos(a):.1f},{200 + 160 * math.sin(a):.1f}" stroke="{borde}" stroke-width="7" opacity="0.9"/>')
    if centro:
        out.append(f'<ellipse cx="200" cy="200" rx="46" ry="40" fill="{centro}"/>')
    if semillas:
        import math
        for i in range(n):
            a = 2 * math.pi * i / n
            r = 70 + (i % 3) * 14
            out.append(f'<ellipse cx="{200 + r * math.cos(a):.1f}" cy="{200 + r * math.sin(a):.1f}" rx="6" ry="10" '
                       f'transform="rotate({math.degrees(a) + 90:.0f} {200 + r * math.cos(a):.1f} {200 + r * math.sin(a):.1f})" fill="{semillas}"/>')
    out.append('<ellipse cx="140" cy="120" rx="60" ry="30" fill="#ffffff" opacity="0.28" transform="rotate(-35 140 120)"/>')
    return "".join(out)


def fruta(d):
    f = str(d.get("fruta", "naranja")).lower()
    defs = ""
    if f in ("naranja", "mandarina", "limon", "toronja"):
        cas, pul, cla = {"naranja": ("#f28c1b", "#ffb347", "#ffd27a"), "mandarina": ("#f57c00", "#ffa040", "#ffc77a"),
                         "limon": ("#5fae2e", "#c6e86a", "#e8f7b0"), "toronja": ("#f2a65a", "#f77b72", "#ffb3a8")}[f]
        defs = f'<radialGradient id="pulpa"><stop offset="0" stop-color="{cla}"/><stop offset="1" stop-color="{pul}"/></radialGradient>'
        cuerpo = _corte(cas, pul, None, None, "#fff6e0", gajos=10)
        vb = "0 0 400 400"
    elif f == "kiwi":
        defs = '<radialGradient id="pulpa"><stop offset="0.25" stop-color="#e8f5c8"/><stop offset="0.45" stop-color="#9ccc3c"/><stop offset="1" stop-color="#5e9e1e"/></radialGradient>'
        cuerpo = _corte("#7a5a32", None, "#f4f8e0", "#1d1a10", "#6a9e2a", n=42)
        vb = "0 0 400 400"
    elif f == "guayaba":
        defs = '<radialGradient id="pulpa"><stop offset="0.3" stop-color="#ff9aa2"/><stop offset="1" stop-color="#f06277"/></radialGradient>'
        cuerpo = _corte("#a6c84a", None, "#f7b8c0", "#f4e3b5", "#e9f2c2", n=30)
        vb = "0 0 400 400"
    elif f == "papaya":
        defs = '<linearGradient id="pulpa" x1="0" x2="1"><stop offset="0" stop-color="#ffb14a"/><stop offset="1" stop-color="#f27a1a"/></linearGradient>'
        semillas = "".join(f'<circle cx="{200 + dx}" cy="{190 + dy}" r="9" fill="#1c1a17"/>'
                           for dx, dy in [(-14, -60), (10, -48), (-6, -30), (14, -14), (-12, 4), (8, 20), (-8, 40), (12, 58), (-2, 76), (0, -78)])
        cuerpo = (f'<ellipse cx="200" cy="200" rx="150" ry="210" fill="#9cc43a"/><ellipse cx="200" cy="200" rx="134" ry="194" fill="#ffd27a"/>'
                  f'<ellipse cx="200" cy="200" rx="124" ry="184" fill="url(#pulpa)"/><ellipse cx="200" cy="200" rx="44" ry="110" fill="#e8a25a"/>'
                  f'{semillas}<ellipse cx="150" cy="110" rx="36" ry="70" fill="#ffffff" opacity="0.22" transform="rotate(-15 150 110)"/>')
        vb = "40 -20 320 440"
    elif f == "fresa":
        defs = '<radialGradient id="pulpa" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#ff6b6b"/><stop offset="0.6" stop-color="#e53935"/><stop offset="1" stop-color="#a51f1f"/></radialGradient>'
        semillas = "".join(f'<ellipse cx="{x}" cy="{y}" rx="5" ry="8" fill="#ffe082"/>'
                           for x, y in [(140, 170), (200, 160), (260, 170), (120, 230), (180, 220), (240, 220), (290, 235), (160, 280), (220, 280), (270, 290), (190, 340), (240, 340), (210, 390)])
        cuerpo = (f'<path d="M200,420 C110,360 70,250 90,180 C105,130 160,125 200,140 C240,125 295,130 310,180 C330,250 290,360 200,420 Z" fill="url(#pulpa)"/>'
                  f'{semillas}<path d="M200,145 L150,100 L185,115 L170,70 L205,108 L235,68 L225,115 L262,98 Z" fill="#3a9a3a"/>'
                  f'<rect x="195" y="40" width="12" height="50" rx="6" fill="#2e7d32"/>'
                  f'<ellipse cx="140" cy="200" rx="22" ry="44" fill="#ffffff" opacity="0.25" transform="rotate(20 140 200)"/>')
        vb = "60 20 280 420"
    elif f == "pina":
        defs = '<radialGradient id="pulpa" cx="0.35" cy="0.35" r="0.8"><stop offset="0" stop-color="#ffd54a"/><stop offset="0.7" stop-color="#f5a623"/><stop offset="1" stop-color="#c47a12"/></radialGradient>'
        rombos = "".join(f'<path d="M{x},{y - 22} L{x + 20},{y} L{x},{y + 22} L{x - 20},{y} Z" fill="none" stroke="#a8630c" stroke-width="4" opacity="0.6"/>'
                         for y in range(250, 520, 40) for x in range(130 + (20 if (y // 40) % 2 else 0), 290, 40))
        hojas = ""
        for dx, ty, c in [(-95, 90, "#2e7d32"), (95, 90, "#2e7d32"), (-55, 50, "#388e3c"), (55, 50, "#388e3c"), (-20, 25, "#43a047"), (20, 25, "#43a047"), (0, 15, "#66bb6a")]:
            tx = 200 + dx
            hojas += (f'<path d="M{185 + dx * 0.1:.0f},235 Q{185 + dx * 0.55:.0f},{(235 + ty) / 2:.0f} {tx},{ty} '
                      f'Q{215 + dx * 0.55:.0f},{(235 + ty) / 2:.0f} {215 + dx * 0.1:.0f},235 Z" fill="{c}"/>')
        cuerpo = f'{hojas}<ellipse cx="200" cy="380" rx="115" ry="165" fill="url(#pulpa)"/>{rombos}'                  f'<ellipse cx="150" cy="320" rx="24" ry="70" fill="#ffffff" opacity="0.2"/>'
        vb = "60 20 280 540"
    elif f == "mango":
        defs = '<linearGradient id="pulpa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd54a"/><stop offset="0.6" stop-color="#ff9f1a"/><stop offset="1" stop-color="#e5533d"/></linearGradient>'
        cuerpo = ('<path d="M150,90 C280,60 360,180 330,290 C300,390 180,410 120,340 C60,270 60,120 150,90 Z" fill="url(#pulpa)"/>'
                  '<path d="M160,92 Q170,50 200,40" stroke="#5a3a1a" stroke-width="10" fill="none" stroke-linecap="round"/>'
                  '<path d="M200,44 Q270,20 300,70 Q240,90 200,44 Z" fill="#3a9a3a"/>'
                  '<ellipse cx="140" cy="180" rx="26" ry="60" fill="#ffffff" opacity="0.25" transform="rotate(15 140 180)"/>')
        vb = "50 10 330 420"
    else:  # fruta genérica redonda
        c = d.get("color", "#e53935")
        defs = f'<radialGradient id="pulpa" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="{_mix(c, "#ffffff", 0.35)}"/><stop offset="1" stop-color="{_mix(c, "#000000", 0.3)}"/></radialGradient>'
        cuerpo = '<circle cx="200" cy="210" r="170" fill="url(#pulpa)"/><ellipse cx="140" cy="140" rx="50" ry="28" fill="#ffffff" opacity="0.3" transform="rotate(-35 140 140)"/>'
        vb = "0 0 400 400"
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"><defs>{defs}</defs>{cuerpo}</svg>'


FRUTAS = ("naranja", "mandarina", "limon", "toronja", "kiwi", "guayaba", "papaya", "fresa", "pina", "mango")


GENERADORES = {"fruta": fruta, "libro": libro, "sello": sello, "calendario": calendario, "persona": persona, "moneda": moneda,
               "billete": billete}
