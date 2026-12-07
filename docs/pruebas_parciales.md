# Plan de pruebas parciales

Bot de campaña K7, Bloque 39. Una fila por cada pieza de la cadena con lógica propia, en el orden en que pasa un mensaje del chat: se prepara el corpus, se filtra la pregunta, se buscan y filtran los fragmentos, se arma el prompt, Gemini responde, se adapta y filtra su salida y se arma lo que se publica. Se suman la configuración, la privacidad de los logs y, desde el Bloque 40, las piezas simuladas (embeddings y modelo) con que se ejecuta la solución de extremo a extremo.

Todas las pruebas están en `tests/parciales/`: no usan red, ni la clave de Gemini, ni Docker, ni el `.env` real. Comprobado con `python3 verificar_parciales.py` y con `python3 -m pytest tests/parciales -q`.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| partir_en_chunks | lista de Document con metadata fuente | lista de Document con metadata fuente y chunk | documentos escritos a mano | tests/parciales/test_chunks.py | los chunks pierden la fuente de su documento | sí |
| detectar_inyeccion | texto de la pregunta o de un fragmento | lista de nombres de patrones (vacía si está limpio) | ninguno: lógica pura | tests/parciales/test_inyeccion.py | no normaliza: una tilde o mayúsculas esquivan el filtro | sí |
| filtrar_documentos_sospechosos | lista de chunks | pareja (limpios, descartados con sus patrones) | chunks escritos a mano | tests/parciales/test_filtro_documentos.py | nunca descarta un chunk con instrucciones | sí |
| construir_mensajes | pregunta, chunks e instrucciones | pareja (SystemMessage y HumanMessage, citas de número a fuente) | chunks escritos a mano e instrucciones fijas | tests/parciales/test_mensajes.py | lee la fuente con la clave source: todas las citas quedan desconocida | sí |
| texto_de_salida (salida de Gemini) | contenido del modelo: texto o lista de partes | texto | contenidos escritos a mano con las formas de Gemini 3 | tests/parciales/test_salida_modelo.py | une la lista de partes sin sacar el texto: el diccionario llega al chat | sí |
| filtrar_salida | texto o lista de partes | texto sin links inventados ni promesas, o (sin respuesta) | ninguno: lógica pura | tests/parciales/test_filtro_salida.py | deja pasar cualquier link | sí |
| armar_publicacion | texto del modelo con citas y las citas | dict con respuesta, fuentes, quitadas_sin_cita y filtro_actuo | textos del modelo escritos a mano | tests/parciales/test_publicacion.py | repite las fuentes | sí |
| configuración (servicio/config.py) | variables de entorno y archivo .env | entorno, clave, estado del modelo | monkeypatch con valores falsos y un .env temporal | tests/parciales/test_config.py | pedir la clave sin ella ya no falla | sí |
| privacidad (src/privacidad.py) | mensaje de un viewer | tipos de dato personal, texto redactado, huella | clave de huellas falsa (tests/conftest.py) | tests/parciales/test_privacidad.py | redactar deja el dato personal | sí |
| simulación (src/simulacion.py, Bloque 40) | textos del corpus; mensajes con contexto y pregunta | vectores repetibles que se parecen si comparten palabras; respuesta citada o No tengo ese dato del K7. | mensajes armados con construir_mensajes y chunks escritos a mano | tests/parciales/test_simulacion.py | cuesta deja de contar como precio | sí |

## Cómo repetir cada defecto

Desde la raíz del repositorio. El script aplica el cambio en una copia temporal: el código no se modifica.

