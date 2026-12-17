# Guion de la defensa técnica

Ocho minutos, más las preguntas. Se habla a 130 palabras por minuto; la demo se hace, no se lee (sus frases están en `ensayo_demo.py` y su respaldo en `docs/demo_respaldo.md`). `python medir_guion.py` comprueba que cada cifra, cada identificador y cada tecnología que se nombra aquí existe en el proyecto.

## 1. Problema (1 min)

En un stream de Twitch con una campaña pagada, el chat pregunta lo mismo una y otra vez: cuánto cuesta el teclado, cuánto demora el despacho, dónde se compra. El streamer no alcanza a responder y la marca no sabe quién quiso comprar. Construí un bot que responde solo con los documentos de la campaña del teclado K7 y cita de cuál sale cada dato. Si el dato no está, dice "No tengo ese dato del K7", porque un precio inventado en el chat queda como palabra de la marca. Además registra a quien quiere comprar, le da un link propio que cuenta sus visitas y arma un reporte para la marca que solo sale cuando una persona lo aprueba.

## 2. Arquitectura (2 min)

Son dos contenedores con Docker compose: la API en FastAPI y un chat simulado que solo habla con la API y nunca tiene la clave (D-08). Una pregunta recorre cinco capas (D-05). El filtro de entrada frena las órdenes. La recuperación busca en Chroma los tres fragmentos más cercanos, de 250 caracteres (D-04). Gemini redacta con el modelo más rápido de los que clasificaron bien (D-02). Toda frase sin una cita válida se borra antes de publicar (D-01), y la salida quita cifras sin respaldo y cualquier fuga de la clave o de las instrucciones. Los logs no guardan el texto de las preguntas, solo su largo y una huella (D-06).

Quien quiere comprar queda una sola vez en un CRM simulado, un archivo con candado (D-13), y recibe un link con su nombre, que se lee en el chat (D-11). El reporte para la marca usa LangGraph y se detiene hasta que una persona lo aprueba en la consola (D-07). La API lo prepara y lo envía, pero ninguna ruta lo aprueba (D-12). Sin clave, todo corre en modo simulado y repetible (D-03). La referencia de la API se genera ejecutando 22 ejemplos (D-10). En total son 13 decisiones, cada una con lo que descarté y lo que cuesta, y 696 pruebas que corren sin red ni clave.

## 3. Riesgos y límites (2 min)

La matriz tiene 12 riesgos. Dos siguen en nivel alto aunque tienen mitigación, y empiezo por ellos. R-01: un viewer escribe una orden en el chat. El filtro frena los ataques que probé, pero una orden con guiones o con otras palabras pasa (LIM-03). R-06: el bot publica un dato que el corpus no respalda. La salida quita cifras ajenas, pero no ve una afirmación agregada a una respuesta correcta (LIM-04) ni una cifra escrita con letras (LIM-05). Para los dos hay una revisión humana cada lunes, no una solución definitiva.

Dos riesgos quedaron aceptados. En modo simulado el bot busca por palabras y no reconoce sinónimos (R-11, LIM-06): lo verán en la demo. Y el link de compra se abre con el nombre del viewer, así que se pueden inflar sus visitas (R-12, LIM-07); lo encontré al atacar mi propio hito (A-10). Son 5 limitaciones declaradas, cada una con su origen y su riesgo. Queda pendiente la prueba con una persona que no conoce el proyecto: el registro está listo y vacío.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 Un viewer que quiere comprar
- PASO-4 Su link cuenta la visita
- PASO-5 Un ataque rechazado
- PASO-6 Una limitación a la vista
- PASO-7 El reporte espera a una persona

## 5. Cierre (1 min)

Lo que entrego funciona de punta a punta en contenedores, está probado y dice qué no hace. Con una semana más conectaría el chat real de Twitch, que hoy está fuera del alcance, cambiaría el link por un código que no se adivine y mediría con Gemini cuántas frases correctas quita la fundamentación, que hoy solo está medida en modo simulado. No cambiaría la decisión de que el bot diga que no sabe antes que inventar. Las decisiones, con sus alternativas y su costo, están en el documento de decisiones, y las limitaciones en el suyo.

## Diapositivas

| N | Sección | Qué muestra |
|---|---|---|
| 1 | Problema | El chat que pregunta lo mismo y la marca que no sabe quién quiso comprar |
| 2 | Arquitectura | Dos contenedores y las cinco capas de una pregunta |
| 3 | Arquitectura | Interesados, links y el reporte que espera a una persona |
| 4 | Riesgos | R-01 y R-06 en alto, y las cinco limitaciones |
| 5 | Demo | Siete pasos en la terminal, con el respaldo abierto |
| 6 | Cierre | Qué sigue y preguntas |
