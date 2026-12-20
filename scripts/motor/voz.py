"""Narración en español.

Orden de preferencia:
  1. Piper (voz neuronal local y gratuita).
  2. Voz del sistema (macOS `say`, Windows SAPI, Linux `espeak-ng`).
  3. Sin voz: el video sale con música y subtítulos.
"""
import base64
import io
import os
import platform
import re
import shutil
import subprocess
import tempfile
import urllib.request
import wave
from pathlib import Path

import numpy as np

from .util import ruta_ffmpeg

SR = 44100
CARPETA_VOCES = Path(os.environ.get("CORTOS_VOCES", Path.home() / ".cortos-animados" / "voces"))
VOZ_DEFECTO = "es_MX-claude-high"
URL_VOCES = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
VOCES = {
    "es_MX-claude-high": "México, voz masculina (recomendada)",
    "es_AR-daniela-high": "Argentina, voz femenina",
    "es_MX-ald-medium": "México, voz masculina",
    "es_ES-davefx-medium": "España, voz masculina",
    "es_ES-sharvard-medium": "España, voz femenina y masculina",
}


def url_voz(nombre):
    lang, quien, calidad = nombre.split("-")
    return f"{URL_VOCES}/{lang.split('_')[0]}/{lang}/{quien}/{calidad}/{nombre}"


