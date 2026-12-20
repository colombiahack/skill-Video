# cortos-zoom: skill de videos explicativos con zoom continuo

<p align="center"><img src="assets/portada.jpg" width="270" alt="Ejemplo: así fumiga un dron"></p>

Skill para Claude (Claude Code, Codex o cualquier agente que lea skills y ejecute comandos). Convierte un tema en un video corto de "cómo funciona", en español:

- objetos ilustrados en **3D suave** (SVG que dibuja el propio agente),
- **cámara con zoom continuo** que entra de una escena a la siguiente sin cortes,
- **subtítulos palabra por palabra** arriba, con la palabra actual resaltada,
- **cifras animadas** en etiquetas ("200 litros"),
- partículas (rociado, gotas, chorro, burbujas, humo, chispas, confeti, brillos),
- **fondos con profundidad de campo** (campo, cielo, estudio, ciudad, océano, noche, interior) y follaje en primer plano con paralaje,
- voz en español (Piper, local y gratis), música generada y efectos de sonido,
- formatos 9:16, 4:5, 1:1 y 16:9, más portadas y subtítulos `.srt`.

Todo corre en tu computador y no se sube nada a ningún servidor.

## Instalar

Requisitos: Python 3.10 o superior. ffmpeg viene incluido en la instalación.

```bash
git clone https://github.com/colombiahack/skill-Video.git cortos-zoom
cd cortos-zoom
python scripts/instalar.py --probar
```

El instalador crea un entorno propio en `.venv`, instala las dependencias, descarga la voz y hace un video de prueba.

**Como skill de Claude Code:** copia la carpeta a `~/.claude/skills/cortos-zoom/` (o a `.claude/skills/` de tu proyecto) y pide: *"hazme un short de cómo funciona un panel solar"*.

## Uso manual

```bash
python scripts/crear_video.py ejemplos/dron.json --vista-previa   # hoja de cuadros (rápido)
python scripts/crear_video.py ejemplos/dron.json                  # video 1080p
python scripts/ver_svg.py ejemplos/dron/*.svg                     # revisar dibujos
```

El resultado queda en `videos/<titulo>/`: `video.mp4`, `portada_1..3.png`, `subtitulos.srt`.

## Estructura

```
SKILL.md                  instrucciones para el agente
referencias/guion.md      formato completo del guion JSON
referencias/dibujo.md     cómo dibujar objetos en 3D suave
ejemplos/dron.json        ejemplo completo (+ ejemplos/dron/*.svg)
scripts/crear_video.py    genera el video
scripts/instalar.py       instala dependencias y voz
scripts/ver_svg.py        hoja de contacto de SVG
scripts/motor/            motor de render (fondos, capas, cámara, voz, música)
fuentes/                  Montserrat (licencia OFL)
```

## Licencia

MIT. La fuente Montserrat se distribuye con la licencia SIL OFL (`fuentes/OFL-Montserrat.txt`).
