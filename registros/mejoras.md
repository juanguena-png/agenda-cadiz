# Mejoras aplicadas

Historial de mejoras basadas en métricas (fecha · mejora · motivo). Lo escribe `metricas.py --mejora`.

## 2026-10-25 · Métricas Facebook sin métrica inválida

page_impressions_unique daba error 100 en cada recogida; se retira para que las métricas de FB se guarden sin errores

## 2026-10-29 · Auditoría semanal (jueves)

Categorías de la semana (25-29 oct): otros 7, exposición 4, música 4, infantil 1, fiesta 1, deporte 1; sin teatro, humor ni flamenco. Recintos más repetidos: Fundación Cajasol, Ateneo, Palacio de Congresos. Propuesta: reforzar peñas flamencas, teatro de pequeño formato (Ancha 16, El Bidón) y agenda infantil. Búsquedas de descubrimiento sin rendimiento: no hay `descubiertos_web` registrado, no se puede medir todavía.

## 2026-11-02 · Propuesta (no aplicada): favorecer la variante B de primera frase

A/B con 5 muestras por variante: alcance medio A 41,0 y B 90,2 (B incluye el carrusel de Tosantos, 244). Los días de A y B tuvieron contenido distinto, así que no se puede atribuir la diferencia a la frase. Se mantiene la alternancia hasta 8-10 muestras por variante; si B sigue por encima sin el valor atípico, pasar a 2 de cada 3 días en B.

## 2026-11-07 · Publicación robusta del carrusel (tope de etiquetas)

Instagram invalida el carrusel si suma más de ~28 etiquetas entre diapositivas (devuelve id 0): publicar.py recorta a 25 (portada primero) y reintenta recreando las diapositivas sin colaboradores/ubicación si Meta lo rechaza. Incidente del 7 nov: carrusel y stories salieron ~30 min tarde.

## 2026-11-12 · Auditoría semanal (jueves)

Semana 6-12 nov: 27 planes (6, 6, 3, 3, 3, 2, 4 por día). Categorías: otros 12, música 8, exposición 3, teatro 1, infantil 1, deporte 1, fiesta 1; sin humor, cine ni gastronomía. Recintos: Fundación Unicaja y Cajasol (4 cada uno), Casa de Iberoamérica y Ateneo (3). Los carruseles de entre semana (2-4 planes) alcanzan 15-30 frente a 100-180 los fines de semana. Propuesta: reforzar fuentes de teatro/humor, infantil y gastronomía, y buscar planes de entre semana (talleres puntuales, presentaciones, charlas) para subir la media de planes diarios.

## 2026-11-16 · Vigilante de publicación

El proceso de espera de las 9:00 murió sin avisar el 16-nov y la publicación salió a las 10:15; vigilar_publicacion.py relanza publicar.py si muere o no completa

## 2026-11-16 · Primera frase fijada en la variante B (dato directo)

Tras 12 muestras por lado, B logra 74,3 de alcance medio y 1,08 seguidores nuevos por post frente a 47,2 y 0,33 de A. crecimiento.py fija la variante al superar 10 muestras y un 15 % de mejora.

## 2026-11-17 · Control de cuota de la API de Meta

Evita el error #4 (17/11): publicar con prioridad, lecturas de organizadores con caché 4 h y parada al 50 % de X-App-Usage

## 2026-11-18 · Comparativa de cobertura

`organizadores.py --comparar 2026-11-18`: nosotros 8 eventos frente a las 20 diapositivas de @gaditanisimamente (5 líneas suyas sin cubrir, entre ellas un plan «con aforo muy limitado» sin detallar en el texto). @agendadecadiz publicó una crónica del IV Foro Mujeres Líderes en Economía Azul (evento ya celebrado, sin plan futuro). @agendacadiz da «Invalid user id» (cuenta sin acceso por API). Pista: con el criterio 22 (≥ 12 planes temporales) y la inclusión de exposiciones temporales y eventos de varios días, la brecha de cobertura debería cerrarse en los próximos días.

## 2026-11-19 · Vigilante: comprobar stories

El vigilante daba por completa la publicación mirando solo el carrusel: el 19-nov dos stories de IG fallaron (9007) y se reintentaron a mano; ahora exige que todas las publicaciones estén en estado publicado

## 2026-11-19 · Auditoría semanal (jueves)

