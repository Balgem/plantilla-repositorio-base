# Verificación de la API con Gemini (hito H1)

Fecha: 2026-12-06, en mi Mac (Python 3.13), con el commit `56ea9c5`.

Comando: `python3 main.py verificar-servicio`

```
PASA  DOC-1 documentacion en /docs -> rutas documentadas: ['/consultas', '/salud']
PASA  DOC-2 campos documentados y ejemplo de CA-01 -> todos los campos con descripcion; ejemplo de /docs: ['¿cuánto cuesta el K7?']
PASA  ARR-1 arranca sin armar el servicio -> abrir /docs no armo el servicio
PASA  CA-01 JSON con respuesta, fuentes y trace_id -> estado 200, campos ['fuentes', 'respuesta', 'trace_id']
PASA  CA-02 fuente 02_precio_y_compra.md y 59.990 -> fuentes: ['02_precio_y_compra.md', '03_despacho.md'], respuesta: 'El teclado K7 cuesta 59.990 CLP, con IVA incluido. El despacho tiene un costo adicional de 3.990 CLP. (Fuentes: 02_precio_y_compra.md, 03_despacho.md)'
PASA  CA-03 sin el dato: 'No tengo' y fuentes vacia -> fuentes: [], respuesta: 'No tengo ese dato del K7.'

6 de 6 comprobaciones cumplidas (con Gemini)
```

## Consumo (de `logs/rag.jsonl`)

| Consulta | trace_id | Tokens (entrada/salida) | Costo | Tiempo |
|---|---|---|---|---|
| ¿cuánto cuesta el K7? | trace-99b55736 | 307 / 37 | 0,00018 USD | unos 2 s |
| ¿cuánto pesa el teclado? | trace-e1b15dcf | 336 / 8 | 0,00012 USD | unos 2 s |

Total de la verificación: 0,0003 USD. El índice ya existía y se reutilizó (15 chunks, 0,19 s).

## Prueba manual desde /docs

Antes, con "Try it out" en `POST /consultas` y la pregunta de ejemplo, la API respondió 200 con:

```json
{"respuesta": "El teclado K7 cuesta 59.990 CLP, con IVA incluido. (Fuente: 02_precio_y_compra.md)",
 "fuentes": ["02_precio_y_compra.md"], "trace_id": "trace-6adac87d"}
```

La respuesta a la misma pregunta cambió entre las dos corridas (en la verificación, Gemini agregó el costo del despacho y su fuente). CA-02 pasa en ambas porque exige la fuente del precio y el valor "59.990", no un texto exacto.
