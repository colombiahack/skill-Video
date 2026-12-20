"""Música original generada por código para cada estilo (sin derechos de autor de terceros)."""
import random
from functools import lru_cache

import numpy as np

SR = 44100


def midi_hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a=0.005, d=0.1, s=0.6, r=0.1, dur=None):
    """ADSR simple; n muestras totales."""
    t = np.arange(n) / SR
    dur = dur if dur is not None else n / SR - r
    e = np.where(t < a, t / max(a, 1e-4), np.where(t < a + d, 1 - (1 - s) * (t - a) / max(d, 1e-4), s))
    rel = np.clip(1 - (t - dur) / max(r, 1e-4), 0, 1)
    return (e * np.where(t > dur, rel, 1)).astype(np.float32)


def decaimiento(n, tau):
    return np.exp(-np.arange(n) / (SR * tau)).astype(np.float32)


def osc(tipo, f, n, fase=0.0, ancho=0.5):
    t = np.arange(n) / SR
    ph = (f * t + fase) % 1.0
    if tipo == "seno":
        return np.sin(2 * np.pi * ph).astype(np.float32)
    if tipo == "cuadrada":
        return np.where(ph < ancho, 0.6, -0.6).astype(np.float32)
    if tipo == "triangulo":
        return (4 * np.abs(ph - 0.5) - 1).astype(np.float32)
    if tipo == "sierra":
        return (2 * ph - 1).astype(np.float32) * 0.7
    raise ValueError(tipo)


def pasa_bajos(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def eco(x, retardo, fb, mezcla):
    d = int(retardo * SR)
    y = x.copy()
    eco_ = np.zeros_like(x)
    g = mezcla
    for k in range(1, 5):
        if d * k >= len(x):
            break
        eco_[d * k:] += x[:-d * k] * g
        g *= fb
    return y + eco_


@lru_cache(maxsize=256)
def _pluck(f_int, n):
    f = f_int / 100
    p = max(2, int(SR / f))
    rng = np.random.default_rng(f_int)
    y = np.zeros(n + p, np.float32)
    y[:p] = rng.uniform(-1, 1, p).astype(np.float32)
    i = p
    while i < n + p:
        j = min(i + p, n + p)
        prev = y[i - p:j - p]
        prev2 = y[i - p - 1:j - p - 1] if i - p - 1 >= 0 else np.concatenate([[0], y[i - p:j - p - 1]])
        y[i:j] = 0.497 * (prev + prev2[:len(prev)])
        i = j
    return y[p:]


def pluck(f, n):
    return _pluck(int(f * 100), n).copy()


def bombo(n=None):
    n = n or int(SR * 0.35)
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 9)).astype(np.float32)


def caja(rng, n=None):
    n = n or int(SR * 0.22)
    t = np.arange(n) / SR
    ruido = rng.uniform(-1, 1, n).astype(np.float32)
    ruido = ruido - np.concatenate([[0], ruido[:-1]]) * 0.6
    return (ruido * np.exp(-t * 18) * 0.7 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.5).astype(np.float32)


def platillo(rng, n=None, tau=0.035):
    n = n or int(SR * 0.08)
    r = rng.uniform(-1, 1, n).astype(np.float32)
    r = r - np.concatenate([[0], r[:-1]])
    return r * decaimiento(n, tau) * 0.35


def aplauso(rng):
    n = int(SR * 0.2)
    out = np.zeros(n, np.float32)
    for k, off in enumerate((0, 0.011, 0.022)):
        i = int(off * SR)
        m = n - i
        out[i:] += platillo(rng, m, tau=0.012 if k < 2 else 0.05) * 1.6
    return out


PROGRESIONES = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 9, 5, 7], [0, 5, 9, 7]]


def acorde(raiz, grado):
    menor = grado in (2, 4, 9, 11)
    return [raiz + grado, raiz + grado + (3 if menor else 4), raiz + grado + 7]


