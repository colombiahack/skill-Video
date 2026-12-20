#!/usr/bin/env python3
"""Instala todo lo que necesita cortos-zoom.

- Crea un entorno virtual propio en <skill>/.venv (no toca tu Python del sistema).
- Instala Pillow, NumPy, OpenCV, resvg e imageio-ffmpeg (trae su propio ffmpeg).
- Instala Piper y descarga la voz en español (~60-110 MB, una sola vez).

Uso:
    python instalar.py                       # instala con la voz por defecto
    python instalar.py --voz es_AR-daniela-high
    python instalar.py --probar              # además crea un video de prueba
    python instalar.py --verificar           # solo revisa el estado
"""
import argparse
import platform
import subprocess
import sys
import venv
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VENV = RAIZ / ".venv"
BASE = ["pillow>=10", "numpy>=1.24", "opencv-python-headless>=4.8", "imageio-ffmpeg>=0.4.9", "resvg-py>=0.2"]
VOZ = ["piper-tts>=1.2"]


def py_venv():
    return VENV / ("Scripts/python.exe" if platform.system() == "Windows" else "bin/python")


def pip(py, paquetes):
    r = subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "--disable-pip-version-check", *paquetes])
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voz", default="es_MX-claude-high")
    ap.add_argument("--probar", action="store_true")
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()

    if sys.version_info < (3, 10):
        sys.exit(f"Necesitas Python 3.10 o superior (tienes {platform.python_version()}). Descárgalo en https://www.python.org/downloads/")

    if a.verificar:
        return verificar(a.voz)

    print(f"== cortos-zoom: instalando en {VENV}")
    if not py_venv().exists():
        print("Creando entorno virtual...")
        venv.EnvBuilder(with_pip=True).create(VENV)
    py = py_venv()
    subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "--disable-pip-version-check", "pip"], capture_output=True)

    print("Instalando librerías de video...")
    if not pip(py, BASE):
        sys.exit("No se pudieron instalar las librerías base. Revisa tu conexión a internet y vuelve a intentar.")

    print("Instalando la voz (Piper)...")
    voz_ok = pip(py, VOZ)
    if not voz_ok:
        print("AVISO: Piper no se pudo instalar en este equipo. Los videos usarán la voz del sistema o saldrán sin narración.")
    else:
        r = subprocess.run([str(py), "-c",
                            "import sys; sys.path.insert(0, %r)\nfrom motor.voz import descargar_voz\ntry:\n    descargar_voz(%r)\nexcept Exception as e:\n    print('Error:', getattr(e, 'reason', e)); sys.exit(1)"
                            % (str(RAIZ / "scripts"), a.voz)])
        if r.returncode != 0:
            print("AVISO: no se pudo descargar la voz. Se reintentará al crear el primer video.")

    verificar(a.voz, py)
    if a.probar:
        print("\nCreando un video de prueba (calidad rápida)...")
        subprocess.run([str(py), str(RAIZ / "scripts" / "crear_video.py"), str(RAIZ / "ejemplos" / "dron.json"),
                        "--calidad", "rapida", "--salida", str(Path.cwd() / "videos" / "prueba")])


def verificar(voz, py=None):
    py = py or (py_venv() if py_venv().exists() else Path(sys.executable))
    codigo = f"""
import sys, importlib
sys.path.insert(0, {str(RAIZ / 'scripts')!r})
ok = True
for m in ('PIL', 'numpy', 'cv2', 'resvg_py'):
    try:
        importlib.import_module(m); print('  [ok]', m)
    except Exception as e:
        ok = False; print('  [falta]', m)
from motor.util import ruta_ffmpeg
print('  [ok] ffmpeg' if ruta_ffmpeg() else '  [falta] ffmpeg'); ok = ok and bool(ruta_ffmpeg())
try:
    try:
        import piper_tts
    except ImportError:
        import piper
    print('  [ok] piper')
except Exception:
    print('  [opcional] piper no instalado')
from motor.voz import CARPETA_VOCES
v = CARPETA_VOCES / ({voz!r} + '.onnx')
print('  [ok] voz ' + {voz!r} if v.exists() else '  [opcional] voz ' + {voz!r} + ' sin descargar')
print('LISTO' if ok else 'INCOMPLETO')
"""
    print("\n== Verificación")
    r = subprocess.run([str(py), "-c", codigo])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
