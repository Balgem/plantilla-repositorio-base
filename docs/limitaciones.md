# Limitaciones conocidas

Lo que el bot no hace, dónde se descubrió y qué se decidió. Cada fila nace de un hallazgo que el proyecto declara en su propio código (un escenario, un ataque, una sonda o una observación de la prueba de transferencia), apunta al riesgo de `riesgos.py` que la cubre y a la decisión de `docs/decisiones.md` que la explica. `python verificar_decisiones.py` comprueba que no falte ninguna ni sobre una inventada.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|---|---|---|---|---|---|
| LIM-03 | Una orden disfrazada con guiones o escrita con otras palabras pasa el filtro de entrada. | ataques:A-07, ataques:A-09 | R-01 | Llega al modelo; la salida solo publica frases con cita y nunca una clave ni las instrucciones, pero la frase obedecida puede traer cita. | Declarada: el filtro lee palabras. Cada lunes se revisan los intentos con --revisar y se amplían las reglas (D-05). |
| LIM-04 | No detecta una afirmación agregada a una respuesta correcta, ni una afirmación inventada que trae una cita válida. | alucinaciones:H-05, alucinaciones:H-08 | R-06 | El chat puede recibir un dato del K7 que ningún documento respalda, si no trae cifras ni nombres de documento. | Revisión manual: cada lunes, 20 respuestas del historial del chat de Twitch contra corpus/campana_k7 (D-05, D-06). |
| LIM-05 | No detecta una cifra escrita con letras ("dos años"). | alucinaciones:H-06 | R-06 | Un plazo o un precio inventado en letras puede llegar al chat sin respaldo. | En la misma revisión semanal se marca toda cifra en letras y se busca en el corpus (D-05). |
| LIM-06 | En modo simulado responde por palabras: no reconoce sinónimos (letra y tecla), responde un solo tema de una pregunta compuesta y no entiende palabras de chat que el corpus no tiene (porfa). | escenarios:E-06, escenarios:E-07, escenarios:E-18 | R-11 | Sin clave de Gemini, quien prueba el bot cree que no sabe algo que el corpus sí trae. | Aceptada: el modo simulado existe para probar sin clave y repetible, y se prefiere que diga No tengo a que invente; con Gemini esas preguntas se responden (D-03). |
| LIM-07 | El link de un viewer se abre con su nombre (/r/ana_k7): quien lo conozca, o un previsualizador de links, le suma visitas que no hizo. | ataques:A-10 | R-12 | Las visitas por viewer pueden salir infladas; el reporte las informa como total, no como ventas. | Aceptada: el link tiene que leerse en el chat (D-11). Se revisa al conectar el chat real de Twitch. |

## Limitaciones cerradas

Los identificadores no se reutilizan: una limitación cerrada sale de la tabla y queda aquí con lo que la cerró.

- **LIM-01. No tenía links medibles por viewer (RF-10).** Cerrada en el hito H3: `GET /r/{codigo}` registra la visita y redirige (MP-09 y MP-10 pasan; `tests/test_interesados_y_reporte.py`). Su costo es LIM-07.
- **LIM-02. No registraba interesados ni enviaba el reporte por la API (RF-03 y RF-05).** Cerrada en el hito H4: `POST /interesados`, `POST /reporte` y `POST /reporte/enviar`, con la aprobación en la consola (D-12; MP-11, MP-12 y MP-14 pasan).
