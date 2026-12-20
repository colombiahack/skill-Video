#!/usr/bin/env python3
"""Hoja de contacto de SVG para revisar dibujos antes de usarlos.

Uso:
    python ver_svg.py carpeta/*.svg [--alto 420] [--fondo "#9fc8a8"]
Crea _svg.png en la carpeta del primer archivo, con cada dibujo sobre un fondo neutro y su nombre.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
_VENV = RAIZ / ".venv"
_PY = _VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if _PY.exists() and Path(sys.prefix).resolve() != _VENV.resolve() and not os.environ.get("CORTOS_SIN_VENV"):
    sys.exit(subprocess.run([str(_PY), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svgs", nargs="+")
    ap.add_argument("--alto", type=int, default=420)
    ap.add_argument("--fondo", default="#9fc8a8")
    a = ap.parse_args()
    import cv2
    import numpy as np
    from motor.lienzo import rasterizar
    c = a.fondo.lstrip("#")
    bg = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    ims = []
    for f in a.svgs:
        try:
            im = rasterizar(Path(f).read_text(encoding="utf-8"), None, a.alto)
        except Exception as e:
            print(f"ERROR en {f}: {e}")
            continue
        h, w = im.shape[:2]
        lienzo = np.zeros((h + 50, w + 40, 3), np.uint8)
        lienzo[:] = bg
        al = im[..., 3:4].astype(np.float32) / 255
        lienzo[20:20 + h, 20:20 + w] = (im[..., :3] + lienzo[20:20 + h, 20:20 + w] * (1 - al)).astype(np.uint8)
        cv2.putText(lienzo, Path(f).name, (20, h + 42), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (30, 30, 30), 2, cv2.LINE_AA)
        ims.append(lienzo)
    if not ims:
        sys.exit("No se pudo dibujar ningún SVG.")
    H = max(i.shape[0] for i in ims)
    ims = [np.pad(i, ((0, H - i.shape[0]), (0, 0), (0, 0)), constant_values=bg[0]) for i in ims]
    salida = Path(a.svgs[0]).parent / "_svg.png"
    cv2.imwrite(str(salida), cv2.cvtColor(np.hstack(ims), cv2.COLOR_RGB2BGR))
    print(f"Hoja de contacto: {salida}")


if __name__ == "__main__":
    main()
