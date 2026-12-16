# Decisiones de arquitectura

Cada decisión dice qué se decidió, por qué, qué se descartó y qué cuesta. El README las resume; aquí está el detalle. Un identificador no se reutiliza: si una decisión cambia, se marca como reemplazada y se crea otra. `python verificar_decisiones.py` comprueba este documento contra `docs/limitaciones.md`, `riesgos.py` y el README.

## D-01 RAG con cita obligatoria por frase

- **Estado:** vigente
- **Contexto:** En las primeras pruebas el modelo inventaba precios, descuentos y links (3 de 3 corridas inventaron el link de compra). En el chat de un stream, un dato falso queda como palabra de la marca.
- **Decisión:** El bot responde solo con los documentos de `corpus/campana_k7/`. El modelo cita cada frase con el número del fragmento ([1], [2]...); una frase sin una cita válida no se publica, y la fuente que ve el viewer sale de los metadatos del fragmento, no del texto del modelo (`src/logging_rag.py`).
- **Alternativas descartadas:** Pedir en el prompt que no invente: el modelo lo ignoraba (3 de 3). Mostrar la fuente que escribe el modelo: el modelo también inventa fuentes. Responder sin RAG con los datos en el prompt: no escala a otras campañas y no dice de dónde sale cada dato.
- **Costo:** Respuestas más cortas, y "(sin respuesta)" cuando el modelo no cita aunque el dato sea correcto (riesgo R-10). Una afirmación inventada que trae una cita válida pasa igual (LIM-04).

## D-02 Gemini gemini-3.5-flash-lite como modelo

- **Estado:** vigente
- **Contexto:** El bot responde en un chat en vivo: importan la latencia y el costo por mensaje, y que clasifique bien los mensajes del chat.
- **Decisión:** `GEMINI_MODEL=gemini-3.5-flash-lite`, el más rápido de los que clasificaron bien 8 de 8 mensajes en la comparación de 9 modelos del 20 de octubre de 2026 (`docs/decision-arquitectura.md`, `docs/comparacion_modelos.md`).
- **Alternativas descartadas:** gemini-3.1-flash-lite: más barato (0,84 contra 1,32 USD por 10.000 mensajes) pero con 6,31 s de mediana contra 1,95 s. gemini-3-flash-preview: 3,63 s y diez veces el costo. Un modelo local: sin GPU en el equipo de desarrollo y sin la calidad medida.
- **Costo:** Depender de un servicio externo con clave: sin ella, la API responde 503; la generación tarda entre 2 y 9 segundos según la corrida; y el modelo puede cambiar de comportamiento sin aviso (por eso la salida se comprueba, D-06).

## D-03 Modo simulado, por palabras y repetible

- **Estado:** vigente
- **Contexto:** Las pruebas, los verificadores y la demostración no pueden depender de Gemini: sin clave no se podría evaluar el proyecto, y con Gemini las respuestas cambian entre corridas.
- **Decisión:** Con `SERVICIO_SIMULADO=1`, los embeddings y el modelo son simulados (`src/simulacion.py`) sobre los mismos documentos y el mismo índice: el modelo devuelve la frase del fragmento que mejor calza con las palabras de la pregunta, y si la pregunta trae una palabra que ningún documento tiene, dice "No tengo ese dato del K7." en vez de adivinar.
- **Alternativas descartadas:** Grabar respuestas reales de Gemini y repetirlas: se desactualizan con cada cambio del prompt y no cubren preguntas nuevas. Un modelo simulado que responda siempre algo: en la iteración 11 de `docs/bitacora_ajustes.md`, sin la regla del vocabulario el bot inventaba el precio del K7 para un mouse.
- **Costo:** En modo simulado no reconoce sinónimos, responde con un solo fragmento a una pregunta compuesta y no entiende palabras de chat que el corpus no tiene ("porfa"): LIM-06. Con Gemini esas preguntas se responden.

## D-04 Chunks de 250 caracteres y k = 3

- **Estado:** vigente
- **Contexto:** Los documentos de la campaña son cortos y cada párrafo trae un dato completo; hay que elegir cuánto texto recupera cada pregunta.
- **Decisión:** Chunks de 250 caracteres con 40 de solapamiento (entra el párrafo más largo sin cortarse) y los 3 fragmentos más cercanos. En los 15 casos de `docs/evaluaciones/`, k = 3 tuvo mejor F1 que k = 5, con precisión 0,333 y recall 0,962.
- **Alternativas descartadas:** k = 5: más recall en preguntas raras, pero más ruido en el prompt y más tokens en cada mensaje. Chunks por documento completo: un documento mezcla precio, medios de pago y link, y el modelo citaba el documento entero.
- **Costo:** Una pregunta que necesita dos temas puede recibir un solo fragmento de cada uno, y la precisión es baja (2 de cada 3 fragmentos no son el que responde): lo compensa la cita obligatoria (D-01).

