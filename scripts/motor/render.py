"""Orquesta: narración -> tiempos -> escenas con cámara continua -> MP4, subtítulos y portadas."""
import json
import math
import re
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import cv2
import numpy as np

from . import musica
from .capas import Reloj, crear_elementos, ease_out, suave
from .fondos import MARGEN, crear_fondo, crear_primer_plano
from .lienzo import componer, desenfocar_cuadro, escala, mezclar, texto_sprite, ancho_texto, traslacion
from .util import ruta_ffmpeg
from .voz import SR, Voz, narrar

FORMATOS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
FPS = 30
T_ANTES, T_DESPUES = 0.32, 0.32  # ventana de transición alrededor del corte
ACENTO = (255, 213, 74)


# ---------------------------------------------------------------- texto hablado vs. texto en pantalla
PAT = re.compile(r"\{([^|}]*)\|([^}]*)\}")


def separar(narracion):
    """'Gasta {200|doscientos}.' -> ('Gasta doscientos.', [(['Gasta'],1), (['200.'],1)])

    Lo de la izquierda sale en pantalla; lo de la derecha lo dice la voz.
    """
    protegido = PAT.sub(lambda m: "{" + m.group(1).replace(" ", "\x00") + "|" + m.group(2).replace(" ", "\x00") + "}", narracion)
    grupos, voz = [], []
    for tok in protegido.split():
        if PAT.search(tok):
            pant = PAT.sub(lambda m: m.group(1), tok).replace("\x00", " ").split()
            dicho = PAT.sub(lambda m: m.group(2), tok).replace("\x00", " ").split()
            if pant and dicho:
                grupos.append((pant, len(dicho)))
                voz.extend(dicho)
        else:
            grupos.append(([tok], 1))
            voz.append(tok)
    return " ".join(voz), grupos


def palabras_en_pantalla(grupos, tiempos):
    """Reparte los tiempos de las palabras dichas entre las palabras que se muestran."""
    if sum(n for _, n in grupos) != len(tiempos):
        return list(tiempos)
    out, i = [], 0
    for pant, n in grupos:
        s, e = tiempos[i][1], tiempos[i + n - 1][2]
        pesos = np.array([len(w) + 1.5 for w in pant], float)
        b = s + np.concatenate([[0], np.cumsum(pesos)]) / pesos.sum() * (e - s)
        for k, w in enumerate(pant):
            out.append((w, float(b[k]), float(b[k + 1])))
        i += n
    return out


# ---------------------------------------------------------------- cámara
class Camara:
    def __init__(self, ctx, s, cx, cy, paralaje=1.0):
        self.ctx, self.s, self.cx, self.cy = ctx, s, cx, cy
        W, H = ctx.W, ctx.H
        self.M = traslacion(W / 2, H / 2) @ escala(s) @ traslacion(-cx * W, -cy * H)

    def con_paralaje(self, f):
        return Camara(self.ctx, 1 + (self.s - 1) * f, self.cx, self.cy)


def _par(v, defecto):
    """[a, b] o a -> (a, b)"""
    if v is None:
        return defecto
    if isinstance(v, (int, float)):
        return float(v), float(v)
    if isinstance(v[0], (list, tuple)):
        return tuple(v[0]), tuple(v[1])
    if len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and isinstance(defecto[0], tuple):
        return tuple(v), tuple(v)
    return float(v[0]), float(v[1])


class Contexto:
    def __init__(self, W, H, carpeta, avisar):
        self.W, self.H, self.carpeta, self.avisar = W, H, carpeta, avisar


