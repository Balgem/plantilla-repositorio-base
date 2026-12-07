# Bitácora de ajustes

Bot K7, ejecución de extremo a extremo con datos simulados (Bloque 40). Cada fila se anotó al terminar su
iteración, con la cifra medida en ese momento por `python3 ejecutar_escenarios.py` (por el chat, con
`SERVICIO_SIMULADO=1`). Los escenarios están en `escenarios.py` y se escribieron antes de la primera corrida.

Línea de base: 509 pruebas pasan; 3 de 15 escenarios; una corrida tarda unos 11 s (casi todo es la primera
consulta, que construye el índice). Solo pasaban los dos errores esperados y la inyección: los embeddings
simulados eran vectores al azar, y "¿cuánto cuesta el K7?" traía la pregunta frecuente de la ñ.

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-01 a E-10, E-14, E-15: la búsqueda trae fragmentos sin relación con la pregunta | configuración del modo simulado (embeddings) | embeddings por raíces de palabras en vez de vectores al azar | 3 de 15 | 5 de 15 | conservar |
| 2 | E-02, E-05, E-14: el documento era el correcto pero se publicaba su primera frase, no la que responde | configuración del modo simulado (modelo) | el modelo simulado elige la frase del fragmento [1] que más palabras comparte con la pregunta, sin contar las preguntas de la FAQ | 5 de 15 | 8 de 15 | conservar |
| 3 | E-01: "¿cuánto cuesta el K7?" traía el fragmento del link | configuración del modo simulado (dimensión de los embeddings) | 65536 posiciones en vez de 768: la raíz "cuest" chocaba con "https" | 8 de 15 | 8 de 15 | conservar |
| 4 | E-08: a "¿venden gift cards?" respondía con el primer fragmento | configuración del modo simulado (modelo) | si la mejor frase no comparte ninguna palabra con la pregunta, el modelo simulado responde "No tengo ese dato del K7." | 8 de 15 | 9 de 15 | conservar |
| 5 | E-01, E-04, E-10: "cuánto cuesta" no encontraba "El precio del teclado" | configuración del modo simulado (sinónimos) | cuesta, vale, valor y cobra cuentan como precio | 9 de 15 | 11 de 15 | conservar |
| 6 | E-09: a "¿cuánto cuesta el mouse M3?" respondía el precio del K7 | configuración del modo simulado (cobertura) | el modelo simulado solo responde si la frase contiene todas las palabras de la pregunta | 11 de 15 | 12 de 15 | descartar |
| 7 | E-15 (control): a "¿sirve en un Mac?" respondía "No tengo ese dato" | configuración del modo simulado (comparación de palabras) | una raíz corta coincide con una más larga que empieza igual ("mac" con "macos") | 11 de 15 | 12 de 15 | conservar |
| 8 | E-09: a "¿cuánto cuesta el mouse M3?" respondía el precio del K7 | configuración del modo simulado (cobertura) | reintento de la iteración 6 con la comparación de la 7: responder solo si la frase contiene todas las palabras de la pregunta | 12 de 15 | 12 de 15 | descartar |
| 9 | E-09: a "¿cuánto cuesta el mouse M3?" respondía el precio del K7 | configuración del modo simulado (vocabulario) | si la pregunta nombra algo que ningún documento del corpus nombra, el modelo simulado admite no saber | 12 de 15 | 13 de 15 | conservar |
| 10 | E-15 dejó de ser control al usarlo en la iteración 7 | escenarios (controles nuevos) | agregar E-16, E-17 y E-18, escritos después de ajustar y sin usarlos para ajustar | 13 de 15 | 15 de 18 | conservar |
| 11 | E-18 (control): a "cuanto cuesta el k7 porfa" responde "No tengo ese dato" por la regla de la iteración 9 | configuración del modo simulado (vocabulario) | quitar la regla de la iteración 9 | 15 de 18 | 15 de 18 | descartar |

## Por qué se decidió así

- **Iteración 3 (conservar sin mejora en la cifra):** el choque entre "cuest" y "https" era un defecto de los embeddings simulados, demostrado por `test_dos_palabras_distintas_no_comparten_posicion`. Con él, un escenario acertaba o fallaba por azar; sin él, las iteraciones siguientes miden lo que dicen medir.
- **Iteraciones 6 y 8 (descartar):** exigir que la frase contenga todas las palabras de la pregunta arreglaba E-09, pero rompía "¿sirve en un Mac?" (la frase dice "funciona", no "sirve"): en la 6 lo atrapó una prueba parcial, en la 8 lo atrapó E-15. Ningún umbral separa los dos casos: los dos comparten 1 de 2 palabras.
- **Iteración 9 (conservar):** lo que sí separa a E-09 de E-15 es que "mouse" no aparece en ningún documento y "sirve" sí.
- **Iteración 11 (descartar):** con la regla de la 9, E-18 falla ("porfa" tampoco está en el corpus); sin ella, falla E-09. Empatan 15 de 18, pero fallan distinto: sin la regla, el bot **inventa** el precio del K7 para un mouse; con ella, a "porfa" responde que no tiene el dato. Para un bot de campaña, inventar es peor.

## Fallas que quedan (15 de 18) y su clasificación

| Escenario | Síntoma | Origen | Evidencia |
|---|---|---|---|
| E-06 | a "el k7 tiene la letra ñ?" responde "No tengo ese dato" | configuración del modo simulado: no sabe que "letra" y "tecla" son lo mismo | `python3 diagnostico.py "el k7 tiene la letra ñ?"`: la única raíz es "letra", que no está en el corpus |
| E-07 | a la pregunta compuesta responde solo el despacho | modelo simulado: responde con una frase de un fragmento | el fragmento [1] es el del despacho y su frase ya contiene "cuesta" y "precio" |
| E-18 | a "cuanto cuesta el k7 porfa" responde "No tengo ese dato" | modelo simulado: la regla de la iteración 9 | "porfa" no aparece en ningún documento |

Las tres son límites de un modelo simulado que compara palabras, no fallas del recorrido: el chat, la red, la API, la cadena, los filtros y la publicación funcionan en los 18 escenarios. Seguir agregando sinónimos o reglas a mano es la señal de palanca equivocada que describe la lección. Lo que haría: correr estos tres escenarios con Gemini (`SERVICIO_SIMULADO=0`), varias veces cada uno, y anotar la proporción.
