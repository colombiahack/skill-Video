#!/usr/bin/env python3
"""Crea un video explicativo con zoom continuo a partir de un guion JSON y sus dibujos SVG.

Uso:
    python crear_video.py guion.json                 # video completo
    python crear_video.py guion.json --vista-previa  # hoja con 2 cuadros por escena (rápido, sin voz)
    python crear_video.py guion.json --calidad rapida --salida carpeta --sin-voz
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

_VENV = RAIZ / ".venv"
_PY = _VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if _PY.exists() and Path(sys.prefix).resolve() != _VENV.resolve() and not os.environ.get("CORTOS_SIN_VENV"):
    sys.exit(subprocess.run([str(_PY), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)

FORMATOS = ("9:16", "4:5", "1:1", "16:9")
FONDOS = ("campo", "cielo", "estudio", "ciudad", "oceano", "noche", "interior", "escritorio", "carretera", "barrio", "escenario")
PRIMEROS = ("cultivo", "pasto", "hojas")
ENTRADAS = ("pop", "bajar", "subir", "izquierda", "derecha", "fundido", "crecer", "sello", "ninguna")
TIPOS = ("svg", "tanque", "documento", "libro", "sello", "calendario", "persona", "moneda", "billete", "atleta", "fruta")
MOVIMIENTOS = ("flotar", "vibrar", "balancear", "girar", "latir", "ninguno")
EFECTOS = ("rociado", "gotas", "chorro", "burbujas", "humo", "chispas", "brillos", "confeti", "lluvia")
TRANSICIONES = ("zoom", "corte", "fundido", "barrido")


def _fondo_ok(f):
    if isinstance(f, str):
        return f in FONDOS
    return isinstance(f, dict) and (f.get("svg") or f.get("tipo", "estudio") in FONDOS)


def validar(g, carpeta):
    E = []
    if not isinstance(g, dict):
        return ["El guion debe ser un objeto JSON."]
    if g.get("formato", "9:16") not in FORMATOS:
        E.append(f"formato debe ser uno de {FORMATOS}")
    if "fondo" in g and not _fondo_ok(g["fondo"]):
        E.append(f"fondo debe ser uno de {FONDOS} o {{\"svg\": \"archivo.svg\"}}")
    v = g.get("velocidad", 1.05)
    if not isinstance(v, (int, float)) or not 0.6 <= v <= 1.6:
        E.append("velocidad debe estar entre 0.6 y 1.6")
    esc = g.get("escenas")
    if not isinstance(esc, list) or not esc:
        return E + ["escenas debe ser una lista con al menos una escena"]
    for i, e in enumerate(esc, 1):
        if not str(e.get("narracion", "")).strip():
            E.append(f"escena {i}: falta 'narracion'")
        if "fondo" in e and not _fondo_ok(e["fondo"]):
            E.append(f"escena {i}: fondo no válido")
        pp = e.get("primer_plano", g.get("primer_plano"))
        if pp and pp not in PRIMEROS:
            E.append(f"escena {i}: primer_plano debe ser uno de {PRIMEROS}")
        tr = e.get("transicion", "zoom")
        tt = tr.get("tipo", "zoom") if isinstance(tr, dict) else tr
        if tt not in TRANSICIONES:
            E.append(f"escena {i}: transicion debe ser una de {TRANSICIONES}")
        ids = set()
        for j, o in enumerate(e.get("objetos", []) or [], 1):
            ids.add(o.get("id"))
            if o.get("tipo", "svg") not in TIPOS:
                E.append(f"escena {i}, objeto {j}: tipo debe ser uno de {TIPOS}")
            if o.get("tipo", "svg") == "svg":
                s = str(o.get("svg", ""))
                if not s:
                    E.append(f"escena {i}, objeto {j}: falta 'svg' (archivo o código <svg>)")
                elif not s.lstrip().startswith("<") and not (carpeta / s).exists() and not Path(s).exists():
                    E.append(f"escena {i}, objeto {j}: no existe el archivo {s}")
            if o.get("entra", "pop") not in ENTRADAS:
                E.append(f"escena {i}, objeto {j}: entra debe ser uno de {ENTRADAS}")
            if o.get("movimiento", "flotar") not in MOVIMIENTOS:
                E.append(f"escena {i}, objeto {j}: movimiento debe ser uno de {MOVIMIENTOS}")
        for j, f in enumerate(e.get("efectos", []) or [], 1):
            if f.get("tipo") not in EFECTOS:
                E.append(f"escena {i}, efecto {j}: tipo debe ser uno de {EFECTOS}")
            if f.get("objeto") and f["objeto"] not in ids:
                E.append(f"escena {i}, efecto {j}: el objeto '{f['objeto']}' no existe en esta escena")
    return E


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.replace("*", "")).strip("-").lower()
    return s[:50] or "video"


def main():
    ap = argparse.ArgumentParser(description="Video explicativo con zoom continuo, voz y subtítulos.")
    ap.add_argument("guion")
    ap.add_argument("--salida")
    ap.add_argument("--calidad", choices=("alta", "rapida"), default="alta")
    ap.add_argument("--vista-previa", action="store_true")
    ap.add_argument("--sin-voz", action="store_true")
    a = ap.parse_args()

    ruta = Path(a.guion).resolve()
    try:
        g = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception as e:
        sys.exit(f"No se pudo leer el guion: {e}")
    errores = validar(g, ruta.parent)
    if errores:
        sys.exit("El guion tiene errores:\n- " + "\n- ".join(errores))
    try:
        from motor.render import Produccion
    except ImportError as e:
        sys.exit(f"Faltan dependencias ({e.name}). Ejecuta primero: python {RAIZ / 'scripts' / 'instalar.py'}")
    salida = Path(a.salida) if a.salida else Path("videos") / slug(g.get("titulo", "video"))
    prod = Produccion(g, ruta.parent, salida, calidad=a.calidad, sin_voz=a.sin_voz or a.vista_previa)
    res = prod.ejecutar(solo_vista_previa=a.vista_previa)
    print("RESULTADO " + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
