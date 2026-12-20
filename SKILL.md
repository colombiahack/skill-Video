---
name: cortos-zoom
description: Crea videos cortos explicativos de "cómo funciona" en español, con objetos ilustrados en 3D suave, cámara con zoom continuo de una escena a otra, voz, subtítulos palabra por palabra, cifras animadas y música (MP4 vertical). Úsala cuando pidan un short, reel o TikTok explicativo en ese estilo, o "como el video del dron".
---

# Cortos con zoom continuo

Estilo: un objeto protagonista dibujado en 3D suave (degradados, brillos, sombra) sobre un fondo desenfocado. La cámara se acerca a una parte del objeto y "entra" a la escena siguiente sin cortes. Arriba van subtítulos que se encienden palabra por palabra, y las cifras salen en etiquetas oscuras que cuentan ("200 litros").

Flujo: **guion → dibujos SVG → vista previa → video**. Todo corre en local y gratis. Las rutas son relativas a la carpeta de esta skill. Hay dos ejemplos completos: `ejemplos/dron.json` y `ejemplos/panel_solar.json`.

## 1. Preparar (solo la primera vez)

```bash
python scripts/instalar.py --verificar
```

Si dice `INCOMPLETO` o la voz Kokoro aparece "sin descargar", ejecuta `python scripts/instalar.py`. La voz humana es Kokoro (`em_alex` por defecto, `ef_dora` mujer, `em_santa` grave), y se descarga una vez desde GitHub (~340 MB). Si no está, usa Piper o la voz del sistema, que suena robótica. Avísale al usuario si el `RESULTADO` dice `"voz": "sistema"` o `"silencio"`.

## 2. Planear con el usuario

Necesitas el **tema**. Si no dice más, usa 9:16, 25–40 s, 5–7 escenas, y menciónalo en una línea. Escribe primero la narración completa y muéstrasela para que la apruebe antes de dibujar; es lo más caro de rehacer.

Piensa el video como **un viaje de cámara**: cada escena muestra un objeto o una parte, y la transición `zoom` entra hacia el detalle que explica la escena siguiente (dron → su tanque → la boquilla → el campo).

## 3. Escribir el guion

Lee `referencias/guion.md`. Crea una carpeta de trabajo con `guion.json` y una subcarpeta para los SVG. Reglas clave:

- Primera escena: gancho con una cifra o pregunta. Última escena: cierre con pregunta al público.
- Cada `narracion` lleva 1–2 frases cortas, de tú. Escribe los números como `{200|doscientos}`: lo de la izquierda sale en pantalla y lo de la derecha lo dice la voz.
- Las animaciones se sincronizan con palabras de la narración (`"en": "tractor"`).
- Cuida que los objetos no tapen la franja de subtítulos (y ≈ 0,15) y que las cifras no se encimen con los objetos.

## 4. Dibujar los objetos

Lee `referencias/dibujo.md` y dibuja cada objeto como un SVG propio. Ese archivo explica el estilo, la paleta, las capas y la lista de verificación. Los SVG de `ejemplos/dron/` son la referencia de calidad. Revisa cada dibujo antes de seguir:

```bash
python scripts/ver_svg.py carpeta/*.svg     # hoja de contacto en carpeta/_svg.png
```

Ábrela y corrige lo que se vea plano, deforme o con texto cortado.

## 5. Vista previa y video

```bash
python scripts/crear_video.py guion.json --vista-previa   # vista_previa.png: 2 cuadros por escena
python scripts/crear_video.py guion.json                  # video completo
```

Opciones: `--calidad rapida` (720p), `--sin-voz`, `--salida carpeta`. En un portátil tarda unas 2 veces la duración del video en 1080p.

Revisa la vista previa y corrige posiciones, tamaños, encimados y sincronías antes del render final. Los avisos `AVISO escena N: no encontré la palabra …` significan que un `en` no coincide con la narración.

Salida en `videos/<titulo>/`: `video.mp4`, `portada_1..3.png`, `subtitulos.srt`, `guion.json`. La última línea es `RESULTADO {...}`.

## 6. Entregar

Entrega el video y una portada. El audio sale normalizado a −14 LUFS, listo para redes. Di en una línea qué voz se usó y ofrece un ajuste concreto (otra escena, más zoom, acortar).

## Problemas comunes

- **Faltan dependencias** → `python scripts/instalar.py`.
- **Voz `silencio` o robótica** → no se descargó Kokoro; reintenta `instalar.py` con internet (necesita acceso a github.com).
- **Partículas que no salen del lugar correcto** → `dx`/`dy` son relativos al centro del objeto (ver `referencias/guion.md`).
- **Render lento** → usa `--calidad rapida` para pruebas y baja `densidad` en los efectos.