Semana 13-19 nov: 42 planes (7, 7, 3, 3, 5, 8, 9 por día; mejora desde que entran exposiciones temporales y eventos de varios días). Categorías: música 21, otros 13, exposición 7, teatro 1; sin humor, cine, infantil ni gastronomía en toda la semana. Recintos más repetidos: Fundación Unicaja y Cajasol, Casa de Iberoamérica, Ateneo. Cobertura: @gaditanisimamente 14 diapositivas frente a nuestros 9 eventos. Propuesta: reforzar fuentes de teatro/humor, infantil (bibliotecas, Valle de Cuentos, Tía Norica) y gastronomía; revisar los candidatos de organizadores (candidatos_ig.json) cada día para cerrar la brecha. El reel del finde de hoy marca 13 de alcance a las 22:00, por debajo de los anteriores (80-160): reabrir mañana la cifra del día completo antes de sacar conclusiones.

## 2026-11-26 · Auditoría semanal (jueves)

Semana 20-26 nov: 64 planes (10, 10, 7, 8, 9, 8, 12 por día), casi el doble que la semana anterior gracias a exposiciones temporales y eventos de varios días. Categorías: exposición 24, otros 19, música 15, teatro 4, gastronomía 1, deporte 1; sin humor, cine ni infantil. Alcance y seguidores: más planes no se traduce en más alcance (el carrusel de hoy, con 12 planes, marca 13; seguidores estancados en 206 durante 3 días). Los mejores carruseles de la semana fueron los de viernes (97-115). Propuesta: antes de añadir más volumen, probar portadas y primeras frases que destaquen los 2-3 planes más fuertes del día (el caption ya lista todos), y revisar infantil y humor, que siguen sin cobertura. Los perfiles de etiquetas pendientes (131) crecen más rápido de lo que se resuelven: valorar con el titular si se limita el etiquetado a lugar + organizador.

## 2026-11-29 · Revisión semanal (domingo): alertas de alcance

