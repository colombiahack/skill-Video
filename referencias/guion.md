# Formato del guion

Un guion es un JSON con opciones generales y una lista de `escenas`. Las rutas de los SVG son relativas a la carpeta del guion. El ejemplo completo está en `ejemplos/dron.json`.

```json
{
  "titulo": "Así *fumiga* un dron",
  "formato": "9:16",
  "fondo": "campo",
  "primer_plano": "cultivo",
  "voz": "em_alex",
  "velocidad": 1.05,
  "musica": "suave",
  "subtitulos": {"y": 0.15, "tamano": 1.0},
  "escenas": [ ... ]
}
```

| Campo | Valores | Por defecto |
|---|---|---|
| `titulo` | Texto de portadas y nombre de la carpeta. `*palabra*` sale en amarillo. | — |
| `formato` | `9:16`, `4:5`, `1:1`, `16:9` | `9:16` |
| `fondo` | Con profundidad: `campo`, `cielo`, `estudio`, `ciudad`, `oceano`, `noche`, `interior`. Ilustrados nítidos: `escritorio` (mesa de madera vista desde arriba), `carretera` (vía de noche), `barrio` (calle con edificios de colores), `escenario` (cortina azul con foco, para anuncios oficiales). O un objeto (ver abajo) | `estudio` |
| `vineta` | 0–1. Oscurece bordes y la franja de subtítulos, como luz de lámpara (0.6 va bien con `escritorio`). También por escena | 0 |
| `descripcion`, `hashtags` | Texto del post y lista de hashtags. Se guardan en `publicacion.txt` | — |
| `primer_plano` | Follaje delante de los objetos, con paralaje: `cultivo`, `pasto`, `hojas`, o `null` | ninguno |
| `voz` | Voz humana Kokoro: `em_alex` (hombre, cálida), `ef_dora` (mujer), `em_santa` (hombre, grave). De respaldo, Piper: `es_MX-claude-high`, `es_AR-daniela-high`, `es_ES-davefx-medium` | `em_alex` |
| `velocidad` | 0.6 a 1.6 | 1.05 |
| `musica` | `suave`, `animada`, `electronica`, `false` | `suave` |
| `subtitulos` | `false` para quitarlos, o `{"y": 0.15, "tamano": 1.0, "estilo": "brillo"}`. `estilo`: `brillo` (la palabra actual se enciende) o `caja` (recuadro azul de selección alrededor de la palabra actual) | arriba, `brillo` |

**Fondo como objeto:** `{"tipo": "estudio", "color": "#5fb36a", "desenfoque": 1.0}`. `color` tiñe `estudio`, `cielo`, `oceano`, `noche`, `interior` y `ciudad`. `desenfoque` va de 0 a 2. Para un fondo propio usa `{"svg": "fondos/taller.svg"}`; dibújalo con viewBox del tamaño del video, ya que se estira para cubrir el margen del zoom.

Cada escena puede cambiar `fondo` y `primer_plano`. Usa `"primer_plano": null` para quitarlo en una escena.

## Escena

```json
{
  "narracion": "Un tractor gasta unos {200|doscientos} litros.",
  "fondo": "campo",
  "camara": {"zoom": [1.0, 1.06], "foco": [0.5, 0.5]},
  "objetos": [ ... ],
  "efectos": [ ... ],
  "cifras": [ ... ],
  "transicion": {"tipo": "zoom", "hacia": "dron"}
}
```

- **`narracion`** (obligatoria): lo que dice la voz. La escena dura lo que dura la narración, más una pausa (`"pausa": 0.35`) y un mínimo (`"duracion_min": 1.6`).
- **`{pantalla|voz}`**: `{200|doscientos}`, `{3,5 km|tres kilómetros y medio}`, `{CO₂|ce o dos}`. Úsalo con todas las cifras.
- **`camara`**: `zoom` es `[inicio, fin]` (1 = normal; usa entre 0.95 y 1.25). `foco` es el punto al que mira, `[x, y]` o `[[x0, y0], [x1, y1]]` para desplazarse. Para continuidad con una escena que termina en `corte`, empieza con el zoom con que acabó la anterior.
- **`transicion`** (hacia la escena siguiente):
  - `zoom` (por defecto): entra con desenfoque hacia `"hacia": "id_objeto"` o `"foco": [x, y]`, y la escena siguiente llega desde lejos. Es la firma del estilo.
  - `corte`: cambio instantáneo. Úsalo cuando dos escenas comparten fondo y posición, así parece la misma toma con algo nuevo.
  - `fundido`: mezcla suave.
  - `barrido`: paneo lateral rápido con desenfoque de movimiento.

### Coordenadas

