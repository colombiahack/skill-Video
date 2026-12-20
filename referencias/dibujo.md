# Cómo dibujar los objetos (SVG en 3D suave)

El estilo es de **ilustración vectorial con volumen**: formas limpias y redondeadas, degradados que simulan luz, brillos blancos y sombras de contacto. No lleva contornos negros gruesos ni aspecto plano. Mira `ejemplos/dron/*.svg` antes de dibujar.

## Reglas de luz (siempre iguales)

- La luz viene de **arriba a la izquierda**.
- **Cilindros y botellas** (degradado horizontal de 3–4 paradas): oscuro en el borde izquierdo, claro a un 30–40 %, medio y muy oscuro en el borde derecho.
  ```xml
  <linearGradient id="b" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#1e7a35"/><stop offset="0.35" stop-color="#46c062"/>
    <stop offset="0.6" stop-color="#2fa04a"/><stop offset="1" stop-color="#145a26"/>
  </linearGradient>
  ```
- **Cajas y carrocerías** (degradado vertical): claro arriba y oscuro abajo.
- **Esferas, ruedas y botones**: `radialGradient` con `cx="0.4" cy="0.35"`.
- **Brillo especular**: una franja o pastilla blanca con `opacity` entre 0.2 y 0.75, en el lado iluminado. Es lo que más da el efecto 3D.
- **Vidrio**: degradado azul muy claro con `stop-opacity` entre 0.2 y 0.6, un borde gris de 4–6 px y una franja blanca vertical.
- **Movimiento rápido** (hélices, ruedas girando): elipse con degradado radial semitransparente y `feGaussianBlur stdDeviation="2–3"`.

## Paleta

Usa colores saturados pero no puros, en 3 tonos por material (claro, base y sombra):

| Material | Claro | Base | Sombra |
|---|---|---|---|
| Plástico oscuro / metal negro | `#5b636c` | `#30363d` | `#1a1e22` |
| Metal brillante | `#e3e8ec` | `#9aa4ac` | `#4a5258` |
| Verde | `#4cc25a` | `#2a9a3b` | `#1b6e2a` |
| Azul | `#3f7fe0` | `#2a63c0` | `#0f2a5c` |
| Amarillo | `#ffe680` | `#f2c21b` | `#b8890c` |
| Rojo / coral | `#ff8a73` | `#e5533d` | `#a3301f` |
| Blanco (tanques, etiquetas) | `#ffffff` | `#e3e8ec` | `#aab4bc` |
| Líquido verde | `#9ff0bd` | `#3cb371` | `#249152` |

## Estructura del archivo

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 520">
  <defs> degradados y filtros con id cortos </defs>
  <!-- 1. partes traseras (más oscuras, más pequeñas) -->
  <!-- 2. cuerpo principal -->
  <!-- 3. detalles: rejillas, luces, etiquetas -->
  <!-- 4. partes delanteras y brillos -->
</svg>
```

- **Sin `width` ni `height`**, solo `viewBox`. Ajusta el viewBox al dibujo, con 10–20 unidades de aire.
- **Ilustra de frente o de perfil** con perspectiva leve: las piezas de atrás un poco más arriba, más pequeñas y más oscuras.
- **Texto en etiquetas**: `font-family="Montserrat"` con `font-weight="800"`. Usa 1 palabra corta en mayúsculas y comprueba que cabe en la etiqueta. Las líneas de texto pequeño se representan con barras grises redondeadas.
- **Nada de imágenes externas** (`<image href>`), fuentes web ni CSS externo.
- **Separa en archivos lo que se mueve por separado**: si el frasco se inclina y el tapón no, son dos SVG. Si una pieza solo aparece en primer plano (la boquilla), dibújala aparte en grande.
- **Un objeto por archivo**, centrado. El punto de giro de `rotacion` es el centro del viewBox.
- **Haz los primeros planos más detallados**: un objeto que llenará la pantalla necesita más piezas (tornillos, ranuras, reflejos) que uno lejano.

## Lista de verificación (antes de renderizar)

1. Ejecuta `python scripts/ver_svg.py carpeta/*.svg` y abre `_svg.png`.
2. ¿Cada objeto tiene al menos 3 tonos y un brillo? Si se ve plano, agrega degradado y una franja blanca.
3. ¿Hay partes cortadas por el viewBox? Amplíalo.
4. ¿El texto cabe en su etiqueta?
5. ¿Se reconoce la silueta en miniatura? Si no, exagera la forma característica (ruedas grandes en el tractor, hélices anchas en el dron).
