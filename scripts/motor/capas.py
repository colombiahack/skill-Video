"""Elementos de una escena: objetos SVG animados, tanque con líquido, efectos de partículas y cifras."""
import math
import random
import re
import unicodedata
from pathlib import Path

import cv2
import numpy as np

from .lienzo import (Sprite, ampliar_borde, caja_redondeada, componer, desenfocar, escala, mezclar, rasterizar,
                     rotacion, texto_sprite, ancho_texto, traslacion)

T_ENTRADA = 0.55


# ---------------------------------------------------------------- utilidades de tiempo
def norm(p):
    p = unicodedata.normalize("NFKD", str(p).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9%]", "", p)


def suave(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def ease_out(p):
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def ease_back(p, s=1.6):
    p = min(1.0, max(0.0, p)) - 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


class Reloj:
    """Convierte 'en' (palabra o segundos) en tiempo local de escena."""

    def __init__(self, palabras, avisar=print, escena=0):
        self.pal = [(norm(w), s) for w, s, _ in palabras]
        self.avisar = avisar
        self.escena = escena

    def t(self, en, defecto=0.0):
        if en is None:
            return defecto
        if isinstance(en, (int, float)):
            return float(en)
        m = re.match(r"^(.*?)\s*\+\s*([\d.]+)$", str(en))
        if m and m.group(1):  # "palabra+0.3": medio segundo... después de la palabra
            return self.t(m.group(1), defecto) + float(m.group(2))
        clave, n = str(en), 1
        if "#" in clave:
            clave, k = clave.rsplit("#", 1)
            n = int(k) if k.isdigit() else 1
        objetivo = [norm(x) for x in clave.split()]
        vistos = 0
        for i in range(len(self.pal)):
            if [p for p, _ in self.pal[i:i + len(objetivo)]] == objetivo:
                vistos += 1
                if vistos == n:
                    return self.pal[i][1]
        # coincidencia parcial (prefijo)
        for p, s in self.pal:
            if objetivo and p.startswith(objetivo[0][:5]):
                return s
        self.avisar(f"AVISO escena {self.escena + 1}: no encontré la palabra '{en}' en la narración; uso el inicio.")
        return defecto


# ---------------------------------------------------------------- base
class Elemento:
    z = 10

    def dibujar(self, frame, t, cam):
        raise NotImplementedError


def cargar_svg(fuente, carpeta):
    s = str(fuente).strip()
    if s.startswith("<"):
        return s
    p = Path(s)
    if not p.is_absolute():
        p = Path(carpeta) / p
    if not p.exists():
        raise FileNotFoundError(f"No existe el SVG: {p}")
    return p.read_text(encoding="utf-8")


def _aspecto_svg(svg):
    m = re.search(r'viewBox\s*=\s*["\']\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)', svg)
    if m:
        return float(m.group(4)) / float(m.group(3))
    w = re.search(r'\swidth\s*=\s*["\']([\d.]+)', svg)
    h = re.search(r'\sheight\s*=\s*["\']([\d.]+)', svg)
    if w and h:
        return float(h.group(1)) / float(w.group(1))
    return 1.0


class Objeto(Elemento):
    """Ilustración SVG con entrada, movimiento continuo y fotogramas clave."""

    def __init__(self, d, ctx, reloj, idx):
        self.d = d
        self.id = d.get("id", f"obj{idx}")
        self.z = d.get("z", 10 + idx)
        W = ctx.W
        self.x, self.y = float(d.get("x", 0.5)), float(d.get("y", 0.5))
        self.ancho = float(d.get("ancho", 0.5))
        self.rot0 = float(d.get("rotacion", 0))
        self.esc0 = 1.0
        self.op0 = float(d.get("opacidad", 1))
        self.voltear = bool(d.get("voltear", False))
        self.mov = d.get("movimiento", "flotar")
        self.vel = float(d.get("velocidad", 1.0))
        self.fase = idx * 1.7
        self.entra = d.get("entra", "pop")
        self.t_in = reloj.t(d.get("en"), 0.0)
        self.dur_in = float(d.get("dur", T_ENTRADA))
        self.sale = d.get("sale")
        self.t_out = reloj.t(d.get("sale_en"), None) if d.get("sale_en") is not None else None
        # fotogramas clave: [{"en":..., "dur":..., "x","y","rotacion","escala","opacidad"}]
        self.claves = []
        for k in d.get("anima", []) or []:
            self.claves.append(dict(t=reloj.t(k.get("en"), 0.0), dur=float(k.get("dur", 0.7)),
                                    **{c: float(k[c]) for c in ("x", "y", "rotacion", "escala", "opacidad") if c in k}))
        self.claves.sort(key=lambda k: k["t"])
        self.sprite = self._preparar(ctx)
        self.sombra = self._sombra(ctx) if d.get("sombra") else None

    def _svg(self, ctx):
        return cargar_svg(self.d["svg"], ctx.carpeta)

    def _preparar(self, ctx):
        svg = self._svg(ctx)
        self.aspecto = _aspecto_svg(svg)
        px = int(self.ancho * ctx.W * 1.35)  # margen para zoom de cámara
        img = rasterizar(svg, px, int(px * self.aspecto))
        blur = float(self.d.get("desenfoque", 0)) * ctx.W / 1080
        if blur > 0:
            img = desenfocar(ampliar_borde(img, int(blur * 3)), blur)
        if self.voltear:
            img = img[:, ::-1].copy()
        self.px_por_u = px / (self.ancho * ctx.W)
        return Sprite(img)

    def _sombra(self, ctx):
        w = int(self.ancho * ctx.W * 0.9)
        h = max(8, int(w * 0.16))
        img = np.zeros((h * 3, w + h * 2, 4), np.uint8)
        cv2.ellipse(img, (img.shape[1] // 2, img.shape[0] // 2), (w // 2, h // 2), 0, 0, 360, (0, 0, 0, 120), -1, cv2.LINE_AA)
        return Sprite(desenfocar(img, h * 0.45))

    # estado en el tiempo t
    def estado(self, t):
        x, y, rot, esc, op = self.x, self.y, self.rot0, self.esc0, self.op0
        for k in self.claves:
            p = suave((t - k["t"]) / max(0.01, k["dur"]))
            if p <= 0:
                break
            x += (k.get("x", x) - x) * p
            y += (k.get("y", y) - y) * p
            rot += (k.get("rotacion", rot) - rot) * p
            esc += (k.get("escala", esc) - esc) * p
            op += (k.get("opacidad", op) - op) * p
        # entrada
        p = (t - self.t_in) / max(0.01, self.dur_in)
        if p < 0:
            return None
        if p < 1:
            e = self.entra
            if e == "pop":
                esc *= max(0.0, ease_back(p))
                op *= min(1, p * 3)
            elif e in ("bajar", "subir", "izquierda", "derecha"):
                q = 1 - ease_out(p)
                dx, dy = {"bajar": (0, -0.6), "subir": (0, 0.6), "izquierda": (-0.9, 0), "derecha": (0.9, 0)}[e]
                x += dx * q
                y += dy * q
                op *= min(1, p * 2.5)
            elif e == "fundido":
                op *= ease_out(p)
            elif e == "crecer":
                esc *= ease_out(p)
            elif e == "sello":
                q = min(1.0, p / 0.45)
                esc *= 1 + 1.3 * (1 - q) ** 2 + (0.06 * math.sin((p - 0.45) * 18) * (1 - p) if p > 0.45 else 0)
                op *= min(1.0, p * 4)
        # salida
        if self.t_out is not None:
            q = (t - self.t_out) / 0.45
            if q >= 1:
                return None
            if q > 0:
                s = self.sale or "fundido"
                if s == "pop":
                    esc *= 1 - ease_out(q)
                elif s in ("bajar", "subir", "izquierda", "derecha"):
                    dx, dy = {"bajar": (0, 0.7), "subir": (0, -0.7), "izquierda": (-1, 0), "derecha": (1, 0)}[s]
                    x += dx * q * q
                    y += dy * q * q
                op *= 1 - q
        # movimiento continuo
        tt = t * self.vel + self.fase
        m = self.mov
        if m == "flotar":
            y += 0.006 * math.sin(tt * 2.4)
            rot += 1.2 * math.sin(tt * 1.7)
        elif m == "vibrar":
            x += 0.0015 * math.sin(tt * 53)
            y += 0.0015 * math.sin(tt * 61)
        elif m == "balancear":
            rot += 5 * math.sin(tt * 2.2)
        elif m == "girar":
            rot += tt * 90
        elif m == "latir":
            esc *= 1 + 0.035 * math.sin(tt * 5)
        return x, y, rot, esc, op

    def centro(self, t):
        st = self.estado(max(t, self.t_in + self.dur_in))
        return (st[0], st[1]) if st else (self.x, self.y)

    def matriz(self, ctx, x, y, rot, esc, sprite_img):
        h, w = sprite_img.shape[:2]
        s = esc / self.px_por_u
        return (traslacion(x * ctx.W, y * ctx.H) @ rotacion(rot) @ escala(s) @ traslacion(-w / 2, -h / 2))

    def dibujar(self, frame, t, cam):
        st = self.estado(t)
        if st is None:
            return
        x, y, rot, esc, op = st
        ctx = cam.ctx
        if self.sombra is not None:
            hs = self.ancho * self.aspecto * esc / 2
            gy = y + hs * ctx.W / ctx.H + float(self.d.get("sombra_dy", 0.01))
            img = self.sombra.img
            M = cam.M @ traslacion(x * ctx.W, gy * ctx.H) @ escala(esc) @ traslacion(-img.shape[1] / 2, -img.shape[0] / 2)
            componer(frame, self.sombra, M, op)
        componer(frame, self.sprite, cam.M @ self.matriz(ctx, x, y, rot, esc, self.sprite.img), op)


class Tanque(Objeto):
    """Recipiente de vidrio que se llena: {"tipo":"tanque","color":"#3cb371","nivel":[0.2,0.6],"llenar_en":"palabra"}."""

    def __init__(self, d, ctx, reloj, idx):
        self.color = d.get("color", "#3cb371")
        self.alto_rel = float(d.get("proporcion", 0.8))  # alto/ancho
        niv = d.get("nivel", [0.0, 0.6])
        self.niv = (float(niv[0]), float(niv[1])) if isinstance(niv, list) else (float(niv), float(niv))
        self.t_llenar = reloj.t(d.get("llenar_en"), 0.4)
        self.dur_llenar = float(d.get("dur_llenado", 2.0))
        d = dict(d)
        d.setdefault("movimiento", "ninguno")
        super().__init__(d, ctx, reloj, idx)

    def _svgs(self):
        w, h = 400, 400 * self.alto_rel
        c = self.color
        tapa = (f'<rect x="{w * 0.36}" y="0" width="{w * 0.28}" height="{h * 0.07}" rx="8" fill="#3a4148"/>'
                f'<ellipse cx="{w / 2}" cy="{h * 0.012}" rx="{w * 0.13}" ry="{h * 0.012}" fill="#1c2126"/>')
        cuerpo = f'x="10" y="{h * 0.06}" width="{w - 20}" height="{h * 0.92}" rx="38"'
        vb = f'viewBox="0 0 {w} {h}"'
        atras = (f'<svg xmlns="http://www.w3.org/2000/svg" {vb}><defs><linearGradient id="v" x1="0" x2="1">'
                 f'<stop offset="0" stop-color="#dff3ff" stop-opacity="0.35"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.12"/>'
                 f'<stop offset="1" stop-color="#bfe3f7" stop-opacity="0.4"/></linearGradient></defs>'
                 f'<rect {cuerpo} fill="url(#v)"/></svg>')
        liquido = (f'<svg xmlns="http://www.w3.org/2000/svg" {vb}><defs><linearGradient id="l" x1="0" x2="1">'
                   f'<stop offset="0" stop-color="{c}" stop-opacity="0.95"/><stop offset="0.45" stop-color="{c}" stop-opacity="0.8"/>'
                   f'<stop offset="1" stop-color="{c}" stop-opacity="0.95"/></linearGradient>'
                   f'<clipPath id="k"><rect {cuerpo}/></clipPath></defs>'
                   f'<rect x="0" y="0" width="{w}" height="{h}" fill="url(#l)" clip-path="url(#k)"/></svg>')
        marcas = "".join(f'<rect x="{w - 62}" y="{h * (0.2 + 0.1 * i):.1f}" width="30" height="4" rx="2" fill="#2c3338" opacity="0.8"/>'
                         for i in range(7))
        frente = (f'<svg xmlns="http://www.w3.org/2000/svg" {vb}>'
                  f'<rect {cuerpo} fill="none" stroke="#56626b" stroke-width="9"/>'
                  f'<rect x="34" y="{h * 0.12}" width="16" height="{h * 0.7}" rx="8" fill="#ffffff" opacity="0.75"/>'
                  f'{marcas}{tapa}</svg>')
        return atras, liquido, frente

    def _preparar(self, ctx):
        self.aspecto = self.alto_rel
        px = int(self.ancho * ctx.W * 1.35)
        ph = int(px * self.aspecto)
        a, l, f = self._svgs()
        self.capas = [rasterizar(s, px, ph) for s in (a, l, f)]
        self.px_por_u = px / (self.ancho * ctx.W)
        self._cache = {}
        return Sprite(self.capas[2])

    def _compuesto(self, nivel):
        h = self.capas[0].shape[0]
        fila = int(round(h * (0.98 - 0.86 * nivel)))
        if fila in self._cache:
            return self._cache[fila]
        img = self.capas[0].copy()
        liq = self.capas[1].copy()
        liq[:max(0, fila)] = 0
        # superficie más clara
        s0, s1 = max(0, fila), min(h, fila + max(3, h // 60))
        liq[s0:s1, :, :3] = np.minimum(255, liq[s0:s1, :, :3].astype(np.uint16) + 60).astype(np.uint8)
        mezclar(img[..., :3], liq)
        img[..., 3] = np.maximum(img[..., 3], liq[..., 3])
        fr = self.capas[2]
        rgb = img[..., :3].copy()
        mezclar(rgb, fr)
        a = np.maximum(img[..., 3], fr[..., 3])
        out = Sprite(np.dstack([rgb, a]))
        if len(self._cache) > 300:
            self._cache.clear()
        self._cache[fila] = out
        return out

    def dibujar(self, frame, t, cam):
        st = self.estado(t)
        if st is None:
            return
        x, y, rot, esc, op = st
        p = suave((t - self.t_llenar) / self.dur_llenar)
        nivel = self.niv[0] + (self.niv[1] - self.niv[0]) * p
        nivel += 0.004 * math.sin(t * 6)
        spr = self._compuesto(nivel)
        componer(frame, spr, cam.M @ self.matriz(cam.ctx, x, y, rot, esc, spr.img), op)


# ---------------------------------------------------------------- atleta articulado
class Atleta(Objeto):
    """Persona que hace ejercicios: {"tipo":"atleta","ejercicio":"sentadilla","ritmo":0.4,"cambios":[{"en":"…","ejercicio":"…"}]}"""

    def __init__(self, d, ctx, reloj, idx):
        from .atleta import EJERCICIOS
        d = dict(d)
        d.setdefault("movimiento", "ninguno")
        d.setdefault("entra", "fundido")
        self.tramos = [(-1e9, d.get("ejercicio", "quieto"), float(d.get("ritmo", EJERCICIOS.get(d.get("ejercicio"), 0.5))))]
        for c in d.get("cambios", []) or []:
            ej = c.get("ejercicio", "quieto")
            self.tramos.append((reloj.t(c.get("en"), 0.0), ej, float(c.get("ritmo", EJERCICIOS.get(ej, 0.5)))))
        self.tramos.sort(key=lambda x: x[0])
        for _, ej, _r in self.tramos:
            if ej not in EJERCICIOS:
                reloj.avisar(f"AVISO escena {reloj.escena + 1}: ejercicio '{ej}' no existe. Opciones: {', '.join(EJERCICIOS)}")
        super().__init__(d, ctx, reloj, idx)

    def _preparar(self, ctx):
        self.aspecto = 700 / 400
        self.px = int(self.ancho * ctx.W * 1.35)
        self.px_por_u = self.px / (self.ancho * ctx.W)
        self._cache = {}
        return Sprite(self._raster(()))

    def _raster(self, clave):
        from .atleta import svg_atleta
        if clave not in self._cache:
            if len(self._cache) > 400:
                self._cache.clear()
            self._cache[clave] = Sprite(rasterizar(svg_atleta(dict(clave), self.d), self.px, int(self.px * self.aspecto)))
        return self._cache[clave]

    def dibujar(self, frame, t, cam):
        from .atleta import cuantizar, pose_ejercicio
        st = self.estado(t)
        if st is None:
            return
        x, y, rot, esc, op = st
        t0, ej, ritmo = self.tramos[0]
        for tramo in self.tramos:
            if t >= tramo[0]:
                t0, ej, ritmo = tramo
        base = max(self.t_in, t0) if t0 > -1e8 else self.t_in
        fase = ((t - base) * ritmo) % 1.0 if t >= base else 0.0
        spr = self._raster(cuantizar(pose_ejercicio(ej, fase)))
        if self.sombra is not None:
            img = self.sombra.img
            ctx = cam.ctx
            gy = y + self.ancho * self.aspecto * esc / 2 * ctx.W / ctx.H * 0.93
            M = cam.M @ traslacion(x * ctx.W, gy * ctx.H) @ escala(esc * 0.8) @ traslacion(-img.shape[1] / 2, -img.shape[0] / 2)
            componer(frame, self.sombra, M, op * 0.8)
        componer(frame, spr, cam.M @ self.matriz(cam.ctx, x, y, rot, esc, spr.img), op)


# ---------------------------------------------------------------- documento con resaltador
COLORES_RESALTE = {"amarillo": (255, 232, 61), "rojo": (255, 138, 128), "verde": (140, 230, 150),
                   "azul": (130, 190, 255), "naranja": (255, 183, 77)}


class Documento(Objeto):
    """Página con título, texto (**negrita**) y frases que se resaltan con marcador al ritmo de la voz."""

    def __init__(self, d, ctx, reloj, idx):
        d = dict(d)
        d.setdefault("movimiento", "ninguno")
        d.setdefault("entra", "fundido")
        self.reloj = reloj
        self.auto = False
        super().__init__(d, ctx, reloj, idx)

    def _preparar(self, ctx):
        if "proporcion" not in self.d and not getattr(self, "_midiendo", False):
            self._midiendo, self.auto = True, True
            self.d["proporcion"] = 3.0
            self._preparar(ctx)
            px = int(self.ancho * ctx.W * 1.35)
            self.d["proporcion"] = round((self._alto_texto + px * 0.06) / px, 3)
            self._midiendo, self.auto = False, False
        self.auto = getattr(self, "_midiendo", False)
        from PIL import Image, ImageDraw, ImageFilter
        from .lienzo import fuente, premultiplicar
        d = self.d
        px = int(self.ancho * ctx.W * 1.35)
        self.aspecto = float(d.get("proporcion", 1.3))
        ph = int(px * self.aspecto)
        m = int(px * 0.03)  # margen para la sombra
        W, H = px + 2 * m, ph + 2 * m
        k = float(d.get("tamano_letra", 1.0))
        papel = tuple(int(str(d.get("papel", "#fbf7ec")).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        tinta = tuple(int(str(d.get("tinta", "#2b2622")).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        # papel con sombra
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((m + m // 3, m + m // 2, m + px + m // 3, m + ph + m // 2), radius=m, fill=110)
        base.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(m * 0.6)))
        pap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(pap).rounded_rectangle((m, m, m + px, m + ph), radius=int(px * 0.015), fill=papel + (255,))
        base = Image.alpha_composite(base, pap)
        # texto
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(capa)
        mx = m + px * 0.08
        ancho_util = px * 0.84
        y = m + ph * 0.07 if not self.auto else m + px * 0.08
        self.cajas = []  # (palabra_norm, x0, y0, x1, y1)
        if d.get("encabezado"):
            f = fuente(int(px * 0.038 * k), 800)
            col = tuple(int(str(d.get("color_encabezado", "#2e7d4f")).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            dr.text((mx, y), str(d["encabezado"]).upper(), font=f, fill=col)
            y += px * 0.07 * k
        bloques = []
        if d.get("titulo"):
            bloques.append((str(d["titulo"]), int(px * 0.09 * k), 800, 1.15, px * 0.03))
        if d.get("subtitulo"):
            bloques.append((str(d["subtitulo"]), int(px * 0.062 * k), 800, 1.2, px * 0.035))
        for par in str(d.get("texto", "")).split("\n"):
            if par.strip():
                bloques.append((par, int(px * 0.056 * k), 500, 1.42, px * 0.03))
        for texto, size, peso, inter, despues in bloques:
            toks = []
            for j, parte in enumerate(re.split(r"\*\*", texto)):
                pegado = parte[:1] and not parte[:1].isspace()
                for n, w in enumerate(parte.split()):
                    toks.append((w, j % 2 == 1 or peso >= 800, pegado and n == 0))
            esp = size * 0.28
            x = mx
            for w, neg, pegado in toks:
                f = fuente(size, 800 if neg else peso)
                aw = f.getlength(w)
                if pegado and not re.search(r"\w", w) and x > mx:
                    x -= esp  # signo de puntuación pegado a la palabra anterior
                if x > mx and x + aw > mx + ancho_util:
                    x = mx
                    y += size * inter
                dr.text((x, y), w, font=f, fill=tinta + (255,))
                self.cajas.append((norm(w), x - size * 0.08, y + size * 0.05, x + aw + size * 0.08, y + size * 1.22))
                x += aw + esp
            y += size * inter + despues
        if not self.auto and y > m + ph * 0.97:
            self.reloj.avisar(f"AVISO escena {self.reloj.escena + 1}: el texto del documento no cabe; "
                              f"sube 'proporcion' o baja 'tamano_letra'.")
        self._alto_texto = y - m
        self.papel = premultiplicar(np.array(base))
        self.texto = premultiplicar(np.array(capa))
        # resaltes
        self.resaltes = []
        for r in d.get("resaltes", []) or []:
            frase = [norm(w) for w in str(r.get("frase", "")).replace("**", "").split()]
            idx = None
            for i in range(len(self.cajas)):
                if [c[0] for c in self.cajas[i:i + len(frase)]] == frase:
                    idx = i
                    break
            if idx is None:
                self.reloj.avisar(f"AVISO escena {self.reloj.escena + 1}: no encontré '{r.get('frase')}' en el documento.")
                continue
            cajas = [list(c) for c in self.cajas[idx:idx + len(frase)]]
            for a, b in zip(cajas, cajas[1:]):
                if abs(a[2] - b[2]) < 2:  # misma línea: cubre el espacio
                    a[3] = b[1]
            col = r.get("color", "amarillo")
            col = COLORES_RESALTE.get(col) or tuple(int(str(col).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            self.resaltes.append(dict(cajas=cajas, t=self.reloj.t(r.get("en"), 0.5), dur=float(r.get("dur", 0.6)), color=col))
        self.px_por_u = px / (self.ancho * ctx.W)
        self._cache = {}
        return Sprite(self._componer(()))

    def _componer(self, progresos):
        img = self.papel.copy()
        rgb = img[..., :3]
        for r, p in zip(self.resaltes, progresos):
            if p <= 0:
                continue
            cajas = r["cajas"]
            total = sum(c[3] - c[1] for c in cajas)
            resto = total * p
            for _, x0, y0, x1, y1 in cajas:
                if resto <= 0:
                    break
                xe = x0 + min(x1 - x0, resto)
                resto -= x1 - x0
                a, b = int(x0), int(xe)
                c0, c1 = int(y0), int(y1)
                zona = rgb[c0:c1, a:b]
                zona[:] = (zona.astype(np.uint16) * np.array(r["color"], np.uint16) // 255).astype(np.uint8)
        mezclar_en(img, self.texto, 0, 0)
        return img

    def dibujar(self, frame, t, cam):
        st = self.estado(t)
        if st is None:
            return
        x, y, rot, esc, op = st
        prog = tuple(round(min(1, max(0, (t - r["t"]) / r["dur"])) * 24) / 24 for r in self.resaltes)
        if prog not in self._cache:
            if len(self._cache) > 120:
                self._cache.clear()
            self._cache[prog] = Sprite(self._componer(prog))
        spr = self._cache[prog]
        componer(frame, spr, cam.M @ self.matriz(cam.ctx, x, y, rot, esc, spr.img), op)


# ---------------------------------------------------------------- efectos de partículas
def _hex(c):
    c = str(c).lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Efecto(Elemento):
    """Partículas sin estado (cada cuadro se calcula desde cero, así la vista previa sale igual)."""

    def __init__(self, d, ctx, reloj, idx, objetos):
        self.d = d
        self.tipo = d.get("tipo", "rociado")
        self.ctx = ctx
        self.z = d.get("z", 50 + idx)
        self.x, self.y = float(d.get("x", 0.5)), float(d.get("y", 0.5))
        self.ancho, self.alto = float(d.get("ancho", 0.12)), float(d.get("alto", 0.25))
        self.x2, self.y2 = float(d.get("x2", self.x)), float(d.get("y2", self.y + self.alto))
        self.color = _hex(d.get("color", {"rociado": "#ffffff", "gotas": "#7fd3ff", "chorro": "#3cb371",
                                          "burbujas": "#ffffff", "chispas": "#ffd54a", "humo": "#c8c8c8",
                                          "brillos": "#ffffff", "confeti": "#ff6b6b", "lluvia": "#d6ecff"}.get(self.tipo, "#ffffff")))
        self.t0 = reloj.t(d.get("en"), 0.0)
        self.t1 = reloj.t(d.get("hasta"), 1e9) if d.get("hasta") is not None else 1e9
        self.dens = float(d.get("densidad", 1.0))
        self.sigue = None
        if d.get("objeto"):
            for o in objetos:
                if o.id == d["objeto"]:
                    self.sigue = o
            if self.sigue is None:
                reloj.avisar(f"AVISO escena {reloj.escena + 1}: efecto sigue a '{d['objeto']}', que no existe.")
        self.rng = np.random.default_rng(idx * 7919 + 13)
        self.N = int(400 * self.dens)
        self.semilla = self.rng.random((self.N, 6))

    def origen(self, t):
        if self.sigue is not None:
            st = self.sigue.estado(t)
            if st is None:
                return None
            # el desplazamiento gira y escala con el objeto
            W, H = self.ctx.W, self.ctx.H
            r = math.radians(st[2])
            dx, dy = float(self.d.get("dx", 0)) * W * st[3], float(self.d.get("dy", 0)) * H * st[3]
            return st[0] + (dx * math.cos(r) - dy * math.sin(r)) / W, st[1] + (dx * math.sin(r) + dy * math.cos(r)) / H
        return self.x, self.y

    def dibujar(self, frame, t, cam):
        if t < self.t0 or t > self.t1 + 2.5:
            return
        o = self.origen(t)
        if o is None:
            return
        ctx = cam.ctx
        W, H = ctx.W, ctx.H
        tipo = self.tipo
        r = self.semilla
        tl = t - self.t0
        fin = self.t1 - self.t0
        pts, rad, alf = [], [], []
        if tipo == "rociado":
            vida, n = 0.9, self.N
            nac = r[:, 0] * 1.0 * n / 400  # cada partícula renace cíclicamente
            edad = (tl - nac) % vida
            vivo = (tl - nac >= 0) & ((tl - edad) <= fin)
            p = edad / vida
            dxp = (r[:, 1] - 0.5) * self.ancho * (0.25 + 1.6 * p)
            px = o[0] + dxp + (r[:, 3] - 0.5) * 0.01
            py = o[1] + p * self.alto * (0.7 + 0.5 * r[:, 2])
            pts, rad = np.stack([px, py], 1), (2 + 5 * r[:, 4]) * (0.5 + p)
            alf = np.where(vivo, (1 - p) * 0.55 * np.minimum(1, p * 8), 0)
            blur = 2.2
        elif tipo == "gotas":
            vida, n = 0.8, self.N // 6
            nac = r[:n, 0] * 0.8
            edad = (tl - nac) % vida
            vivo = (tl - nac >= 0) & ((tl - edad) <= fin)
            p = edad / vida
            px = o[0] + (r[:n, 1] - 0.5) * self.ancho
            py = o[1] + p * p * self.alto * 1.4
            pts, rad = np.stack([px, py], 1), 4 + 5 * r[:n, 2]
            alf = np.where(vivo, 0.9 * (1 - p ** 3), 0)
            blur = 0.6
        elif tipo == "burbujas":
            vida, n = 2.2, self.N // 8
            nac = r[:n, 0] * 2.2
            edad = (tl - nac) % vida
            vivo = (tl - nac >= 0) & ((tl - edad) <= fin)
            p = edad / vida
            px = o[0] + (r[:n, 1] - 0.5) * self.ancho + 0.006 * np.sin(edad * 6 + r[:n, 2] * 6)
            py = o[1] + self.alto / 2 - p * self.alto
            pts, rad = np.stack([px, py], 1), 3 + 9 * r[:n, 3]
            alf = np.where(vivo, 0.7 * np.sin(np.pi * p), 0)
            blur = 0.5
        elif tipo == "humo":
            vida, n = 2.5, self.N // 10
            nac = r[:n, 0] * 2.5
            edad = (tl - nac) % vida
            vivo = (tl - nac >= 0) & ((tl - edad) <= fin)
            p = edad / vida
            px = o[0] + (r[:n, 1] - 0.5) * self.ancho * (0.3 + p)
            py = o[1] - p * self.alto
            pts, rad = np.stack([px, py], 1), 20 + 60 * p * (0.5 + r[:n, 2])
            alf = np.where(vivo, 0.35 * np.sin(np.pi * p), 0)
            blur = 10
        elif tipo in ("chispas", "brillos", "confeti"):
            n = self.N // 5
            vida = 1.1 if tipo != "confeti" else 2.0
            p = np.clip(tl / vida, 0, 1) if tipo != "brillos" else ((tl + r[:n, 0] * 1.5) % 1.5) / 1.5
            ang = r[:n, 1] * 2 * np.pi
            dist = (0.4 + 0.6 * r[:n, 2]) * self.ancho * (ease_out_np(p) if tipo != "brillos" else 1)
            px = o[0] + np.cos(ang) * dist
            py = o[1] + np.sin(ang) * dist * W / H + (0.35 * p * p if tipo == "confeti" else 0)
            pts, rad = np.stack([px, py], 1), (3 + 6 * r[:n, 3]) * (1.6 if tipo == "confeti" else 1)
            alf = (1 - p) if tipo != "brillos" else np.sin(np.pi * p)
            alf = alf * 0.95 * (tl <= fin + 1.2)
            blur = 0.8
        elif tipo == "chorro":
            self._chorro(frame, tl, fin, o, cam)
            return
        elif tipo == "lluvia":
            self._lluvia(frame, tl, fin, o, cam)
            return
        else:
            return
        n = len(pts)
        self._puntos(frame, pts, np.broadcast_to(rad, (n,)).astype(float), np.broadcast_to(alf, (n,)).astype(float), blur, cam)

    def _puntos(self, frame, pts, rad, alf, blur, cam):
        ctx = cam.ctx
        W, H = ctx.W, ctx.H
        esc = cam.s * W / 1080
        P = np.c_[pts[:, 0] * W, pts[:, 1] * H, np.ones(len(pts))] @ cam.M.T
        m = alf > 0.01
        if not np.any(m):
            return
        P, R, A = P[m], rad[m] * esc, alf[m]
        pad = int(R.max() + blur * 3 * esc + 4)
        x0, y0 = max(0, int(P[:, 0].min()) - pad), max(0, int(P[:, 1].min()) - pad)
        x1, y1 = min(W, int(P[:, 0].max()) + pad), min(H, int(P[:, 1].max()) + pad)
        if x1 <= x0 or y1 <= y0:
            return
        roi = frame[y0:y1, x0:x1]
        if self.tipo == "confeti":
            paleta = [(255, 107, 107), (255, 213, 74), (77, 208, 225), (129, 199, 132), (186, 104, 200), (255, 255, 255)]
            col = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
            capa = np.zeros((y1 - y0, x1 - x0), np.uint8)
            for i, ((px, py, _), r_, a_) in enumerate(zip(P, R, A)):
                c = (int(px - x0), int(py - y0))
                ang = (i * 37 + px * 0.3) % 180
                caja = cv2.boxPoints((c, (max(2, r_ * 1.6), max(1, r_ * 0.8)), ang)).astype(np.int32)
                cv2.fillPoly(col, [caja], paleta[i % len(paleta)], cv2.LINE_AA)
                cv2.fillPoly(capa, [caja], int(255 * min(1, a_)), cv2.LINE_AA)
            a = capa[..., None].astype(np.uint16)
            roi[:] = ((roi.astype(np.uint16) * (255 - a) + col.astype(np.uint16) * a + 127) // 255).astype(np.uint8)
            return
        capa = np.zeros((y1 - y0, x1 - x0), np.uint8)
        for (px, py, _), r_, a_ in zip(P, R, A):
            cv2.circle(capa, (int(px - x0), int(py - y0)), max(1, int(r_)), int(255 * min(1, a_)), -1, cv2.LINE_AA)
        if blur * esc > 0.4:
            capa = cv2.GaussianBlur(capa, (0, 0), blur * esc)
        color = np.array(self.color, np.uint16)
        a = capa[..., None].astype(np.uint16)
        roi[:] = ((roi.astype(np.uint16) * (255 - a) + color * a + 127) // 255).astype(np.uint8)

    def _lluvia(self, frame, tl, fin, o, cam):
        """Gotas en trazo inclinado que caen en un rectángulo (centro x, y; tamaño ancho × alto)."""
        ctx = cam.ctx
        W, H = ctx.W, ctx.H
        n = int(160 * self.dens)
        r = self.semilla
        if len(r) < n:
            r = np.random.default_rng(7).random((n, 6))
        vel = 1.6  # recorridos por segundo
        fade = min(1.0, tl / 0.4) * (1 - min(1.0, max(0.0, (tl - fin) / 0.5)))
        if fade <= 0:
            return
        p = (tl * vel * (0.8 + 0.4 * r[:n, 2]) + r[:n, 1]) % 1.0
        x = o[0] + (r[:n, 0] - 0.5) * self.ancho - p * 0.04
        y = o[1] - self.alto / 2 + p * self.alto
        largo = 0.035 * (0.6 + 0.8 * r[:n, 3])
        P0 = np.c_[x * W, y * H, np.ones(n)] @ cam.M.T
        P1 = np.c_[(x + largo * 0.25) * W, (y - largo) * H, np.ones(n)] @ cam.M.T
        x0 = max(0, int(min(P0[:, 0].min(), P1[:, 0].min())) - 4)
        y0 = max(0, int(min(P0[:, 1].min(), P1[:, 1].min())) - 4)
        x1 = min(W, int(max(P0[:, 0].max(), P1[:, 0].max())) + 4)
        y1 = min(H, int(max(P0[:, 1].max(), P1[:, 1].max())) + 4)
        if x1 <= x0 or y1 <= y0:
            return
        capa = np.zeros((y1 - y0, x1 - x0), np.uint8)
        g = max(1, int(2.2 * W / 1080 * cam.s))
        for a, b, rr in zip(P0, P1, r[:n, 4]):
            cv2.line(capa, (int(a[0] - x0), int(a[1] - y0)), (int(b[0] - x0), int(b[1] - y0)),
                     int(255 * fade * (0.35 + 0.4 * rr)), g, cv2.LINE_AA)
        roi = frame[y0:y1, x0:x1]
        al = capa[..., None].astype(np.uint16)
        col = np.array(self.color, np.uint16)
        roi[:] = ((roi.astype(np.uint16) * (255 - al) + col * al + 127) // 255).astype(np.uint8)

    def _chorro(self, frame, tl, fin, o, cam):
        ctx = cam.ctx
        W, H = ctx.W, ctx.H
        p_in = ease_out(tl / 0.35)
        p_out = ease_out((tl - fin) / 0.35) if tl > fin else 0
        if p_in <= p_out:
            return
        a = np.array([o[0], o[1]])
        b = np.array([self.x2 + (o[0] - self.x), self.y2 + (o[1] - self.y)]) if self.sigue else np.array([self.x2, self.y2])
        n = 40
        s = np.linspace(p_out, p_in, n)
        pts = a[None] + (b - a)[None] * s[:, None]
        pts[:, 0] += 0.0015 * np.sin(s * 14 + tl * 12)
        P = np.c_[pts[:, 0] * W, pts[:, 1] * H, np.ones(n)] @ cam.M.T
        grosor = max(2, int(float(self.d.get("grosor", 0.02)) * W * cam.s))
        x0, y0 = max(0, int(P[:, 0].min()) - grosor * 2), max(0, int(P[:, 1].min()) - grosor * 2)
        x1, y1 = min(W, int(P[:, 0].max()) + grosor * 2), min(H, int(P[:, 1].max()) + grosor * 2)
        if x1 <= x0 or y1 <= y0:
            return
        capa = np.zeros((y1 - y0, x1 - x0), np.uint8)
        q = np.round(P[:, :2] - [x0, y0]).astype(np.int32)
        cv2.polylines(capa, [q], False, 230, grosor, cv2.LINE_AA)
        brillo = np.zeros_like(capa)
        cv2.polylines(brillo, [q - [grosor // 4, 0]], False, 120, max(1, grosor // 4), cv2.LINE_AA)
        roi = frame[y0:y1, x0:x1]
        al = capa[..., None].astype(np.uint16)
        col = np.array(self.color, np.uint16)
        roi[:] = ((roi.astype(np.uint16) * (255 - al) + col * al + 127) // 255).astype(np.uint8)
        bl = brillo[..., None].astype(np.uint16)
        roi[:] = np.minimum(255, roi.astype(np.uint16) + bl // 2).astype(np.uint8)


def ease_out_np(p):
    p = np.clip(p, 0, 1)
    return 1 - (1 - p) ** 3


# ---------------------------------------------------------------- cifras ("40 litros")
class Cifra(Elemento):
    def __init__(self, d, ctx, reloj, idx):
        self.d = d
        self.z = d.get("z", 95 + idx)
        self.x, self.y = float(d.get("x", 0.5)), float(d.get("y", 0.62))
        self.valor = str(d.get("valor", ""))
        self.unidad = str(d.get("unidad", ""))
        self.color = _hex(d.get("color", "#ffffff"))
        self.t0 = reloj.t(d.get("en"), 0.2)
        self.t1 = reloj.t(d.get("hasta"), None) if d.get("hasta") is not None else None
        self.contar = d.get("contar", True)
        self.size = int(float(d.get("tamano", 1.0)) * 0.105 * ctx.W)
        self.ctx = ctx
        self._cache = {}
        m = re.match(r"^([^\d]*)([\d][\d.,]*)(.*)$", self.valor)
        self.partes = m.groups() if m else None

    def _texto(self, p):
        if not self.partes or not self.contar or p >= 1:
            return self.valor
        pre, num, post = self.partes
        dec = num.count(",") == 1 and len(num.split(",")[1]) <= 2
        limpio = num.replace(".", "").replace(",", ".") if (dec or "." in num and len(num.split(".")[-1]) == 3) else num.replace(",", "")
        try:
            v = float(limpio)
        except ValueError:
            return self.valor
        x = v * ease_out(p)
        if dec:
            txt = f"{x:.{len(num.split(',')[1])}f}".replace(".", ",")
        else:
            txt = f"{int(round(x)):,}".replace(",", "." if "." in num else ",")
        return pre + txt + post

    def _sprite(self, txt):
        if txt in self._cache:
            return self._cache[txt]
        S = self.size
        su = int(S * 0.42)
        pad, gap = S * 0.38, S * 0.22
        tw_final = ancho_texto(self.valor, S) * 1.05  # holgura: los dígitos cambian de ancho al contar
        tw = ancho_texto(txt, S)
        uw = ancho_texto(self.unidad, su, 700) if self.unidad else 0
        w = int(pad * 2 + tw_final + (gap + uw if self.unidad else 0))
        h = int(S * 1.3)
        img = caja_redondeada(w, h, S * 0.28)
        a = texto_sprite(txt, S, self.color, 800, sombra=0)
        ma = S * 0.35
        # alto de mayúscula ~0.72S; el texto en el sprite empieza ~0.2S bajo el margen
        top_glifo = ma + S * 0.2
        ya = int(h / 2 - S * 0.36 - top_glifo + S * 0.03)
        mezclar_en(img, a, int(pad - ma), ya)
        if self.unidad:
            b = texto_sprite(self.unidad, su, (255, 255, 255), 700, sombra=0)
            mu = su * 0.35
            base = ya + top_glifo + S * 0.72  # línea base del número
            yb = int(base - (mu + su * 0.2) - su * 0.72)
            mezclar_en(img, b, int(pad + tw + gap - mu), yb)
        spr = Sprite(img)
        self._cache[txt] = spr
        return spr

    def dibujar(self, frame, t, cam):
        if t < self.t0:
            return
        p = (t - self.t0) / 0.5
        op = min(1, p * 2.5)
        esc = ease_back(p, 1.3) if p < 1 else 1
        if self.t1 is not None and t > self.t1:
            q = (t - self.t1) / 0.35
            if q >= 1:
                return
            op *= 1 - q
        spr = self._sprite(self._texto((t - self.t0) / 0.9))
        h, w = spr.img.shape[:2]
        ctx = cam.ctx
        M = cam.M @ traslacion(self.x * ctx.W, self.y * ctx.H) @ escala(max(0.01, esc)) @ traslacion(-w / 2, -h / 2)
        componer(frame, spr, M, op)


def mezclar_en(dst, src, x, y):
    """Mezcla src (RGBA premult) sobre dst (RGBA premult) en (x, y)."""
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    a = s[..., 3:4].astype(np.uint16)
    d[:] = np.minimum(255, s.astype(np.uint16) + ((d.astype(np.uint16) * (255 - a) + 127) // 255)).astype(np.uint8)


# ---------------------------------------------------------------- fábrica
def crear_elementos(esc, ctx, reloj):
    from .integrados import GENERADORES
    objetos = []
    for i, d in enumerate(esc.get("objetos", []) or []):
        tipo = d.get("tipo", "svg")
        if tipo == "tanque":
            objetos.append(Tanque(d, ctx, reloj, i))
        elif tipo == "documento":
            objetos.append(Documento(d, ctx, reloj, i))
        elif tipo == "atleta":
            objetos.append(Atleta(d, ctx, reloj, i))
        elif tipo in GENERADORES:
            d2 = dict(d)
            d2["svg"] = GENERADORES[tipo](d)
            if tipo == "sello":
                d2.setdefault("entra", "sello")
                d2.setdefault("movimiento", "ninguno")
                d2.setdefault("rotacion", -10)
            if tipo in ("libro", "calendario", "billete", "moneda", "fruta"):
                d2.setdefault("movimiento", "ninguno")
            objetos.append(Objeto(d2, ctx, reloj, i))
        else:
            objetos.append(Objeto(d, ctx, reloj, i))
    efectos = [Efecto(d, ctx, reloj, i, objetos) for i, d in enumerate(esc.get("efectos", []) or [])]
    cifras = esc.get("cifras") or ([esc["cifra"]] if esc.get("cifra") else [])
    cif = [Cifra(d, ctx, reloj, i) for i, d in enumerate(cifras)]
    return objetos, sorted(objetos + efectos + cif, key=lambda e: e.z)