```bash
python3 verificar_defectos.py src/indexar_corpus.py 'metadata={**documento.metadata, "chunk": numero}' 'metadata={"chunk": numero}' tests/parciales/test_chunks.py
python3 verificar_defectos.py src/logging_rag.py 't = normalizar(texto)' 't = texto' tests/parciales/test_inyeccion.py
python3 verificar_defectos.py src/logging_rag.py 'if coincidencias:' 'if False:' tests/parciales/test_filtro_documentos.py
python3 verificar_defectos.py src/logging_rag.py 'citas[i] = chunk.metadata.get("fuente", "desconocida")' 'citas[i] = chunk.metadata.get("source", "desconocida")' tests/parciales/test_mensajes.py
python3 verificar_defectos.py src/agente_con_herramientas.py 'partes = [b.get("text", "") if isinstance(b, dict) else str(b) for b in salida]' 'partes = [str(b) for b in salida]' tests/parciales/test_salida_modelo.py
python3 verificar_defectos.py src/agente_con_herramientas.py 'if link == LINK_OFICIAL:' 'if True:' tests/parciales/test_filtro_salida.py
python3 verificar_defectos.py src/logging_rag.py 'fuentes += [citas[n] for n in validos if citas[n] not in fuentes]' 'fuentes += [citas[n] for n in validos]' tests/parciales/test_publicacion.py
python3 verificar_defectos.py servicio/config.py 'if not clave:' 'if False:' tests/parciales/test_config.py
python3 verificar_defectos.py src/privacidad.py 'return f"[{nombre}]"' 'return m.group(0)' tests/parciales/test_privacidad.py
python3 verificar_defectos.py src/simulacion.py 'SINONIMOS = {"cuest": "preci",' 'SINONIMOS = {"nada": "preci",' tests/parciales/test_simulacion.py
```

Defectos adicionales, distintos de los de la tabla (también detectados):

```bash
python3 verificar_defectos.py src/logging_rag.py 'texto = CITA_TRAS_PUNTO.sub(lambda m: f"{m.group(2)}{m.group(1)}", texto)' 'pass' tests/parciales/test_publicacion.py
python3 verificar_defectos.py servicio/config.py 'return _variable("ENTORNO") or "desarrollo"' 'return _variable("ENTORNO") or "produccion"' tests/parciales/test_config.py
python3 verificar_defectos.py servicio/config.py 'valor = os.environ.get(nombre)' 'valor = None' tests/parciales/test_config.py
```

## Lo que encontré al escribir las pruebas

- **armar_publicacion perdía la frase citada cuando la cita iba después del punto.** El prompt pide citar "como [1]" sin decir dónde. Con `Cuesta 59.990 CLP. [1]` el bot publicaba solo ` (Fuente: 02_precio.md)`, y con `Cuesta 59.990 CLP. [1] Es el mejor teclado.` publicaba la frase sin cita con la fuente de la otra. Es un contrato roto entre el modelo y el armado de la publicación. Corregido: la cita se mueve antes del punto (`CITA_TRAS_PUNTO`), y una frase que queda vacía no se publica. Lo protege `test_cita_despues_del_punto_queda_en_su_frase`.
- **Antes de este plan, que armar_publicacion repitiera fuentes no lo detectaba ninguna de las 461 pruebas del proyecto.** Ahora lo detectan dos.
- **Las pruebas de configuración de la lección fallan en mi equipo:** mi `.env` tiene la clave como `API_KEY` y `servicio/config.py` también lee el archivo `.env`. Borrar solo `GEMINI_API_KEY` no basta: hay que borrar los dos nombres y apuntar `ARCHIVO_ENV` a una carpeta temporal.

## Fuera de las pruebas parciales

- **La búsqueda en Chroma (`buscar`)** necesita un índice con embeddings: no es una pieza aislable sin un índice real o simulado. Su contrato (lista de Document con `metadata["fuente"]`) lo protegen, a cada lado, `test_chunks.py` y `test_mensajes.py`. La prueba de par búsqueda → prompt va en el nivel siguiente (Bloque 40).
- **Gemini** no se prueba aquí: se prueba lo que la cadena hace con lo que Gemini devuelve (`test_salida_modelo.py`).
