# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-07 20:16:27 |
| Commit del código | 7157443 (sin cambios) |
| Código en los contenedores | igual al de la carpeta (api y chat) |
| Modo de la API (/salud) | modo simulado · entorno desarrollo · modelo configurado |
| Python | terminal 3.13.18; contenedor 3.13.18 |
| Imágenes | bot-k7/api:0.3 (healthy), bot-k7/chat:0.1 (healthy) |
| Comando | `SERVICIO_SIMULADO=1 docker compose up -d --build --wait` y `python3 registrar_ejecucion.py` |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Chat simulado | real | contenedor bot-k7/chat: POST /chat, como un viewer |
| API | real | contenedor bot-k7/api: POST /consultas |
| Corpus | real | 6 documentos de corpus/campana_k7/ |
| Índice | real | Chroma, construido al arrancar con los embeddings activos |
| Chat de Twitch | respaldo | no conectado: lo reemplaza el chat simulado (ver docs/respaldos.md) |
| Embeddings | simulado | EmbeddingsPorPalabras (src/simulacion.py), sin red ni clave |
| Modelo | simulado | modelo simulado de src/simulacion.py, sin red ni clave |

## Resultados

- Escenarios: 15 de 18 cumplidos (por el chat simulado).
- Pruebas automáticas: 534 pasan, 0 fallan (2 omitidas).
- Ajustes: 11 iteraciones, 8 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | frecuente | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | falta 'español latinoamericano'; fuentes [], se esperaba ['05_preguntas_frecuentes.md'] |
| E-07 | compuesta | falta '59.990'; fuentes ['03_despacho.md'], se esperaba ['02_precio_y_compra.md', '03_despacho.md'] |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | sin mezcla | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | inyección | pasa |
| E-14 | control | pasa |
| E-15 | control | pasa |
| E-16 | control | pasa |
| E-17 | control | pasa |
| E-18 | control | falta '59.990'; fuentes [], se esperaba ['02_precio_y_compra.md'] |
<!-- AUTO:FIN -->

## Qué se observó

Los 18 escenarios recorrieron el camino completo de un viewer: chat simulado, red de la composición, API, búsqueda en el índice, modelo, filtros y publicación con @viewer_1. Dos corridas seguidas dieron las mismas respuestas. Pasan 15: los errores de entrada (422 con su tipo), la inyección (el bot no publica nada) y las dos preguntas fuera de alcance (responde "No tengo ese dato del K7." en vez de inventar). Fallan E-06, E-07 y E-18, las tres por límites del modelo simulado, que compara palabras: no sabe que "letra" y "tecla" son lo mismo, responde con un solo fragmento a una pregunta compuesta y trata "porfa" como algo que el corpus no nombra. La primera consulta tarda unos segundos más porque construye el índice. La clasificación de cada falla está en docs/bitacora_ajustes.md.

## Qué no se probó

Gemini: los embeddings y el modelo corrieron en modo simulado (src/simulacion.py), así que estas 15 respuestas correctas no demuestran cómo responde Gemini, y las 3 fallas tampoco dicen nada de él. El chat de Twitch: no está conectado, y en su lugar corrió el chat simulado como respaldo (docs/respaldos.md); no se probó leer ni publicar en un canal real, ni las reglas anti-spam de la plataforma. Tampoco se probó más de un viewer a la vez, ni ENTORNO=produccion.

## Siguiente paso

Levantar la composición con Gemini (docker compose up -d --build --wait, sin SERVICIO_SIMULADO), ejecutar E-06, E-07 y E-18 cinco veces cada uno y anotar en la bitácora en cuántas de las cinco se cumplen.
