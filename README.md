# cortos-zoom: skill de videos explicativos con zoom continuo

<p align="center"><img src="assets/portada.jpg" width="270" alt="Ejemplo: así fumiga un dron"></p>

Skill para Claude (Claude Code, Codex o cualquier agente que lea skills y ejecute comandos). Convierte un tema en un video corto explicativo en español. Tiene dos estilos: **cómo funciona** (dron, panel solar) y **¿dónde dice eso?**, un explicador de leyes y normas con documentos resaltados, sellos y personajes.

Incluye:

- objetos ilustrados en **3D suave** (SVG que dibuja el propio agente),
- **cámara con zoom continuo** que entra de una escena a la siguiente sin cortes,
- **subtítulos palabra por palabra** arriba, con la palabra actual resaltada,
- **cifras animadas** en etiquetas ("200 litros"),
- **atleta articulado** que hace 12 ejercicios (sentadillas, tijeras, marcha, torsión…) para rutinas,
- **documentos con resaltador** que barre la frase mientras la voz la lee, **sellos**, libros, calendarios y **personajes** configurables (agentes, ciudadanos),
- partículas (rociado, gotas, chorro, burbujas, humo, chispas, confeti, brillos, lluvia),
- subtítulos estilo `brillo` o `caja` (recuadro de selección en la palabra actual), viñeta de luz,
- texto del post listo (`publicacion.txt` con descripción y hashtags),
- **11 fondos**: con profundidad (campo, cielo, estudio, ciudad, océano, noche, interior) e ilustrados (escritorio, carretera, barrio, escenario), y follaje en primer plano con paralaje,
- **voz humana en español** (Kokoro: Alex, Dora o Santa; local y gratis), música generada y efectos de sonido, audio a −14 LUFS,
- formatos 9:16, 4:5, 1:1 y 16:9, más portadas y subtítulos `.srt`.

Todo corre en tu computador y no se sube nada a ningún servidor.

## Voces

Tres voces humanas en español (Kokoro), locales y gratis. Elígelas con `"voz"` en el guion:

| Voz | Tipo | Muestra |
|---|---|---|
| `em_alex` | Hombre, cálida (por defecto) | [escuchar](assets/voces/em_alex.mp3) |
| `ef_dora` | Mujer, clara | [escuchar](assets/voces/ef_dora.mp3) |
| `em_santa` | Hombre, grave | [escuchar](assets/voces/em_santa.mp3) |

De respaldo, la skill puede usar Piper (`es_MX-claude-high`, `es_AR-daniela-high`, `es_ES-davefx-medium`) o la voz del sistema. Usa `"velocidad"` (0.6–1.6) para el ritmo; 1.05 suena ágil para shorts.

## Instalar

Requisitos: Python 3.10 o superior. ffmpeg viene incluido en la instalación.

```bash
git clone https://github.com/colombiahack/skill-Video.git cortos-zoom
cd cortos-zoom
python scripts/instalar.py --probar
```

El instalador crea un entorno propio en `.venv`, instala las dependencias, descarga la voz Kokoro (~340 MB, una sola vez) y hace un video de prueba.

**Como skill de Claude Code:** copia la carpeta a `~/.claude/skills/cortos-zoom/` (o a `.claude/skills/` de tu proyecto) y pide: *"hazme un short de cómo funciona un panel solar"*.

## Uso manual

```bash
python scripts/crear_video.py ejemplos/dron.json --vista-previa   # hoja de cuadros (rápido)
python scripts/crear_video.py ejemplos/dron.json                  # video 1080p
python scripts/ver_svg.py ejemplos/dron/*.svg                     # revisar dibujos
```

El resultado queda en `videos/<titulo>/`: `video.mp4`, `portada_1..3.png`, `subtitulos.srt`.

## Plantillas y textos

- **`plantillas/`**: un modelo listo por tipo de video (cómo funciona, ¿dónde dice eso?, noticia con cifras, línea de tiempo, rutina). Copia uno, cambia lo que está entre `[ ]` y genera el video. Ver `plantillas/README.md`.
- **`textos/`**: narración, descripción y hashtags de cada video de ejemplo, listos para copiar.

| Ejemplo | Estilo |
|---|---|
| `ejemplos/dron.json` | Cómo funciona |
| `ejemplos/panel_solar.json` | Cómo funciona |
| `ejemplos/normas.json` | ¿Dónde dice eso? |
| `ejemplos/salario_minimo.json` | Noticia con cifras |
| `ejemplos/moneda.json` | Línea de tiempo |
| `ejemplos/calistenia.json` | Rutina de ejercicios |
| `ejemplos/ataques_drones.json` | Noticia con cifras (barras verticales) |
| `ejemplos/vitamina_c.json` | Comparativo con datos (barras horizontales) |
| `ejemplos/lluvia_colombia.json` | Dato curioso con estadísticas (lluvia, pluviómetros) |
| `ejemplos/solsticio.json` | Explicador de ciencia (Tierra inclinada, Sol, calendarios) |

## Estructura

```
SKILL.md                  instrucciones para el agente
referencias/guion.md      formato completo del guion JSON
referencias/dibujo.md     cómo dibujar objetos en 3D suave
ejemplos/dron.json        ejemplo: así fumiga un dron (+ ejemplos/dron/*.svg)
ejemplos/panel_solar.json ejemplo: así funciona un panel solar (+ ejemplos/panel_solar/*.svg)
ejemplos/normas.json      ejemplo: ¿dónde dice que puedes viajar libre? (Constitución de Colombia, art. 24)
ejemplos/moneda.json      ejemplo: historia de la moneda en Colombia (línea de tiempo)
ejemplos/calistenia.json  ejemplo: calentamiento de 4 minutos con atleta articulado
ejemplos/salario_minimo.json ejemplo: salario mínimo 2027 en Colombia (noticia con cifras)
plantillas/               un modelo por tipo de video
textos/                   narración, descripción y hashtags de cada ejemplo
scripts/crear_video.py    genera el video
scripts/instalar.py       instala dependencias y voz
scripts/ver_svg.py        hoja de contacto de SVG
scripts/motor/            motor de render (fondos, capas, objetos integrados, cámara, voz, música)
fuentes/                  Montserrat (licencia OFL)
```

## Licencia

MIT. La fuente Montserrat se distribuye con la licencia SIL OFL (`fuentes/OFL-Montserrat.txt`).