# ---------------------------------------------------------------- escena
class Escena:
    def __init__(self, ctx, datos, palabras, dur, idx, fondo, primer_plano):
        self.ctx, self.d, self.dur, self.idx = ctx, datos, dur, idx
        self.fondo, self.pp = fondo, primer_plano
        reloj = Reloj(palabras, ctx.avisar, idx)
        self.objetos, self.elementos = crear_elementos(datos, ctx, reloj)
        cam = datos.get("camara", {}) or {}
        self.zoom = _par(cam.get("zoom"), (1.0, 1.07))
        self.foco = _par(cam.get("foco"), ((0.5, 0.5), (0.5, 0.5)))
        tr = datos.get("transicion", "zoom")
        tr = tr if isinstance(tr, dict) else {"tipo": tr}
        self.trans = tr.get("tipo", "zoom")
        self.trans_foco = self._foco_trans(tr)
        self.eventos = []
        for o in self.objetos:
            if o.entra in ("pop", "sello"):
                self.eventos.append(o.t_in + (0.2 if o.entra == "sello" else 0))
        for e in self.elementos:
            if e.__class__.__name__ == "Cifra":
                self.eventos.append(e.t0)

    def _foco_trans(self, tr):
        h = tr.get("hacia")
        if h:
            for o in self.objetos:
                if o.id == h:
                    return ("obj", o)
            self.ctx.avisar(f"AVISO escena {self.idx + 1}: 'hacia' apunta a '{h}', que no existe.")
        f = tr.get("foco")
        if f:
            return ("pt", (float(f[0]), float(f[1])))
        return ("pt", (0.5, 0.5))

    def foco_salida(self, t):
        k, v = self.trans_foco
        if k == "obj":
            return v.centro(t)
        return v

    def camara(self, t, zoom_extra=1.0, foco_extra=None, peso=0.0, dx=0.0):
        p = suave(t / max(0.1, self.dur))
        s = (self.zoom[0] + (self.zoom[1] - self.zoom[0]) * p) * zoom_extra
        (fx0, fy0), (fx1, fy1) = self.foco
        cx, cy = fx0 + (fx1 - fx0) * p, fy0 + (fy1 - fy0) * p
        if foco_extra is not None:
            cx += (foco_extra[0] - cx) * peso
            cy += (foco_extra[1] - cy) * peso
        return Camara(self.ctx, s, cx + dx, cy)

    def dibujar(self, t, cam):
        ctx = self.ctx
        W, H = ctx.W, ctx.H
        cb = cam.con_paralaje(0.7)
        # píxel del fondo -> píxel de escena
        Mb = cb.M @ traslacion(-MARGEN * W, -MARGEN * H)
        frame = cv2.warpAffine(self.fondo, Mb[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        pp_dibujado = self.pp is None
        for e in self.elementos:
            if not pp_dibujado and e.z >= 90:
                self._pp(frame, cam)
                pp_dibujado = True
            e.dibujar(frame, t, cam)
        if not pp_dibujado:
            self._pp(frame, cam)
        return frame

    def _pp(self, frame, cam):
        ctx = self.ctx
        cf = cam.con_paralaje(1.25)
        componer(frame, self.pp, cf.M @ traslacion(-MARGEN * ctx.W, -MARGEN * ctx.H))


# ---------------------------------------------------------------- subtítulos palabra por palabra
class Subtitulos:
    def __init__(self, ctx, palabras, cfg):
        self.ctx = ctx
        self.cfg = cfg if isinstance(cfg, dict) else {}
        self.activo = cfg is not False
        self.S = int(ctx.W * 0.064 * float(self.cfg.get("tamano", 1.0)) * (1.0 if ctx.H >= ctx.W else 0.8))
        self.y = float(self.cfg.get("y", 0.15 if ctx.H > ctx.W * 1.2 else 0.12))
        self.estilo = self.cfg.get("estilo", "brillo")  # brillo | caja
        self.bloques = self._agrupar(palabras)
        self._cache = {}

    def _agrupar(self, palabras):
        bloques, cur = [], []
        for i, (w, s, e) in enumerate(palabras):
            if cur:
                chars = sum(len(x[0]) for x in cur) + len(w)
                if len(cur) >= 4 or chars > 20 or re.search(r"[.,;:!?…]$", cur[-1][0]) or s - cur[-1][2] > 0.5:
                    bloques.append(cur)
                    cur = []
            cur.append((w, s, e))
        if cur:
            bloques.append(cur)
        out = []
        for i, b in enumerate(bloques):
            ini = b[0][1] - 0.04
            fin = b[-1][2] + 0.45
            if i + 1 < len(bloques):
                fin = min(fin, bloques[i + 1][0][1] - 0.04)
            out.append((b, ini, fin))
        return out

    def _spr(self, w):
        if w not in self._cache:
            self._cache[w] = texto_sprite(w, self.S, (255, 255, 255), 800, sombra=0.7)
        return self._cache[w]

    def dibujar(self, frame, gt):
        if not self.activo:
            return
        W, H = self.ctx.W, self.ctx.H
        for b, ini, fin in self.bloques:
            if not (ini <= gt < fin):
                continue
            op_b = min(1, (fin - gt) / 0.12)
            S = self.S
            esp = S * 0.28
            anchos = [ancho_texto(w, S) for w, _, _ in b]
            # partir en líneas
            lineas, cur, acc = [], [], 0
            for k, a in enumerate(anchos):
                if cur and acc + esp + a > W * 0.86:
                    lineas.append(cur)
                    cur, acc = [], 0
                cur.append(k)
                acc += a + (esp if len(cur) > 1 else 0)
            lineas.append(cur)
            for li, linea in enumerate(lineas):
                total = sum(anchos[k] for k in linea) + esp * (len(linea) - 1)
                x = W / 2 - total / 2
                yc = self.y * H + (li - (len(lineas) - 1) / 2) * S * 1.15
                for k in linea:
                    w, s, e = b[k]
                    sig = b[k + 1][1] if k + 1 < len(b) else fin
                    if gt < s:
                        x += anchos[k] + esp
                        continue
                    p = min(1, (gt - s) / 0.16)
                    actual = gt < sig
                    op = (1.0 if actual else 0.5) * ease_out(p) * op_b
                    spr = self._spr(w)
                    m = S * 0.35
                    dy = (1 - ease_out(p)) * S * 0.25
                    if self.estilo == "caja" and actual and p > 0.3:
                        self._caja(frame, x, yc, anchos[k], S, ease_out(p))
                    M = traslacion(x - m, yc - spr.shape[0] / 2 + dy)
                    componer(frame, spr, M, op)
                    x += anchos[k] + esp
            break

    def _caja(self, frame, x, yc, ancho, S, p):
        """Recuadro azul de selección alrededor de la palabra que suena."""
        az = (59, 130, 246)
        pad = S * 0.14
        x0, x1 = int(x - pad), int(x + ancho + pad)
        y0, y1 = int(yc - S * 0.52 - pad * 0.3), int(yc + S * 0.42 + pad * 0.3)
        g = max(2, int(S * 0.05))
        roi = frame[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10]
        capa = roi.copy()
        cv2.rectangle(capa, (x0 - max(0, x0 - 10), y0 - max(0, y0 - 10)), (x1 - max(0, x0 - 10), y1 - max(0, y0 - 10)),
                      az, g, cv2.LINE_AA)
        for cx, cy in ((x0, y0), (x1, y1)):
            cv2.circle(capa, (cx - max(0, x0 - 10), cy - max(0, y0 - 10)), int(g * 1.6), (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(capa, (cx - max(0, x0 - 10), cy - max(0, y0 - 10)), int(g * 1.6), az, max(1, g // 2), cv2.LINE_AA)
        roi[:] = cv2.addWeighted(roi, 1 - p, capa, p, 0)

    def srt(self):
        def ts(t):
            t = max(0, t)
            return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round((t % 1) * 1000)) % 1000:03d}"
        out = []
        for i, (b, ini, fin) in enumerate(self.bloques, 1):
            out.append(f"{i}\n{ts(ini)} --> {ts(fin)}\n{' '.join(w for w, _, _ in b)}\n")
        return "\n".join(out)


# ---------------------------------------------------------------- producción
def _wav(ruta, mono):
    est = np.clip(mono, -1, 1)
    est = np.stack([est, est], 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((est * 32767).astype(np.int16).tobytes())


def _suavizar(x, n):
    if n <= 1:
        return x
    return np.convolve(x, np.ones(n, np.float32) / n, mode="same")


class Produccion:
    def __init__(self, guion, carpeta_guion, salida, calidad="alta", sin_voz=False, avisar=print):
        self.g = guion
        self.salida = Path(salida)
        self.avisar = avisar
        W, H = FORMATOS[guion.get("formato", "9:16")]
        if calidad == "rapida":
            W, H = int(W * 2 / 3) // 2 * 2, int(H * 2 / 3) // 2 * 2
        self.W, self.H = W, H
        self.ctx = Contexto(W, H, Path(carpeta_guion), avisar)
        self.semilla = sum(ord(c) for c in guion.get("titulo", "")) or 7
        self.voz = Voz(guion.get("voz"), guion.get("velocidad", 1.05), sin_voz=sin_voz, avisar=avisar)

    def preparar(self):
        self.avisar(f"Voz: {self.voz.motor}" + (f" ({self.voz.nombre})" if self.voz.motor in ("piper", "kokoro") else ""))
        self.tomas, pistas, t = [], [], 0.0
        for i, esc in enumerate(self.g["escenas"]):
            dicho, grupos = separar(esc.get("narracion", ""))
            audio, tiempos = narrar(self.voz, dicho)
            pant = palabras_en_pantalla(grupos, tiempos)
            lead = 0.15 if i == 0 else 0.22
            dur = max(float(esc.get("duracion_min", 1.6)), lead + len(audio) / SR + float(esc.get("pausa", 0.35)))
            todas = [(w, s + lead, e + lead) for w, s, e in pant]
            # el reloj busca tanto palabras dichas como mostradas
            buscar = sorted([(w, s + lead, e + lead) for w, s, e in tiempos] + todas, key=lambda x: x[1])
            self.tomas.append(dict(datos=esc, t0=t, dur=dur, palabras=todas, buscar=buscar))
            pistas.append((t + lead, audio))
            t += dur
        self.total = t
        N = int(math.ceil(self.total * SR)) + SR
        voz = np.zeros(N, np.float32)
        for t0, au in pistas:
            i = int(t0 * SR)
            voz[i:i + len(au)] += au[:max(0, N - i)]
        if np.abs(voz).max() > 0:
            voz *= 0.92 / np.abs(voz).max()
        self.voz_pista = voz[:int(self.total * SR)]
        self.palabras = [(w, s + tm["t0"], e + tm["t0"]) for tm in self.tomas for w, s, e in tm["palabras"]]

    def construir(self):
        g = self.g
        cache_f, cache_p = {}, {}
        self.escenas = []
        for i, tm in enumerate(self.tomas):
            d = tm["datos"]
            spec = d.get("fondo", g.get("fondo", "estudio"))
            svg_propio = None
            if isinstance(spec, dict) and spec.get("svg"):
                from .capas import cargar_svg
                svg_propio = cargar_svg(spec["svg"], self.ctx.carpeta)
            clave = json.dumps(spec, sort_keys=True)
            if clave not in cache_f:
                self.avisar(f"Fondo: {spec if isinstance(spec, str) else spec.get('tipo', 'svg')}")
                cache_f[clave] = crear_fondo(spec, self.W, self.H, self.semilla, svg_propio)
            pp = d.get("primer_plano", g.get("primer_plano"))
            if pp and pp not in cache_p:
                from .lienzo import Sprite
                cache_p[pp] = Sprite(crear_primer_plano(pp, self.W, self.H, self.semilla))
            self.escenas.append(Escena(self.ctx, d, tm["buscar"], tm["dur"], i, cache_f[clave], cache_p.get(pp)))
        self.subs = Subtitulos(self.ctx, self.palabras, g.get("subtitulos", True))
        self._vinetas = {}

    def _vineta(self, datos):
        """Oscurece bordes y la franja de subtítulos (luz de lámpara). 'vineta' 0-1, global o por escena."""
        v = float(datos.get("vineta", self.g.get("vineta", 0)) or 0)
        if v <= 0:
            return None
        if v not in self._vinetas:
            ys, xs = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
            d = np.sqrt(((xs - self.W / 2) / (self.W * 0.75)) ** 2 + ((ys - self.H * 0.55) / (self.H * 0.7)) ** 2)
            m = 1 - v * np.clip(d - 0.35, 0, 1) ** 1.4
            arriba = 1 - v * 0.55 * np.clip(1 - ys / (self.H * 0.3), 0, 1) ** 1.5
            m = np.clip(m * arriba, 0, 1)
            self._vinetas[v] = cv2.merge([(m * 255).astype(np.uint8)] * 3)
        return self._vinetas[v]

    # -------------------------------------------------------------- cuadro global
    def cuadro(self, gt, subtitulos=True):
        tomas = self.tomas
        k = 0
        while k + 1 < len(tomas) and gt >= tomas[k + 1]["t0"]:
            k += 1
        frame = None
        # ¿estamos cerca de un corte?
        for b in (k, k + 1):
            if b <= 0 or b >= len(tomas):
                continue
            tb = tomas[b]["t0"]
            if tb - T_ANTES <= gt < tb + T_DESPUES:
                frame = self._transicion(b, gt)
                break
        if frame is None:
            e = self.escenas[k]
            t = gt - tomas[k]["t0"]
            frame = e.dibujar(t, e.camara(t))
        vin = self._vineta(self.tomas[k]["datos"])
        if vin is not None:
            frame = cv2.multiply(frame, vin, scale=1 / 255)
        if subtitulos:
            self.subs.dibujar(frame, gt)
        return frame

    def _transicion(self, b, gt):
        A, B = self.escenas[b - 1], self.escenas[b]
        ta, tb = gt - self.tomas[b - 1]["t0"], gt - self.tomas[b]["t0"]
        p = (gt - (self.tomas[b]["t0"] - T_ANTES)) / (T_ANTES + T_DESPUES)
        tipo = A.trans
        W = self.W
        if tipo == "corte":
            return B.dibujar(tb, B.camara(tb)) if tb >= 0 else A.dibujar(ta, A.camara(ta))
        if tipo == "fundido":
            m = suave(p)
            fa = A.dibujar(ta, A.camara(ta))
            fb = B.dibujar(tb, B.camara(tb))
            return cv2.addWeighted(fa, 1 - m, fb, m, 0)
        if tipo == "barrido":
            m = suave((p - 0.35) / 0.3)
            fa = fb = None
            if m < 1:
                fa = A.dibujar(ta, A.camara(ta, dx=0.9 * p * p))
            if m > 0:
                fb = B.dibujar(tb, B.camara(tb, dx=-0.9 * (1 - p) ** 2))
            f = fb if fa is None else fa if fb is None else cv2.addWeighted(fa, 1 - m, fb, m, 0)
            k = int(60 * math.sin(math.pi * p) * W / 1080)
            if k > 2:
                f = cv2.blur(f, (k, 1))
            return f
        # zoom continuo (por defecto): la cámara entra hacia el foco y la escena siguiente llega desde lejos
        m = suave((p - 0.32) / 0.36)
        fa = fb = None
        if m < 1:
            foco = A.foco_salida(ta)
            fa = A.dibujar(ta, A.camara(ta, zoom_extra=1 + 2.2 * p ** 2.2, foco_extra=foco, peso=suave(p * 1.6)))
        if m > 0:
            fb = B.dibujar(tb, B.camara(tb, zoom_extra=0.7 + 0.3 * ease_out(p)))
        f = fb if fa is None else fa if fb is None else cv2.addWeighted(fa, 1 - m, fb, m, 0)
        r = 22 * math.sin(math.pi * p) ** 1.5 * W / 1080
        if r > 0.8:
            f = desenfocar_cuadro(f, r)
        return f

    # -------------------------------------------------------------- audio
    def mezclar_audio(self, ruta):
        n = len(self.voz_pista)
        mix = self.voz_pista.copy()
        mus = self.g.get("musica", "suave")
        if mus:
            estilo = {"animada": "comic", "electronica": "neon", "suave": "minimal"}.get(mus if isinstance(mus, str) else "suave", "minimal")
            m = musica.generar(estilo, self.total, self.semilla)[:n]
            env = _suavizar(np.abs(self.voz_pista), int(0.12 * SR))
            duck = _suavizar(1 - 0.6 * np.clip(env / 0.04, 0, 1), int(0.1 * SR))
            hay_voz = np.abs(self.voz_pista).max() > 0
            mix[:len(m)] += m * (0.22 if hay_voz else 0.6) * duck[:len(m)]
        pop = musica.efecto_pop("minimal")
        whoosh = musica.efecto_whoosh("minimal", self.semilla)
        for k, (tm, esc) in enumerate(zip(self.tomas, self.escenas)):
            if k > 0 and self.escenas[k - 1].trans != "corte":
                i = max(0, int((tm["t0"] - 0.25) * SR))
                seg = whoosh[:max(0, n - i)]
                mix[i:i + len(seg)] += seg * 0.45
            for te in esc.eventos:
                i = int((tm["t0"] + te) * SR)
                if 0 <= i < n:
                    seg = pop[:n - i]
                    mix[i:i + len(seg)] += seg * 0.16
        pico = np.abs(mix).max()
        if pico > 0.98:
            mix *= 0.98 / pico
        _wav(ruta, mix)

    # -------------------------------------------------------------- video
    def video(self, ruta_mp4, ruta_wav):
        ff = ruta_ffmpeg()
        if not ff:
            raise RuntimeError("No se encontró ffmpeg. Ejecuta scripts/instalar.py")
        cmd = [ff, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}", "-r", str(FPS),
               "-i", "-", "-i", str(ruta_wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
               "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ruta_mp4)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        total = int(round(self.total * FPS))
        inicio, aviso = time.time(), 0
        try:
            for i in range(total):
                proc.stdin.write(self.cuadro(i / FPS).tobytes())
                pct = int((i + 1) * 100 / total)
                if pct >= aviso + 10:
                    aviso = pct - pct % 10
                    self.avisar(f"Renderizando... {aviso}% ({time.time() - inicio:.0f}s)")
            proc.stdin.close()
            proc.wait()
        except BrokenPipeError:
            proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("ffmpeg falló al codificar el video")

    # -------------------------------------------------------------- portadas
    def _titulo(self, frame, titulo, y_rel):
        W, H = self.W, self.H
        S = int(W * (0.11 if H > W else 0.075))
        toks = [(m.group(1) or m.group(2), bool(m.group(1))) for m in re.finditer(r"\*([^*]+)\*|(\S+)", titulo)]
        palabras = []
        for txt, ac in toks:
            for w in txt.split():
                palabras.append((w, ac))
        esp = S * 0.26
        lineas, cur, acc = [], [], 0
        for w, ac in palabras:
            a = ancho_texto(w, S, 900)
            if cur and acc + esp + a > W * 0.86:
                lineas.append(cur)
                cur, acc = [], 0
            cur.append((w, ac, a))
            acc += a + (esp if len(cur) > 1 else 0)
        if cur:
            lineas.append(cur)
        # banda oscura para legibilidad
        alto = len(lineas) * S * 1.15 + S
        y0 = int(max(0, y_rel * H - alto / 2 - S * 0.6))
        y1 = int(min(H, y_rel * H + alto / 2 + S * 0.6))
        grad = np.linspace(0, 1, y1 - y0)
        grad = np.minimum(1, np.sin(np.pi * grad) * 1.6)[:, None, None] * 0.55
        frame[y0:y1] = (frame[y0:y1] * (1 - grad)).astype(np.uint8)
        for li, linea in enumerate(lineas):
            total = sum(a for _, _, a in linea) + esp * (len(linea) - 1)
            x = W / 2 - total / 2
            yc = y_rel * H + (li - (len(lineas) - 1) / 2) * S * 1.12
            for w, ac, a in linea:
                spr = texto_sprite(w, S, ACENTO if ac else (255, 255, 255), 900, sombra=0.8)
                componer(frame, spr, traslacion(x - S * 0.35, yc - spr.shape[0] / 2))
                x += a + esp

    def portadas(self):
        titulo = self.g.get("titulo", "")
        n = len(self.tomas)
        elegidas = []
        for k in [0, n // 2, max(1, n - 2) if n > 2 else n - 1]:
            if k not in elegidas:
                elegidas.append(k)
        rutas = []
        for v, k in enumerate(elegidas):
            tm = self.tomas[k]
            gt = tm["t0"] + min(tm["dur"] - T_ANTES - 0.05, max(0.8, tm["dur"] * 0.65))
            f = self.cuadro(gt, subtitulos=False)
            self._titulo(f, titulo, 0.2 if v != 1 else 0.78)
            ruta = self.salida / f"portada_{v + 1}.png"
            cv2.imwrite(str(ruta), cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            rutas.append(ruta)
        return rutas

    def vista_previa(self, ruta):
        thumbs = []
        for k, tm in enumerate(self.tomas):
            for fr in (0.3, 0.85):
                gt = tm["t0"] + min(tm["dur"] - T_ANTES - 0.02, max(T_DESPUES + 0.05, tm["dur"] * fr))
                f = self.cuadro(gt)
                th = cv2.resize(f, (self.W // 3, self.H // 3), interpolation=cv2.INTER_AREA)
                cv2.putText(th, f"{k + 1}{'ab'[fr > 0.5]}", (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 0), 6, cv2.LINE_AA)
                cv2.putText(th, f"{k + 1}{'ab'[fr > 0.5]}", (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255, 255, 255), 2, cv2.LINE_AA)
                thumbs.append(th)
        cols = min(6, len(thumbs))
        filas = []
        for i in range(0, len(thumbs), cols):
            fila = thumbs[i:i + cols]
            while len(fila) < cols:
                fila.append(np.full_like(thumbs[0], 255))
            filas.append(np.hstack(fila))
        cv2.imwrite(str(ruta), cv2.cvtColor(np.vstack(filas), cv2.COLOR_RGB2BGR))

    def _publicacion(self):
        g = self.g
        titulo = g.get("titulo", "").replace("*", "")
        desc = g.get("descripcion") or titulo
        tags = g.get("hashtags") or []
        tags = " ".join(t if t.startswith("#") else "#" + t for t in tags)
        txt = f"{titulo}\n\n{desc}\n\n{tags}\n".replace("\n\n\n", "\n\n")
        (self.salida / "publicacion.txt").write_text(txt, encoding="utf-8")

    def ejecutar(self, solo_vista_previa=False):
        self.salida.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        self.preparar()
        self.construir()
        if solo_vista_previa:
            ruta = self.salida / "vista_previa.png"
            self.vista_previa(ruta)
            self.avisar(f"Vista previa: {ruta}")
            return dict(vista_previa=str(ruta))
        self.avisar(f"Duración: {self.total:.1f}s · {len(self.tomas)} escenas · {self.W}x{self.H}")
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "audio.wav"
            self.mezclar_audio(wav)
            mp4 = self.salida / "video.mp4"
            self.video(mp4, wav)
        (self.salida / "subtitulos.srt").write_text(self.subs.srt(), encoding="utf-8")
        portadas = self.portadas()
        (self.salida / "guion.json").write_text(json.dumps(self.g, ensure_ascii=False, indent=2), encoding="utf-8")
        self._publicacion()
        self.avisar(f"Listo en {time.time() - t0:.0f}s: {mp4}")
        return dict(video=str(mp4), subtitulos=str(self.salida / "subtitulos.srt"),
                    publicacion=str(self.salida / "publicacion.txt"),
                    portadas=[str(p) for p in portadas], duracion=round(self.total, 1), voz=self.voz.motor)
