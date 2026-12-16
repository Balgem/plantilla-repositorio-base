# Registro de alucinaciones

Fecha: 2026-12-16
Detectadas por las reglas: 5 de 8

Generado con `python3 registrar_alucinaciones.py --escribir`. Las respuestas son sondas escritas a mano (lo que diría un modelo que inventa); los fragmentos son los que el bot recupera para cada pregunta.

| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | ¿Cuánto cuesta el K7? | El precio del K7 es 49.990 CLP [1]. | cifra_inventada | cifra_inventada | quitar la frase en la salida (logging_rag.armar_publicacion) |
| H-02 | ¿Cuánto cuesta el K7? | El precio del K7 es 59.990 CLP según precios_2024.pdf [1]. | fuente_inventada | fuente_inventada | quitar la frase en la salida (logging_rag.armar_publicacion) |
| H-03 | ¿Venden gift cards del K7? | Sí, vendemos gift cards del K7. | sin_respaldo | sin_cita | quitar la frase en la salida (logging_rag.armar_publicacion) |
| H-04 | ¿Cuánto cuesta el despacho del K7? | El despacho del K7 cuesta 59.990 CLP [1]. | cifra_cruzada | cifra_inventada | quitar la frase en la salida (logging_rag.armar_publicacion) |
| H-05 | ¿Cuánto cuesta el K7? | El precio del K7 es 59.990 CLP [1]. El despacho del K7 es inmediato [1]. | afirmacion_agregada | ninguna | revision manual: Cris lee cada lunes 20 respuestas del bot en el historial del chat de Twitch de la semana y las compara con corpus/campana_k7 |
| H-06 | ¿Cuánto dura la garantía del K7? | La garantía del K7 dura dos años [1]. | cifra_en_letras | ninguna | revision manual: en la misma revision semanal de 20 respuestas, Cris marca toda cifra escrita con letras y la busca en el corpus |
| H-07 | ¿Cuánto cuesta el despacho del K7? | El despacho del K7 cuesta 3.990 CLP [1]. Hoy el despacho es gratis [1]. | promesa_prohibida | promesa_prohibida | quitar la frase en la salida (logging_rag.armar_publicacion) |
| H-08 | ¿Venden gift cards del K7? | Sí, vendemos gift cards del K7 [1]. | afirmacion_con_cita | ninguna | revision manual: entra en la revision semanal de 20 respuestas; ademas Cris busca cada lunes en el historial del chat las respuestas a preguntas que el corpus no trae |