`x`, `y` van de 0 a 1 sobre el ancho y el alto del video (0,0 arriba a la izquierda). `ancho` es la fracción del ancho del video; el alto sale de la proporción del SVG. En 9:16, un objeto de `"ancho": 0.8` con viewBox 900×520 mide 0.8 × 0.578 × 1080 = 500 px de alto, unas 0.26 del alto del video.

Zonas en 9:16: los subtítulos ocupan y 0,10–0,20; el centro útil va de y 0,25 a 0,85. Las plataformas tapan el borde inferior (y > 0,88) y la derecha (x > 0,88).

## Objetos

```json
{"id": "dron", "svg": "dibujos/dron.svg", "x": 0.5, "y": 0.42, "ancho": 0.8,
 "entra": "bajar", "en": "dron", "dur": 0.8, "movimiento": "flotar",
 "anima": [{"en": "tractor", "y": 0.34, "escala": 0.8, "dur": 0.8}],
 "sale_en": "cierre", "sale": "fundido", "z": 10, "sombra": false, "desenfoque": 0,
 "rotacion": 0, "voltear": false, "opacidad": 1}
```

| Campo | Qué hace |
|---|---|
| `svg` | Archivo `.svg` o código `<svg …>` en línea |
| `id` | Nombre para que efectos y transiciones lo sigan |
| `en` | Cuándo aparece: una palabra de la narración (`"tractor"`, `"cada hoja"`, `"agua#2"` = segunda vez), una palabra con retraso (`"monedas+0.4"`, para entradas en cascada) o segundos (`1.2`) |
| `entra` | `pop`, `bajar`, `subir`, `izquierda`, `derecha`, `fundido`, `crecer`, `ninguna` (ya estaba: continuidad tras un `corte`) |
| `dur` | Duración de la entrada (0.55 s) |
| `movimiento` | Movimiento continuo: `flotar`, `vibrar` (motor), `balancear`, `girar`, `latir`, `ninguno` |
| `anima` | Fotogramas clave. Cada uno cambia `x`, `y`, `rotacion` (grados, + = horario), `escala` u `opacidad` a partir de `en` durante `dur` |
| `sale_en` / `sale` | Desaparece en esa palabra: `fundido`, `pop`, `bajar`, `subir`, `izquierda`, `derecha` |
| `z` | Orden de capas: objetos 10+, efectos 50+, primer plano 90, cifras 95. Con `z` > 90 el objeto queda delante del follaje |
| `sombra` | Sombra suave en el piso, bajo el objeto |
| `desenfoque` | Píxeles de desenfoque, para dar profundidad a objetos lejanos o muy cercanos |

**Tanque integrado** (recipiente de vidrio que se llena):
```json
{"id": "tanque", "tipo": "tanque", "x": 0.5, "y": 0.6, "ancho": 0.6, "proporcion": 0.78,
 "color": "#3cb371", "nivel": [0.1, 0.6], "llenar_en": "agua", "dur_llenado": 2.0}
```

## Objetos integrados (sin dibujar)

Se crean desde parámetros. Aceptan todos los campos de un objeto (`x`, `y`, `ancho`, `en`, `entra`, `anima`, `sombra`…).

**Documento** (hoja con texto y resaltador sincronizado con la voz):
```json
{"id": "hoja", "tipo": "documento", "x": 0.5, "y": 0.58, "ancho": 0.86,
 "encabezado": "Constitución Política de Colombia", "titulo": "Artículo 24", "subtitulo": "Libre circulación.",
 "texto": "Todo colombiano, con las limitaciones que establezca la ley, tiene derecho a **circular libremente** …",
 "resaltes": [{"frase": "circular libremente", "en": "circular", "dur": 1.0, "color": "amarillo"}]}
```
- `texto`: `**negrita**` y `\n` para separar párrafos. El alto de la hoja se ajusta al texto; fíjalo con `proporcion` (alto/ancho) y cambia la letra con `tamano_letra`.
- `resaltes`: el marcador barre la `frase` (copiada tal cual del texto) desde la palabra `en` durante `dur`. Colores: `amarillo`, `rojo`, `verde`, `azul`, `naranja` o hex. Para que un resalte ya esté puesto en la escena siguiente (tras un `corte`), usa `"en": 0, "dur": 0.01`.
- Opcionales: `papel`, `tinta`, `color_encabezado`.
- **Cita textos reales.** Copia el artículo o la norma literal desde una fuente oficial; no lo resumas dentro de la hoja.

**Sello** (cae y golpea la página):
```json
{"tipo": "sello", "texto": "54-2021", "color": "#e53935", "x": 0.68, "y": 0.78, "ancho": 0.42, "en": "resolución"}
```
Entra con `sello` y suena un golpe; trae `rotacion` de −10 por defecto.

