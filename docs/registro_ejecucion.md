# Registro de ejecución

<!-- AUTO:INICIO -->
(la escribe python3 registrar_ejecucion.py)
<!-- AUTO:FIN -->

## Qué se observó

Los 18 escenarios recorrieron el camino completo de un viewer: chat simulado, red de la composición, API, búsqueda en el índice, modelo, filtros y publicación con @viewer_1. Dos corridas seguidas dieron las mismas respuestas. Pasan 15: los errores de entrada (422 con su tipo), la inyección (el bot no publica nada) y las dos preguntas fuera de alcance (responde "No tengo ese dato del K7." en vez de inventar). Fallan E-06, E-07 y E-18, las tres por límites del modelo simulado, que compara palabras: no sabe que "letra" y "tecla" son lo mismo, responde con un solo fragmento a una pregunta compuesta y trata "porfa" como algo que el corpus no nombra. La primera consulta tarda unos segundos más porque construye el índice. La clasificación de cada falla está en docs/bitacora_ajustes.md.

## Qué no se probó

Gemini: los embeddings y el modelo corrieron en modo simulado (src/simulacion.py), así que estas 15 respuestas correctas no demuestran cómo responde Gemini, y las 3 fallas tampoco dicen nada de él. El chat de Twitch: no está conectado, y en su lugar corrió el chat simulado como respaldo (docs/respaldos.md); no se probó leer ni publicar en un canal real, ni las reglas anti-spam de la plataforma. Tampoco se probó más de un viewer a la vez, ni ENTORNO=produccion.

## Siguiente paso

Levantar la composición con Gemini (docker compose up -d --build --wait, sin SERVICIO_SIMULADO), ejecutar E-06, E-07 y E-18 cinco veces cada uno y anotar en la bitácora en cuántas de las cinco se cumplen.