## D-05 Defensa en capas, no solo un prompt

- **Estado:** vigente
- **Contexto:** Cualquier viewer escribe en el chat, y un filtro único se evade; una instrucción en el prompt no obliga al modelo.
- **Decisión:** Un filtro de entrada por reglas, otro que descarta los documentos con órdenes, la cita obligatoria, la comprobación de cada frase contra el fragmento que cita (`src/fundamentacion.py`) y la limpieza de claves e instrucciones en la salida (`src/seguridad_salida.py`). Cada capa se prueba por separado (`verificar_mitigaciones.py`, también con el filtro de entrada apagado).
- **Alternativas descartadas:** Solo instrucciones en el prompt: el modelo puede ignorarlas. Solo un filtro de entrada: una orden con guiones lo atraviesa (A-07). Un modelo juez para cada respuesta: una llamada más por mensaje, con su latencia y su costo, y también se equivoca.
- **Costo:** Las reglas leen palabras: una orden disfrazada pasa (LIM-03), una afirmación sin cifras ni documentos pasa (LIM-04), una cifra en letras pasa (LIM-05), y una regla puede quitar una frase correcta (R-10). Se revisa a mano cada semana.

## D-06 Los logs no guardan el texto de las preguntas

- **Estado:** vigente
- **Contexto:** Las preguntas de los viewers pueden traer datos personales (correos, nombres, teléfonos), y los logs viven más que el stream.
- **Decisión:** Cada consulta se registra con su largo, una huella HMAC del viewer y de la pregunta, los nombres de las reglas que actuaron y los conteos; nunca el texto (`src/privacidad.py`). La comprobación F-01 lo verifica capturando los logs reales.
- **Alternativas descartadas:** Guardar el texto redactado: la redacción por patrones deja pasar lo que no conoce. Guardar el texto en un archivo con acceso restringido: es el mismo dato personal en otro lugar.
- **Costo:** Depurar una respuesta concreta exige reproducirla, y la revisión semanal de respuestas se hace con el historial del chat de Twitch, no con los logs (R-06).

## D-07 El reporte a la marca espera a una persona

- **Estado:** vigente
- **Contexto:** El reporte habla en nombre del canal ante la marca y no se puede retirar una vez enviado.
- **Decisión:** El agente arma el reporte y se detiene con `interrupt()` hasta que una persona lo aprueba o lo rechaza (`python3 main.py reporte --aprobar`); las aprobaciones pendientes se guardan en disco.
- **Alternativas descartadas:** Enviarlo solo al terminar el stream: un comentario mal clasificado llegaría a la marca. Aprobar cada respuesta del chat: llegarían tarde; esas se revisan después.
- **Costo:** El reporte no sale solo, y si nadie lo aprueba no sale. Por la API se prepara y se envía, pero la aprobación sigue en la consola (D-12).

## D-08 Dos contenedores: API y chat simulado

- **Estado:** vigente
- **Contexto:** El chat simulado es una pieza de demostración y no debe poder tocar el modelo ni la clave.
- **Decisión:** `api` y `chat` son dos servicios de `compose.yaml`. El chat solo llama a la API por la red interna (`API_URL`); la clave solo entra al contenedor de la API, y los dos publican sus puertos solo en `127.0.0.1`.
- **Alternativas descartadas:** Una sola imagen con todo: el chat heredaría el acceso a la clave. Una página estática servida por la API: no ejercita la red entre servicios ni el arranque en orden.
- **Costo:** Dos imágenes que construir y mantener, y un arranque que debe esperar a que la API esté sana.

## D-09 No personalizar el modelo

- **Estado:** vigente
- **Contexto:** El clasificador de mensajes del chat podría entrenarse (PEFT o fine-tuning) si el modelo base fallara en formato o en las categorías.
- **Decisión:** No se personaliza: se mantiene el prompt con salida estructurada de categorías cerradas, que dio 20 de 20 sin incumplir el formato (`docs/decision_personalizacion.md`).
- **Alternativas descartadas:** PEFT: arreglaría un problema de formato que no apareció. Fine-tuning completo: hay 25 ejemplos etiquetados y se piden 200.
- **Costo:** Los 20 mensajes de la prueba los escribí yo y son más claros que un chat real; si aparece un problema de formato, hay que medir de nuevo.

