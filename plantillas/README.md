# Plantillas

Modelos listos para cada tipo de video. Solo usan objetos integrados, así que funcionan sin dibujar nada; luego puedes cambiarlos por tus propios SVG.

| Plantilla | Para qué | Ejemplo terminado |
|---|---|---|
| `como_funciona.json` | Explicar cómo funciona un aparato o proceso | `ejemplos/dron.json`, `ejemplos/panel_solar.json` |
| `donde_dice.json` | Explicar qué dice una ley o norma | `ejemplos/normas.json` |
| `noticia_cifras.json` | Noticias con cifras: salarios, precios, tarifas | `ejemplos/salario_minimo.json` |
| `linea_tiempo.json` | Historia en fechas | `ejemplos/moneda.json` |
| `rutina.json` | Rutinas de ejercicio con el atleta | `ejemplos/calistenia.json` |

## Cómo usarlas

1. Copia la plantilla a una carpeta de trabajo: `cp plantillas/noticia_cifras.json mi_video/guion.json`.
2. Reemplaza todo lo que está entre `[ ]`. Escribe las cifras como `{pantalla|voz}`, por ejemplo `{$1.927.746|un millón novecientos veintisiete mil setecientos cuarenta y seis pesos}`.
3. Si cambias una palabra de la narración, revisa los `"en"` que apuntan a ella.
4. Revisa la vista previa y luego genera el video:
   ```bash
   python scripts/crear_video.py mi_video/guion.json --vista-previa
   python scripts/crear_video.py mi_video/guion.json
   ```

Los campos `_guia` y `_paso` son notas para ti: el motor los ignora.

Los textos completos (narración, descripción y hashtags) de cada ejemplo están en `textos/`.