Seguidores +4 en 7 días (+12 la semana del 15-22 nov, +15 la del 8-15). El mejor carrusel de la semana llega a 27-29 de alcance; antes de mediados de mes los carruseles de viernes y fin de semana pasaban de 100-240. El reel del finde ronda 36-43 (antes 100-160). Cambios coincidentes (no demuestran causa): el 17 nov se añadieron diapositiva de cierre, paleta de color diaria, exposiciones y eventos de varios días (de 3-9 a 8-12 planes diarios) y la frase B quedó fijada; además, el 17/11 y el 26/11 hubo fallos de publicación (#4 y caption de 2.318 caracteres). Cobertura: 5 planes hoy frente a 20 diapositivas de @gaditanisimamente. Aliado nuevo: @santorini_playa (3 menciones). Propuesta, sin aplicar por falta de datos separables: comparar 1 semana con carruseles de ≤ 8 diapositivas y portada con los 3 planes principales frente a la actual; el titular decide si probar.

## 2026-11-30 · Fijados CTA A (guardar) y 5 hashtags

Con ≥ 11 muestras por lado, CTA A (guardar) logra 58,5 de alcance y 0,58 seguidores nuevos por post frente a 36,2 y 0,17 de B (compartir); 5 hashtags traen 0,64 seguidores nuevos frente a 0,15 de 8 hashtags, con alcance similar. crecimiento.py los fija al superar 10 muestras y un 15 % de mejora.

## 2026-12-03 · Auditoría semanal (jueves)

Semana 27 nov-3 dic: 63 planes (9, 12, 5, 8, 8, 11, 10 por día). Categorías: exposición 30, otros 19, música 7, infantil 2, teatro 2, fiesta, gastronomía y deporte 1 cada una; sin humor ni cine. La oferta de música cae de 21 (semana anterior) a 7 y las exposiciones pasan a casi la mitad del total, por lo que el carrusel se llena de exposiciones continuas. Alcance: 19-26 por carrusel de diario, reel del finde 22. Seguidores +4 en la semana (206 → 210). Cobertura: 10 planes frente a 16 diapositivas de @gaditanisimamente. Propuesta: revisar `candidatos_ig.json` y salas de conciertos (Falla, Central Lechera, Sala Pay Pay, Palacio de Congresos) para recuperar música; planificar un test de portadas centradas en los 3 planes principales del día (propuesta del 29/11, pendiente de decisión del titular). Etiquetas pendientes: 169, ya imposibles de resolver a mano a este ritmo.

## 2026-12-04 · Fuente caída: Teatro Pemán

`laciudad.cadiz.es/programacion-teatro-peman.asp` falla con SSLError (verificación de certificado) en cada recogida desde el 1 de diciembre; el resto de laciudad.cadiz.es (Falla, Tía Norica, agenda) responde. No se desactiva la verificación TLS. Hasta que se arregle, la programación del Teatro Pemán se lee con WebFetch/WebSearch. Sin correo (criterio del titular: pocos avisos).

## 2026-12-06 · Revisión semanal (domingo)

Seguidores +6 en 7 días (208 → 214; 4 la semana anterior). Mejores carruseles: 30, 24 y 23 de alcance con +1 seguidor cada uno; peores: 18-22. Alcance medio 49 (carrusel) y 81 (vídeo). Aliado: @santorini_playa nos etiqueta ya 10 veces en reels publicados todos los días a las 8:00 (cuenta de empresa con 3.706 seguidores); parece promoción periódica automatizada de una cuenta no relacionada con la agenda: no se actúa, solo se vigila. Cobertura: 8 planes frente a 20 diapositivas de @gaditanisimamente (4 líneas suyas sin cubrir). Fuentes caídas: Teatro Pemán (SSL), En buena edad y UCA eventos. Etiquetas pendientes: 183.

## 2026-12-07 · Seguimiento de los experimentos fijados

Con más muestras la ventaja de alcance de las variantes fijadas se ha esfumado: frase B 47,3 frente a A 49,3 (B sigue mejor en seguidores nuevos: 0,64 frente a 0,33); CTA A 44,6 frente a B 36,8 (0,5 frente a 0,17 seguidores); 5 hashtags 35,9 frente a 8 hashtags 50,1 de alcance (pero 0,53 frente a 0,15 seguidores). Como los seguidores nuevos pesan más, se mantienen las tres variantes; revisar el 21/12 si 8 hashtags sigue ganando en alcance sin perder seguidores. Seguidores estancados en 214 desde el 5/12; carrusel del festivo 7/12: 17 de alcance. Cobertura: 11 planes frente a 14 diapositivas de @gaditanisimamente.

## 2026-12-10 · Auditoría semanal (jueves)

Semana 4-10 dic: 87 planes (15, 10, 8, 11, 10, 14, 19 por día): el mayor volumen hasta ahora. Categorías: exposición 26, otros 22, fiesta 14 (Navidad), infantil 12, música 12, teatro 1; sin humor, cine ni gastronomía. Infantil sube de 2 a 12 y fiesta de 1 a 14 con la programación navideña; música baja (21 → 12 → 7 → 12). Alcance: 15-30 por carrusel de diario, reel del finde 25; seguidores 210 → 215 en la semana (+5). Cobertura: hoy 19 planes frente a 20 diapositivas de @gaditanisimamente (4 líneas suyas sin cubrir): primera vez que casi igualamos. Más volumen no ha subido el alcance por carrusel. Etiquetas pendientes: 214. Fuentes caídas: Teatro Pemán (SSL), En buena edad, UCA eventos.

## 2026-12-13 · Revisión semanal (domingo)

Seguidores +4 en 7 días (213 → 217); alcance de los mejores carruseles 22-30 (reel del finde 32). Alcance medio 45 (carrusel) y 74 (vídeo), en descenso suave desde noviembre. El volumen de planes (13-19 al día) no ha movido el alcance. Aliado @santorini_playa: 12 menciones. Etiquetas pendientes estables en 223. Hoy la comparativa con @gaditanisimamente no devolvió datos (posible pausa por cuota o publicación aún sin salir). Sin cambios aplicados; propuestas pendientes de decisión del titular: test de portadas con los 3 planes principales; limitar el etiquetado obligatorio a lugar + organizador.

## 2026-12-17 · Auditoría semanal (jueves)

Semana 11-17 dic: 113 planes (19, 15, 13, 13, 17, 18, 18 por día), máximo histórico. Categorías: exposición 38, otros 24, fiesta 24 (Navidad), infantil 13, música 9, teatro 3, deporte 2; sin humor, cine ni gastronomía. Alcance: 14-22 por carrusel, reel del finde 13 (el más bajo hasta ahora); seguidores 214 → 220 (+6 en la semana desde el 10/12: 215 → 220). El volumen (113 planes, el doble que en noviembre) no mejora el alcance. Etiquetas pendientes 251 (+28 en la semana). Recomendación para el titular: el trabajo de etiquetado y el tamaño de los carruseles no se traducen en crecimiento; valorar (1) limitar el etiquetado a lugar + organizador, (2) test de portadas con los 3 planes principales, (3) revisar el reel del finde (13 de alcance).

## 2026-12-24 · Auditoría semanal (jueves)

Semana 18-24 dic: 112 planes (21, 22, 13, 17, 16, 17, 6 por día; Nochebuena solo 6). Categorías: exposición 34, fiesta 26 (Navidad), infantil 26, otros 18, música 6, teatro 1, gastronomía 1; sin humor, cine ni deporte. La música sigue baja (6); infantil se duplica con la Navidad. Alcance: 13-24 por carrusel de diario, reel del finde 14, post de felicitación navideña 6; seguidores en torno a 222-223 (+1 esta semana). Alcance medio 14 días: 41 (carrusel) y 63 (vídeo). Cobertura: 16 planes frente a 19 diapositivas de @gaditanisimamente el 22/12 (las 2 líneas sin cubrir no eran planes). Etiquetas pendientes: 284 (+33). Sin cambios aplicados. Propuestas pendientes del titular: limitar el etiquetado a lugar + organizador; test de portadas con los 3 planes principales; revisar el reel del finde.

## 2026-12-27 · Revisión semanal (domingo)

Alcance medio 14 días: 41 (carrusel) y 64 (vídeo); mejores carruseles 22-26 de alcance (el del 22/12 con +1 seguidor), peores 15-17 (el post de felicitación navideña, 15). Seguidores en torno a 222-223: semana plana. Aliado @santorini_playa: 13 menciones, solo se vigila. Experimentos fijados (frase B, CTA A, 5 hashtags): con más muestras las ventajas de alcance se han reducido (frase B 40,6 vs A 49,3; 5 hashtags 31,1 vs 8 hashtags 50,2) pero B/5 siguen ganando en seguidores nuevos (0,51 vs 0,33; 0,39 vs 0,15), que es la métrica prioritaria; se mantienen. Sin cambios aplicados. Dejar de hacer: nada concluyente; los posts de felicitación puntuales no aportan alcance. Propuestas pendientes del titular: limitar el etiquetado a lugar + organizador, test de portadas con los 3 planes principales, revisar el reel del finde.

## 2026-12-29 · Incidencia: carrusel diario publicado dos veces en Instagram

El carrusel del 29/12 aparece duplicado en Instagram (08:00:51 y 08:00:54 UTC: `DhhmWocDvpY` y `DhhmW1yjRO4`, 14 de alcance cada uno); `estado.json` solo registra el segundo, así que dos ejecuciones de `publicar.py` coincidieron a las 9:00 (la idempotencia depende de `estado.json` y no hay bloqueo de fichero). No se borra nada por mi cuenta: queda para que el titular elimine el duplicado a mano. Propuesta: añadir un bloqueo exclusivo (fcntl) por fecha/tipo en `publicar.py` y revisar que no haya dos disparadores a las 9:00. Además, el token de Meta falló el 28/12 (error 190) y hoy vuelve a funcionar.

## 2026-12-31 · Auditoría semanal (jueves)

Semana 25-31 dic: 111 planes (3, 17, 20, 22, 24, 20, 5 por día; 25/12 y Nochevieja con poca oferta). Categorías: exposición 27, infantil 36 (Navidad), fiesta 23, otros 15, música 8, gastronomía 2; sin teatro, humor, cine ni deporte (el Cádiz CF no jugó en casa). La música sigue baja. Alcance: carruseles de diario 14-16; el reel «Este finde en Cádiz: Flamencos de la Tata, góspel…» (jueves 31) llega a **2.190 de alcance con 4 guardados y 3 compartidos**, 50 veces más que el reel anterior (14-20) y el mejor dato de la cuenta: conviene analizar qué lo distingue (portada, plan estrella flamenco/góspel, momento navideño) antes de decidir la propuesta de revisar el reel. Seguidores: 227 (+5 en la semana; Nochevieja +2). Carrusel duplicado del 29/12 aún sin retirar. Cobertura: 20-24 planes al día, por encima de las cuentas de referencia. Etiquetas pendientes: 294. Sin cambios aplicados.

## 2027-01-01 · Hallazgo: los formatos «selección» rinden 100 veces más que el carrusel diario

La agenda mensual «Enero en Cádiz: 7 planes que no te puedes perder» (carrusel de 7 destacados) alcanza **3.019 personas, 5 guardados, 3 compartidos y +23 seguidores**, y el reel del finde del 31/12 sube a 2.908 de alcance. En cambio los carruseles diarios de 17-24 planes se quedan en 14-32 (el de Año Nuevo, 57 con +1 seguidor). Hipótesis: contenido curado con pocos planes claros (y posible empujón del algoritmo por estreno de mes/Año Nuevo) rinde mucho más que la lista exhaustiva. Sin cambios aplicados (alterar el formato diario requiere el OK del titular; la cobertura total es objetivo de CLAUDE.md). Propuesta reforzada: test de una semana con portada «Top 3 del día» y carruseles de ≤8 diapositivas, y considerar un «Los 5 planes de la semana» (destacados) además del reel del finde. Seguidores: 227 → ver informe (+23 por la agenda mensual).