## D-10 La documentación de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note, y el README ya remite a la referencia de la API.
- **Decisión:** `docs/api.md` se genera ejecutando los ejemplos de `ejemplos_api.py` contra la API en memoria, en modo simulado; `python generar_api_md.py --comprobar` avisa si quedó viejo, y cada estado que una operación declara necesita su ejemplo.
- **Alternativas descartadas:** Escribirla a mano: envejece en silencio. Usar solo /docs de FastAPI: no muestra respuestas reales, ni los casos que parecen error y no lo son, ni el 503.
- **Costo:** Cada estado nuevo exige un ejemplo escrito a mano, y el documento muestra las respuestas del modo simulado: con Gemini la redacción cambia.

## D-11 El código del link es el nombre del viewer

- **Estado:** vigente
- **Contexto:** El hito H3 da a cada viewer interesado un link propio que registra la visita y redirige al link oficial (RF-10). El link se publica en el chat de Twitch, donde se lee y se copia a mano, y la Matriz de Pruebas fijó el contrato `GET /r/ana_k7` antes de construirlo.
- **Decisión:** El código es el nombre de usuario de Twitch en minúsculas (`/r/ana_k7`). `POST /interesados` lo devuelve y `GET /r/{codigo}` lo busca sin distinguir mayúsculas; un código que no existe responde 404 `link_no_encontrado` con el link oficial, sin repetir el código.
- **Alternativas descartadas:** Un código opaco al azar por viewer (`/r/x7Qp2`): no se adivina, pero es ilegible en el chat y obliga a guardar una tabla aparte de códigos. Un código firmado con HMAC (como las huellas): igual de ilegible, y cambiaría si cambia la clave de huellas.
- **Costo:** Quien conozca el nombre de un viewer, o un previsualizador de links, le suma visitas que no hizo (LIM-07, ataque A-10, R-12). Las visitas sirven como tendencia, no para pagar comisiones.

## D-12 La API envía el reporte, pero no lo aprueba

- **Estado:** vigente
- **Contexto:** El hito H4 conecta el reporte del Módulo 2 a la API (RF-05). Si la aprobación tuviera una ruta, cualquier programa que llega a la API podría aprobar y enviar, y la supervisión humana sería de nombre (D-07).
- **Decisión:** `POST /reporte` arma el reporte y lo deja pendiente en el mismo grafo durable del Módulo 2; una persona lo aprueba o lo rechaza en la consola (`python3 src/reporte_marca.py --aprobar ID`, la misma base de checkpoints); `POST /reporte/enviar` lo envía solo si ya está aprobado y responde 409 si está pendiente, rechazado o ya enviado. Ninguna ruta aprueba.
- **Alternativas descartadas:** Una ruta `POST /reporte/{id}/aprobar`: sin usuarios ni contraseñas en la API, aprobar sería una petición más. Que la consola envíe al aprobar, como el flujo del Módulo 2: el envío quedaría fuera de la API y del contrato de MP-12.
- **Costo:** Aprobar necesita acceso a la máquina o al contenedor (`docker compose exec api ...`), y en el contenedor la aprobación queda a nombre del usuario `app`, no de la persona. Son dos pasos donde antes había uno.

## D-13 El CRM simulado es un archivo JSON con candado

- **Estado:** vigente
- **Contexto:** Los interesados y sus visitas los comparten todas las peticiones, tienen que sobrevivir a reiniciar la API y el reporte los lee al final del stream. La API atiende varias peticiones a la vez: dos "lo quiero comprar" del mismo viewer al mismo tiempo no pueden dejar dos registros (CA-04).
- **Decisión:** `servicio/crm.py` guarda todo en `logs/crm_simulado.json` (en `.gitignore` y en el volumen de logs de Docker), lo lee y lo escribe entero dentro de un candado, y lo reemplaza de una vez (escribe un temporal y lo renombra). Del mensaje guarda la huella y el largo, nunca el texto (D-06).
- **Alternativas descartadas:** En memoria, como el agente del Módulo 2: se pierde al reiniciar y el reporte no lo encuentra. SQLite: aguanta más carga, pero es un esquema más que mantener para una simulación de decenas de viewers.
- **Costo:** Cada registro reescribe el archivo entero y el candado sirve solo dentro de un proceso: con varios procesos de uvicorn habría que pasar a una base de datos. Una prueba con 24 peticiones simultáneas deja un registro; sin el candado dejaba más.