**Libro** (portada con título en dorado):
```json
{"tipo": "libro", "titulo": "Constitución Política de Colombia", "etiqueta": "Ley 769", "pie": "1991",
 "color": "#2347a0", "color_texto": "#f7d774", "x": 0.32, "y": 0.56, "ancho": 0.42, "rotacion": -5}
```

**Calendario**: `{"tipo": "calendario", "mes": "Octubre", "valor": "2025", "color": "#e53935"}`

**Moneda**: `{"tipo": "moneda", "texto": "8 R", "subtexto": "", "metal": "plata", "irregular": true}`
- `metal`: `plata`, `oro`, `cobre` o `niquel`. `centro`: otro metal para el centro, como las bimetálicas.
- `irregular`: borde recortado a mano, como las macuquinas coloniales.

**Fruta**: `{"tipo": "fruta", "fruta": "guayaba"}`. Frutas disponibles: `naranja`, `mandarina`, `limon`, `toronja`, `kiwi`, `guayaba` (partidas por la mitad), `papaya`, `fresa`, `pina` y `mango`. Cualquier otro nombre da una fruta redonda del `color` que indiques.

**Comparativo de barras**: genera un SVG por barra con largo proporcional al valor (ver `ejemplos/vitamina_c/barra_*.svg` horizontales y `ejemplos/ataques_drones/barra_*.svg` verticales). Cada barra entra con `izquierda` o `subir` y lleva una `cifra` al final con su valor. Usa una sola fuente para todos los valores.

**Billete** (diseño genérico, sin copiar billetes reales): `{"tipo": "billete", "valor": "50.000", "color": "#8e44ad", "texto": "PESOS", "antiguo": false}`
- `antiguo: true` lo vuelve sepia con marco punteado. Para un abanico, repite billetes con `rotacion` creciente y `en` escalonado.

**Persona** (personaje sencillo tipo muñeco):
```json
{"tipo": "persona", "ropa": "#22345e", "pantalon": "#1a2747", "piel": "#b97a4a", "cabello": "#1d1611",
 "chaleco": "#c6f432", "texto_chaleco": "TRÁNSITO", "gorra": "#1f2f5c", "brazo": "extendido",
 "falda": "#2c4f9e", "pelo_largo": true, "voltear": true}
```
- `brazo`: `abajo`, `extendido` (entrega algo) o `arriba` (saluda o levanta la mano). `voltear` la refleja para que mire al otro lado.
- `chaleco` y `gorra` sirven para agentes, médicos o trabajadores. Varía `piel`, `ropa` y `cabello` para mostrar gente diversa.
- Un `ancho` de 0.26–0.3 da una persona de cuerpo entero en 9:16. Con `brazo: extendido`, el `ancho` debe crecer ×1.36 para conservar la escala. La mano queda en x ≈ 0.92 del SVG (o 0.08 volteado) y y ≈ 0.37.

**Atleta** (persona articulada que hace ejercicios en bucle):
```json
{"id": "atleta", "tipo": "atleta", "ejercicio": "sentadilla", "ritmo": 0.4, "x": 0.5, "y": 0.58, "ancho": 0.52,
 "ropa": "#e5533d", "pantalon": "#24314f", "piel": "#b97a4a", "cabello": "#1d1611", "tenis": "#f4f4f4",
 "banda": "#ffd54a", "numero": "7", "pantalon_largo": false, "sombra": true,
 "cambios": [{"en": "conmigo", "ejercicio": "saludo"}]}
```
- `ejercicio`: `cuello`, `hombros`, `circulos_brazos`, `torsion`, `inclinacion`, `marcha`, `sentadilla`, `tijeras`, `estirar`, `tocar_pies`, `trote`, `saludo` o `quieto`.
- `ritmo`: ciclos por segundo; cada ejercicio trae uno natural. `cambios`: pasa a otro ejercicio desde la palabra `en`.
- El dibujo mide 400×700, con los pies al 95 % del alto. Con `"ancho": 0.52` en 9:16 ocupa media pantalla. Ponle una colchoneta debajo con `z` menor.
- Para una rutina: una escena por ejercicio, el mismo atleta con `"entra": "ninguna"`, transición `corte` y una `cifra` con el número y el nombre (`"valor": "3", "unidad": "Círculos de brazos", "contar": false`).

## Efectos (partículas)

```json
{"tipo": "rociado", "objeto": "dron", "dx": -0.11, "dy": 0.09, "ancho": 0.15, "alto": 0.28,
 "en": "fumigar", "hasta": "litros", "densidad": 1.0, "color": "#ffffff", "z": 50}
```