def descargar_voz(nombre, avisar=print):
    CARPETA_VOCES.mkdir(parents=True, exist_ok=True)
    for ext in (".onnx.json", ".onnx"):
        destino = CARPETA_VOCES / f"{nombre}{ext}"
        if destino.exists() and destino.stat().st_size > 0:
            continue
        avisar(f"Descargando voz {nombre}{ext} ...")
        tmp = destino.with_suffix(destino.suffix + ".part")
        with urllib.request.urlopen(url_voz(nombre) + ext + "?download=true", timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(destino)
    return CARPETA_VOCES / f"{nombre}.onnx"


def _wav_a_float(datos_wav):
    with wave.open(io.BytesIO(datos_wav), "rb") as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    a = np.frombuffer(raw, np.int16 if sw == 2 else np.int32).astype(np.float32)
    a /= 32768.0 if sw == 2 else 2147483648.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    return a, sr


def remuestrear(a, sr):
    if sr == SR or len(a) == 0:
        return a.astype(np.float32)
    n = int(round(len(a) * SR / sr))
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def recortar_silencio(a, umbral=0.015):
    if len(a) == 0:
        return a
    win = int(SR * 0.01)
    n = len(a) // win
    if n == 0:
        return a
    e = np.abs(a[:n * win]).reshape(n, win).max(1)
    on = np.where(e > umbral * max(1e-6, e.max()) * 4)[0]
    if len(on) == 0:
        return a[:0]
    i0 = max(0, on[0] - 2) * win
    i1 = min(len(a), (on[-1] + 3) * win)
    return a[i0:i1]


def _decodificar(ruta):
    ff = ruta_ffmpeg()
    out = subprocess.run([ff, "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


class Voz:
    def __init__(self, nombre=None, velocidad=1.0, sin_voz=False, avisar=print):
        self.nombre = nombre or VOZ_DEFECTO
        self.velocidad = float(velocidad or 1.0)
        self.avisar = avisar
        self.motor = "silencio"
        self._piper = None
        if sin_voz:
            return
        if self._cargar_piper():
            self.motor = "piper"
        elif self._detectar_sistema():
            self.motor = "sistema"
        else:
            avisar("AVISO: no hay voz disponible; el video saldrá sin narración (con música y subtítulos). "
                   "Ejecuta scripts/instalar.py para instalar la voz.")

    # ---------------------------------------------------------------- piper
    def _cargar_piper(self):
        try:
            try:
                from piper_tts import PiperVoice
            except ImportError:
                from piper import PiperVoice
        except Exception:
            return False
        modelo = CARPETA_VOCES / f"{self.nombre}.onnx"
        if not modelo.exists():
            try:
                modelo = descargar_voz(self.nombre, self.avisar)
            except Exception as e:
                self.avisar(f"AVISO: no se pudo descargar la voz {self.nombre}: {e}")
                return False
        try:
            self._piper = PiperVoice.load(str(modelo))
            return True
        except Exception as e:
            self.avisar(f"AVISO: no se pudo cargar Piper: {e}")
            return False

    def _piper_frase(self, texto):
        ls = 1.0 / self.velocidad
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            try:
                try:
                    from piper_tts import SynthesisConfig
                except ImportError:
                    from piper import SynthesisConfig
                self._piper.synthesize_wav(texto, w, syn_config=SynthesisConfig(length_scale=ls))
            except (ImportError, AttributeError, TypeError):
                self._piper.synthesize(texto, w, length_scale=ls)  # piper-tts 1.2
        a, sr = _wav_a_float(buf.getvalue())
        return remuestrear(a, sr)

    # ---------------------------------------------------------------- sistema
    def _detectar_sistema(self):
        so = platform.system()
        if so == "Darwin" and shutil.which("say"):
            try:
                lista = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=20).stdout
            except Exception:
                return False
            voces = [l.split()[0] for l in lista.splitlines() if re.search(r"\bes[_-](MX|US|419|CO|ES|AR)", l)]
            pref = [v for v in voces if v in ("Paulina", "Juan", "Mónica", "Monica", "Jorge")]
            self._voz_sis = (pref or voces or [None])[0]
            return self._voz_sis is not None
        if so == "Windows" and shutil.which("powershell"):
            return True
        if shutil.which("espeak-ng"):
            return True
        return False

    def _sistema_frase(self, texto):
        so = platform.system()
        with tempfile.TemporaryDirectory() as td:
            if so == "Darwin":
                ruta = Path(td) / "v.aiff"
                rate = int(185 * self.velocidad)
                subprocess.run(["say", "-v", self._voz_sis, "-r", str(rate), "-o", str(ruta), texto], check=True, timeout=120)
            elif so == "Windows":
                ruta = Path(td) / "v.wav"
                t = texto.replace("'", "''")
                rate = int(round((self.velocidad - 1) * 10))
                ps = ("Add-Type -AssemblyName System.Speech;"
                      "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                      "$v=$s.GetInstalledVoices()|?{$_.VoiceInfo.Culture.Name -like 'es-*'}|select -First 1;"
                      "if($v){$s.SelectVoice($v.VoiceInfo.Name)};"
                      f"$s.Rate={rate};$s.SetOutputToWaveFile('{ruta}');$s.Speak('{t}');$s.Dispose()")
                enc = base64.b64encode(ps.encode("utf-16-le")).decode()
                subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", enc], check=True, timeout=120,
                               capture_output=True)
            else:
                ruta = Path(td) / "v.wav"
                subprocess.run(["espeak-ng", "-v", "es-419", "-s", str(int(165 * self.velocidad)), "-w", str(ruta), texto],
                               check=True, timeout=120)
            return _decodificar(ruta)

    # ---------------------------------------------------------------- API
    def frase(self, texto):
        """Devuelve audio mono float32 a 44.1 kHz sin silencios en los extremos (o None si no hay voz)."""
        texto = texto.strip()
        if not texto or self.motor == "silencio":
            return None
        try:
            a = self._piper_frase(texto) if self.motor == "piper" else self._sistema_frase(texto)
        except Exception as e:
            self.avisar(f"AVISO: falló la voz ({e}); se continúa sin narración en esta frase.")
            return None
        return recortar_silencio(a)


# ---------------------------------------------------------------- tiempos por palabra
def dividir_frases(texto):
    partes = [p.strip() for p in re.findall(r"(?:(?<=\d)[.,](?=\d)|[^.,;:!?…])+[.,;:!?…]*", texto)]
    return [p for p in partes if re.search(r"\w", p)]


def pausa_tras(frase, velocidad):
    f = frase.rstrip()
    if f.endswith(("…", "...")):
        p = 0.38
    elif f.endswith((".", "!", "?")):
        p = 0.30
    elif f.endswith((",", ";", ":")):
        p = 0.14
    else:
        p = 0.08
    return p / velocidad


def narrar(voz, texto):
    """Sintetiza un texto frase por frase.

    Devuelve (audio float32, [(palabra, inicio, fin)]) con tiempos relativos al inicio del audio.
    """
    trozos, palabras, t = [], [], 0.0
    for fr in dividir_frases(texto):
        ws = fr.split()
        a = voz.frase(fr)
        if a is None or len(a) < SR * 0.05:
            dur = max(0.4, len(re.sub(r"\s", "", fr)) / (15.0 * voz.velocidad))
            a = np.zeros(int(dur * SR), np.float32)
        dur = len(a) / SR
        pesos = np.array([len(re.sub(r"\W", "", w)) + 1.6 for w in ws], np.float64)
        bordes = np.concatenate([[0], np.cumsum(pesos)]) / pesos.sum() * dur
        for i, w in enumerate(ws):
            palabras.append((w, float(t + bordes[i]), float(t + bordes[i + 1])))
        trozos.append(a)
        gap = pausa_tras(fr, voz.velocidad)
        trozos.append(np.zeros(int(gap * SR), np.float32))
        t += dur + gap
    if trozos:
        trozos.pop()  # sin pausa al final
    audio = np.concatenate(trozos) if trozos else np.zeros(0, np.float32)
    return audio, palabras