def generar(estilo, dur, semilla=0):
    rng = random.Random(semilla)
    nrng = np.random.default_rng(semilla)
    bpm = {"minimal": 84, "comic": 118, "pixel": 132, "neon": 104}[estilo]
    beat = 60 / bpm
    raiz = rng.choice([57, 58, 60, 62, 63, 65])
    prog = rng.choice(PROGRESIONES)
    N = int((dur + 1.5) * SR)
    pistas = {k: np.zeros(N, np.float32) for k in ("arm", "bajo", "bat", "lead")}

    def poner(pista, i, x, g=1.0):
        if i >= N:
            return
        m = min(len(x), N - i)
        pistas[pista][i:i + m] += x[:m] * g

    compases = int(dur / (beat * 4)) + 2
    for c in range(compases):
        grado = prog[c % 4]
        notas = acorde(raiz, grado)
        t0 = c * 4 * beat
        i0 = int(t0 * SR)
        nb = int(4 * beat * SR)

        if estilo == "minimal":
            for k, nota in enumerate(notas + [notas[0] + 12]):
                f = midi_hz(nota)
                n = nb
                x = (osc("seno", f, n) + 0.25 * osc("seno", 2 * f, n)) * decaimiento(n, 1.4) * env(n, 0.01, 0.2, 0.8, 0.3)
                poner("arm", i0 + int(k * 0.018 * SR), x, 0.16)
            for b, nota in ((0, notas[0] - 12), (2, notas[0] - 12), (3.5, notas[2] - 24)):
                n = int(beat * 1.2 * SR)
                poner("bajo", i0 + int(b * beat * SR), osc("seno", midi_hz(nota), n) * env(n, 0.01, 0.1, 0.7, 0.1), 0.35)
            for b in (0, 2.5):
                poner("bat", i0 + int(b * beat * SR), bombo(), 0.55)
            for b in (1, 3):
                poner("bat", i0 + int(b * beat * SR), caja(nrng), 0.18)
            for b in range(8):
                sw = 0.08 * beat if b % 2 else 0
                poner("bat", i0 + int((b * 0.5 * beat + sw) * SR), platillo(nrng), 0.18)

        elif estilo == "comic":
            for b in range(8):
                arriba = b % 2 == 1
                orden = notas[::-1] if arriba else notas
                for k, nota in enumerate(orden + [orden[0] + 12]):
                    n = int(0.6 * SR)
                    poner("arm", i0 + int((b * 0.5 * beat + k * 0.012) * SR), pluck(midi_hz(nota + 12), n), 0.22 if not arriba else 0.15)
            for b, nota in ((0, notas[0]), (1.5, notas[2]), (2, notas[0]), (3, notas[1])):
                n = int(0.5 * SR)
                poner("bajo", i0 + int(b * beat * SR), pluck(midi_hz(nota - 12), n) * 1.3 + osc("seno", midi_hz(nota - 24), n) * decaimiento(n, 0.25) * 0.5, 0.55)
            for b in (0, 2):
                poner("bat", i0 + int(b * beat * SR), bombo(), 0.6)
            for b in (1, 3):
                poner("bat", i0 + int(b * beat * SR), aplauso(nrng), 0.5)
            for b in range(16):
                poner("bat", i0 + int(b * 0.25 * beat * SR), platillo(nrng, tau=0.02), 0.12 if b % 2 else 0.2)

        elif estilo == "pixel":
            arp = notas + [notas[0] + 12, notas[1] + 12, notas[0] + 12]
            for s in range(16):
                nota = arp[s % len(arp)] + 12
                n = int(0.25 * beat * SR)
                poner("arm", i0 + int(s * 0.25 * beat * SR), osc("cuadrada", midi_hz(nota), n, ancho=0.25) * env(n, 0.002, 0.05, 0.5, 0.02), 0.13)
            for s in range(8):
                nota = notas[0] - 12 + (12 if s % 2 else 0)
                n = int(0.5 * beat * SR * 0.9)
                poner("bajo", i0 + int(s * 0.5 * beat * SR), osc("triangulo", midi_hz(nota), n) * env(n, 0.002, 0.05, 0.8, 0.02), 0.4)
            if c % 2 == 1:
                for s in sorted(rng.sample(range(8), 4)):
                    nota = notas[rng.randrange(3)] + 24
                    n = int(0.45 * beat * SR)
                    poner("lead", i0 + int(s * 0.5 * beat * SR),
                          osc("cuadrada", midi_hz(nota), n, ancho=0.5) * env(n, 0.002, 0.08, 0.6, 0.05), 0.08)
            for b in (0, 2):
                poner("bat", i0 + int(b * beat * SR), bombo(int(0.15 * SR)), 0.6)
            for b in (1, 3):
                poner("bat", i0 + int(b * beat * SR), platillo(nrng, int(0.15 * SR), tau=0.06) * 2, 0.35)
            for b in range(8):
                poner("bat", i0 + int((b * 0.5 + 0.25) * beat * SR), platillo(nrng, tau=0.01), 0.15)

        elif estilo == "neon":
            for nota in notas + [notas[0] + 12]:
                n = nb
                f = midi_hz(nota)
                x = osc("sierra", f * 0.997, n) + osc("sierra", f * 1.004, n, 0.3)
                poner("arm", i0, x * env(n, 0.25, 0.3, 0.8, 0.4, dur=4 * beat - 0.3), 0.07)
            arp = [notas[0] + 12, notas[1] + 12, notas[2] + 12, notas[1] + 12]
            for s in range(16):
                n = int(0.25 * beat * SR)
                poner("lead", i0 + int(s * 0.25 * beat * SR), osc("sierra", midi_hz(arp[s % 4] + 12), n) * env(n, 0.002, 0.06, 0.3, 0.03), 0.07)
            for s in range(8):
                n = int(0.5 * beat * SR * 0.85)
                poner("bajo", i0 + int(s * 0.5 * beat * SR), osc("sierra", midi_hz(notas[0] - 24), n) * env(n, 0.003, 0.1, 0.6, 0.03), 0.3)
            for b in range(4):
                poner("bat", i0 + int(b * beat * SR), bombo(), 0.6)
            for b in (1, 3):
                poner("bat", i0 + int(b * beat * SR), caja(nrng), 0.35)
            for b in range(4):
                poner("bat", i0 + int((b + 0.5) * beat * SR), platillo(nrng, tau=0.04), 0.2)

    if estilo == "minimal":
        mix = pasa_bajos(pistas["arm"], 2600) + pasa_bajos(pistas["bajo"], 500) + pasa_bajos(pistas["bat"], 5000)
        mix = eco(mix, beat * 0.75, 0.35, 0.18)
        crujido = (nrng.random(N) < 0.0006).astype(np.float32) * nrng.uniform(-0.25, 0.25, N).astype(np.float32)
        mix += crujido + nrng.normal(0, 0.004, N).astype(np.float32)
    elif estilo == "comic":
        mix = eco(pistas["arm"], beat * 0.5, 0.3, 0.12) + pistas["bajo"] + pistas["bat"]
    elif estilo == "pixel":
        mix = eco(pistas["arm"], beat * 0.75, 0.3, 0.2) + pistas["bajo"] + pistas["bat"] + pistas["lead"]
    else:
        mix = (pasa_bajos(pistas["arm"], 1800) + eco(pasa_bajos(pistas["lead"], 3200), beat * 0.75, 0.4, 0.3)
               + pasa_bajos(pistas["bajo"], 700) + pistas["bat"])
        mix = eco(mix, 0.09, 0.3, 0.08)

    mix = mix[:int(dur * SR)]
    pico = np.abs(mix).max() or 1
    mix = mix / pico * 0.9
    fade = int(min(1.2, dur / 4) * SR)
    mix[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    mix[:int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR), dtype=np.float32)
    return mix.astype(np.float32)


# ---------------------------------------------------------------- efectos
def efecto_pop(estilo):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    if estilo == "pixel":
        f = np.where(t < 0.04, 880, 1320)
        return (np.where((f * t) % 1 < 0.5, 0.5, -0.5) * np.exp(-t * 25)).astype(np.float32)
    f = 500 + 900 * np.exp(-t * 40)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)).astype(np.float32)


def efecto_whoosh(estilo, semilla=0):
    n = int(0.35 * SR)
    rng = np.random.default_rng(semilla)
    r = rng.uniform(-1, 1, n).astype(np.float32)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    x = pasa_bajos(r, 2500) * e
    if estilo == "pixel":
        t = np.arange(n) / SR
        f = 200 + 1200 * t / t[-1]
        x = np.where((np.cumsum(f) / SR) % 1 < 0.5, 0.3, -0.3).astype(np.float32) * np.exp(-t * 8)
    return x.astype(np.float32) * 0.6
