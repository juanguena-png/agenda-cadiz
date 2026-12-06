# Diseños de Carnaval de Cádiz (archivo; NO activos en producción)

Decisión del titular (6/12/2026): no se descarta ninguna propuesta. Estos seis diseños de tarjeta (carrusel) y story quedan guardados como alternativas
hasta que el titular elija cuál usar y cómo (uno fijo, rotación por día o por modalidad).

| tema (`tema` en eventos.json) | estilo |
|---|---|
| `carnaval_confeti` | confeti y serpentinas, marco multicolor |
| `carnaval_gala` | gala del Falla: telón y oro |
| `carnaval_pinocho` | banderines de papel pinocho |
| `carnaval_falla` | arcos de herradura neomudéjares del Gran Teatro Falla |
| `carnaval_tablao` | tablao de madera + papel de copla + instrumentos de la modalidad (claro) |
| `carnaval_tablao_noche` | igual, versión oscura |

`carnaval_pinocho`, `carnaval_falla`, `carnaval_tablao` y `carnaval_tablao_noche` muestran la cinta por modalidad (Chirigota, Comparsa, Coro, Cuarteto, COAC, Pregón) con
`modCar()` en `comun.js`. Instrumentos: chirigota = 2 guitarras, caja, bombo y pito de caña; comparsa = 3 guitarras (caja y bombo sin confirmar en fuentes); coro = bandurrias, laúdes y guitarra (sin caja ni bombo); cuarteto = pitos de caña.

Catálogo visual: `catalogo/`. Plantillas: `plantilla/` (sustituyen a `comun.js`, `estilos.css`, `eventos.html`, `story.html` y `qa.js` de `/plantilla`; incluyen también el registro del tema navideño).
Para activar uno: copiar esos 5 archivos a `/plantilla`, añadir la detección por palabras clave en `agenda.aplicar_tema` y pasar el comprobador anti-recortes (`render.py` ya lo ejecuta).