| `tipo` | Para qué |
|---|---|
| `rociado` | Niebla fina que cae y se abre en cono (fumigar, regar, rociar) |
| `gotas` | Gotas que caen con gravedad |
| `chorro` | Líquido que va de (`x`, `y`) a (`x2`, `y2`); usa `grosor` (0.02) |
| `burbujas` | Suben dentro de un área (centro `x`, `y`; tamaño `ancho` × `alto`) |
| `humo` | Bocanadas que suben y crecen |
| `chispas` / `confeti` | Estallido desde un punto (energía, celebrar) |
| `brillos` | Destellos que titilan alrededor (algo nuevo, limpio, mágico) |
| `lluvia` | Trazos de lluvia que caen en un rectángulo (centro `x`, `y`; tamaño `ancho` × `alto`). Con `"objeto": "nube"` llueve desde la nube que se mueve; con `z` > 90 cae delante de todo |

- **Seguir un objeto:** `"objeto": "id"` más `dx`, `dy` (fracciones del ancho y alto del video, desde el centro del objeto). El desplazamiento gira y escala con el objeto. Para ubicar un punto del SVG: `dx = (px / ancho_viewbox − 0.5) × ancho_objeto` y `dy = (py / alto_viewbox − 0.5) × alto_objeto × W / H`. Ejemplo: boquilla del dron en (325, 448) de 900×520 con `ancho` 0.8 → dx = −0.11, dy = 0.094.
- `en` / `hasta`: palabra o segundos.

## Cifras

```json
{"valor": "200", "unidad": "litros", "x": 0.5, "y": 0.6, "en": "doscientos",
 "color": "#ff7a5c", "tamano": 1.0, "contar": true, "hasta": "tractor"}
```

Una etiqueta oscura y redondeada que cuenta desde 0 hasta `valor` ("1.500", "3,5", "40%", "x10"). Usa `color` para contrastar: blanco para lo bueno y coral (`#ff7a5c`) para lo malo. Pon `en` en la palabra que dice la cifra.

## Estructura: explicador de normas y trámites (25–35 s)

El estilo de "¿dónde dice eso?", con `fondo: escritorio`, `vineta: 0.6` y `subtitulos.estilo: caja`:

1. **Pregunta gancho** con el mito o la duda: libros de las normas que entran sobre el escritorio.
2. **La fuente:** `zoom` hacia el libro, que se abre en un `documento` con el artículo literal; se resalta la frase clave mientras la voz la lee.
3. **El dato duro:** `corte`, un segundo resalte (rojo si es una condición o excepción) y un `sello` con el número de la norma.
4. **En la vida real:** `zoom` o `barrido` a una escena con `persona`s (`carretera`, `barrio`, `escenario`) que muestra el caso.
5. **"Ojo:"** la aclaración o el error común.
6. **Cierre para compartir:** "Compártelo con quien siempre pregunta…". Escribe también `descripcion` y `hashtags`.

Verifica cada norma con una búsqueda en fuentes oficiales: número, fecha y texto exacto. Si la norma es de otro país, nómbralo.

## Estructura: línea de tiempo histórica (40–55 s)

1. **Gancho:** el objeto del pasado contra el de hoy.
2. **Una escena por hito,** con el año como `cifra` (`"contar": false`) arriba y el objeto de la época. Usa `corte` entre hitos de la misma toma y `zoom` o `barrido` al cambiar de época.
3. **La causa del cambio** (crisis, ley, invento), con un `sello` o un `documento`.
4. **El presente,** con objetos en cascada (`"en": "palabra+0.2"`).
5. **Pregunta al público.**

Verifica cada fecha con fuentes oficiales. Si las fuentes no coinciden en el año exacto, di "hacia" o "en la década de".

## Estructura: rutina de ejercicios (40–55 s)

1. **Gancho:** cuánto dura y qué se gana ("4 minutos, sin equipo"), con el atleta saludando.
2. **Un ejercicio por escena** (6–8): número y nombre en una `cifra`, y una indicación corta de técnica en la narración.
3. **Cierre:** advertencia de salud breve ("si tienes una lesión, consulta antes a un profesional") y una invitación a repetir.

Usa `vineta` 0.4–0.5 sobre fondos claros para que los subtítulos se lean.

## Estructura que funciona (25–40 s)

1. **Gancho:** el objeto entra y aparece la cifra sorprendente.
2. **Contraste:** `corte` a la misma toma y entra el rival con su cifra.
3. **Zoom al interior:** `zoom` hacia la pieza clave y se muestra cómo funciona por dentro (tanque, motor, circuito).
4. **El proceso:** 1–2 escenas con la acción (verter, mezclar, girar), con `corte` entre ellas para mantener la toma.
5. **El detalle:** `zoom` a un primer plano (boquilla, chip, raíz) con partículas.
6. **Cierre:** `zoom` de vuelta a la escena amplia, con usos y una pregunta al público.
