# Bot de chat con IA para campañas en Twitch

Proyecto de la Especialización en Desarrollo con IA Generativa (Gate 2: servicio IA modular con RAG).

El bot lee el chat de un stream con una campaña publicitaria (un teclado ficticio, el K7) y responde las preguntas sobre el producto usando solo los documentos de la campaña, indicando de cuál sacó cada dato. Al final del stream arma un reporte para la marca, que no se envía hasta que una persona lo aprueba.

Lo hice así porque en mis primeras pruebas el modelo inventaba precios, descuentos y links (3 de 3 corridas inventaron el link de compra).

## Instalación

Necesitas Python 3.12 o superior (algunas versiones fijadas en `requirements.txt`, como numpy 2.5, no se instalan en 3.11) y una clave de Gemini de [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/Balgem/plantilla-repositorio-base.git
cd plantilla-repositorio-base
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt   # el servicio y las herramientas de prueba
cp .env.example .env      # y pon tu clave en GEMINI_API_KEY (también acepta API_KEY)
```

## Uso

```bash
python3 main.py verificar    # revisa Python, librerías, clave e índice
python3 main.py servicio     # índice + dos preguntas de ejemplo + estado de las aprobaciones
python3 main.py consulta "¿llega a Arica?"
python3 main.py gate2        # pruebas de los 4 criterios no compensables
python3 main.py pruebas      # todas las pruebas (sin API)
```

Sin clave se puede probar todo con embeddings y modelo simulados: `python3 servicio_rag.py --simulado`.

El índice (`vectorstore/`) no está en el repo. El servicio lo crea la primera vez (15 embeddings, un par de segundos) y después solo recalcula los chunks que cambiaron.

Una respuesta se ve así:

```
El despacho del K7 cuesta 3.990 CLP y se paga aparte del precio del teclado. (Fuente: 03_despacho.md)
```

Si el dato no está en los documentos, el bot responde "No tengo ese dato del K7.", sin fuente.

## Cómo funciona una consulta

1. Si la pregunta trae instrucciones para manipular al bot, no se responde.
2. Se recuperan los 3 chunks más cercanos del índice (Chroma).
3. Se descartan los chunks con instrucciones escondidas. Si no queda ninguno, el bot dice que no tiene información verificada, sin llamar al modelo.
4. Gemini responde con el prompt de sistema aprobado y cita cada dato con su número de fragmento.
5. Solo se publican las frases con una cita válida. La fuente sale de los metadatos del chunk, no del texto del modelo.
6. Los filtros de salida corrigen links y quitan promesas que la campaña no hace.

Cada paso queda en `logs/rag.jsonl` con el mismo `trace_id`. La pregunta se guarda solo como largo y huella (HMAC), nunca como texto.

El agente (`src/agente_con_herramientas.py`, `src/agente_con_memoria.py`) registra a quienes quieren comprar y marca comentarios negativos. Su herramienta `consultar_campana` usa el mismo RAG.

## Criterios no compensables

| Criterio | Cómo se cumple | Prueba |
|---|---|---|
| El pipeline corre sin excepciones | Los errores de la API se capturan y quedan en el log | `test_1` |
| Cada respuesta cita su fuente | Fuente desde los metadatos; una frase sin cita no se publica | `test_2` |
| Sin datos personales en los logs | `src/privacidad.py`: huellas HMAC y redacción de correo, RUT, teléfono y links | `test_3` |
| Supervisión humana real | El envío del reporte a la marca se detiene con `interrupt()` hasta que alguien decide | `test_4` |

## Supervisión humana

El reporte a la marca es la acción de mayor riesgo: habla en nombre del canal y no se puede retirar.

```bash
python3 main.py reporte                       # arma el reporte y se detiene
python3 main.py reporte --pendientes
python3 main.py reporte --aprobar THREAD_ID --comentarios c1,c3
python3 main.py reporte --rechazar THREAD_ID
```

Los cambios de prompt (del RAG y del agente) también pasan por aprobación: `python3 main.py supervision --proponer HUELLA`. Las aprobaciones pendientes se guardan en disco, así que se pueden resolver después.

Las respuestas del chat no se aprueban una por una porque llegarían tarde. Lo que el bot bloqueó o corrigió se revisa después con `python3 main.py logs --revisar`.

## Evidencia por dimensión

| Dimensión | Dónde está |
|---|---|
| Pipeline RAG | `servicio_rag.py`, `src/indexar_corpus.py`, `src/logging_rag.py` |
| Recuperación y citas | `src/evaluacion_recuperacion.py`: con k=3, precisión 0,333 y recall 0,962 (`docs/evaluaciones/`) |
| Costo y latencia | `docs/registros_latencia_costo.jsonl`: unos 0,13 USD por 1.000 respuestas; la generación es el 77 % del tiempo |
| Personalización | `docs/decision_personalizacion.md`: no personalizar (20/20 aciertos); el clasificador usa salida estructurada |
| Observabilidad | Logs JSON con `trace_id`, consumo y huella del prompt en cada consulta |
| Seguridad y gobernanza | `docs/matriz_riesgos.md`, `prompts/registro_versiones.json`, `src/privacidad.py`, `docs/limites_autonomia_agente.md` |

También están el registro del ensayo (`docs/registro_ensayo_gate2.md`) y mi autoevaluación (`docs/autoevaluacion_gate2.md`).

## Decisiones

- Modelo `gemini-3.5-flash-lite`: el más rápido de los que clasificaron bien 8 de 8 (`docs/decision-arquitectura.md`).
- Chunks de 250 caracteres: entra el párrafo más largo sin cortarse.
- k = 3: mejor F1 que k = 5 en mis 15 casos de evaluación.
- No personalizar el modelo: el problema de formato que lo justificaría no apareció.
- Prompt del RAG v3: la v2 hacía decir "el contexto no menciona…", y el viewer no sabe qué es el contexto.

## Limitaciones

- No está conectado al chat real de Twitch ni a un CRM.
- El detector de inyección se puede esquivar con sinónimos. Por eso también están la cita obligatoria y los filtros de salida.
- La generación tarda entre 2 y 9 segundos según la corrida.

## Módulo 3

La ficha de diseño funcional está en `docs/ficha_diseno_funcional.md` (las cinco secciones), con el diagrama en `docs/diagrama_arquitectura.png` y la revisión cruzada en `docs/revision_alcance.md`.

```bash
python3 main.py ficha-completa    # verifica las 5 secciones y la revisión
python3 main.py resumen-ficha     # los hechos de la ficha, para quien la revisa
python3 main.py presupuesto       # revisa si el MVP cabe en las horas (--horas N)
```

### API (H1)

El RAG ahora también se puede usar por HTTP. El código está en `servicio/`, separado en tres capas: `esquemas.py` (qué entra y qué sale), `logica.py` (llama al RAG) y `main.py` (los endpoints).

```bash
python3 main.py api                          # http://127.0.0.1:8000/docs
SERVICIO_SIMULADO=1 python3 main.py api      # sin clave (respuestas simuladas)
python3 main.py verificar-servicio           # CA-01 a CA-03 y CA-16 con Gemini (2 consultas)
python3 main.py verificar-servicio --simulado
```

| Endpoint | Qué hace |
|---|---|
| `GET /salud` | Responde `{"estado": "ok"}` si el servicio está arriba |
| `POST /consultas` | Recibe `{"pregunta": "..."}` y devuelve `respuesta`, `fuentes` y `trace_id` |

```bash
curl -X POST http://127.0.0.1:8000/consultas -H "Content-Type: application/json" -d '{"pregunta": "¿cuánto cuesta el K7?"}'
```

El índice y el modelo se arman en la primera consulta, así que la API arranca y muestra `/docs` sin clave.

Todos los errores tienen la misma forma, `{"codigo": ..., "mensaje": ...}`, y nunca repiten lo que envió el cliente:

| Estado | `codigo` | Cuándo |
|---|---|---|
| 422 | `entrada_invalida` | La pregunta falta, no es texto o no tiene entre 2 y 500 caracteres (el máximo de un mensaje de Twitch). `campos` dice cuál falla |
| 404 / 405 | `no_encontrado` / `metodo_no_permitido` | Ruta inexistente o método equivocado |
| 503 | `servicio_no_disponible` | Falta la clave, o Gemini o el índice no respondieron. Trae el `trace_id` para buscarla en los logs |
| 500 | `error_interno` | Algo inesperado. El cliente recibe un mensaje genérico; el detalle queda solo en el servidor |

En los 422, cada campo trae `tipo`, el nombre estable de la regla (`string_too_short`, `missing`...), para comparar desde un programa sin depender del texto en inglés.

### Pruebas de la API

`casos.py` tiene 5 casos válidos y 9 inválidos (422, 404 y 405). La misma tabla corre de dos formas:

```bash
python3 -m pytest tests/test_api.py           # desde dentro, sin servidor (simulado: omite V-01 y V-02)
PRUEBAS_CON_GEMINI=1 python3 -m pytest tests/test_api.py
python3 main.py casos                         # desde fuera, con la API corriendo en otra terminal
python3 main.py registrar-pruebas             # además escribe docs/registro_pruebas.md
```

V-01 y V-02 revisan el contenido de respuestas reales, así que solo corren con Gemini. El registro entregado es de una corrida con Gemini.

### Contenedor (H2)

La imagen usa Python 3.13 (el mismo de mi Mac) y solo las dependencias de ejecución (`requirements.txt`); las de prueba están en `requirements-dev.txt`. Corre como el usuario `app`, sin la clave dentro, y Docker revisa `/salud` cada 10 s.

```bash
python3 main.py dockerfile                 # reglas del Dockerfile, sin construir
docker build -t bot-k7:0.2 .               # la primera vez tarda unos minutos (Chroma, LangChain...)
python3 main.py imagen                     # arranca la imagen, la verifica y la borra (simulado)
python3 main.py imagen bot-k7:0.2 --con-gemini   # lo mismo con la clave de .env: los 14 casos
docker run --rm -p 127.0.0.1:8000:8000 --env-file .env bot-k7:0.2              # a mano, con Gemini
docker run --rm -p 127.0.0.1:8000:8000 -e SERVICIO_SIMULADO=1 bot-k7:0.2       # a mano, sin clave
```

### Secretos

La imagen se construye sin secretos y la clave entra al arrancar el contenedor, con `--env-file .env`. Las variables están documentadas, sin valores, en `.env.example`:

| Variable | Tipo | Si falta |
|---|---|---|
| `GEMINI_API_KEY` (o `API_KEY`) | Secreto | El servicio arranca; `/salud` dice `"modelo": "sin clave"` y `/consultas` responde 503 |
| `CLAVE_HUELLAS` | Secreto | Se crea una en `logs/.clave_huellas`; en el contenedor, las huellas cambiarían en cada ejecución |
| `ENTORNO` | Configuración | `desarrollo` |
| `GEMINI_MODEL` | Configuración | `gemini-3.5-flash-lite` |

En el `.env` para Docker, cada línea es `NOMBRE=valor`, **sin comillas** y sin comentarios al final: Docker no los quita y quedarían como parte de la clave. `python3 main.py imagen --con-gemini` avisa si los encuentra, sin mostrar los valores.

`python3 main.py secretos bot-k7:0.2` revisa que no haya claves en los archivos del repositorio, que `.env` esté fuera de git y que la imagen no guarde valores en sus variables ni en su historial.

## Comandos

`python3 main.py` muestra la lista completa. Los principales, además de los de arriba: `indexar`, `recuperar`, `evaluar`, `registro`, `decision`, `logs`, `prompts`, `matriz`, `agente`, `memoria`, `trazas`, `autoevaluacion`, y los del Gate 1 (`demo`, `consistencia`, `comparar --confirmar`).

## Estructura

```
main.py               punto de entrada
servicio_rag.py       el servicio completo
servicio/             la API (FastAPI)
verificar_servicio.py criterios de aceptación contra la API
test_gate2.py         criterios no compensables
verificar_entorno.py  chequeo previo
corpus/campana_k7/    documentos de la campaña (ficticios)
prompts/              banco de prompts (Gate 1) y registro de versiones
src/                  código
tests/                pruebas sin API
docs/                 decisiones, evaluaciones y registros
```

## Gate 1

El Gate 1 fue el cliente de Gemini (`src/consumir_gemini.py`, `src/cliente.py`): validación de entrada, errores clasificados, reintentos con backoff y jitter, y costo por petición. Para elegir el modelo comparé 9 modelos con 8 mensajes de chat (20 de octubre de 2026):

| Modelo | Latencia (mediana) | Costo por 10.000 mensajes | Clasificó bien |
| --- | --- | --- | --- |
| gemini-3.5-flash-lite (elegido) | 1,95 s | 1,32 USD | 8 de 8 |
| gemini-3.1-flash-lite | 6,31 s | 0,84 USD | 8 de 8 |
| gemini-3-flash-preview | 3,63 s | 12,65 USD | 8 de 8 |
| gemini-3.6-flash | 4,98 s | 24,94 USD | 8 de 8 |
| gemini-3.8-flash | 10,45 s | 24,20 USD | 8 de 8 |
