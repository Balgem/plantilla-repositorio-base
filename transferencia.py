"""Registro de la prueba de transferencia con un compañero (Bloque 45).

Una persona que no conoce el proyecto lo pone en marcha usando solo el README y docs/api.md, mientras
quien lo hizo la observa sin ayudarla. Aquí se anota lo que pasó, no lo que se quiso decir.

Se llena DESPUÉS de cada sesión real, con lo anotado en la hoja de observación. Hasta la primera sesión,
PASADAS y OBSERVACIONES quedan vacías y verificar_transferencia.py dice qué falta.

Cada observación:
    id, pasada, momento, que_paso, pregunto (True si obligó a preguntar al autor), causa (CAUSAS),
    arreglo, estado (ESTADOS) y, según la causa:
    - documentacion / entorno / expectativa: "verificacion": (archivo, frase que debe aparecer)
    - producto: "ref": la limitación que la declara (LIM-xx de docs/limitaciones.md, o el ID de un
      escenario, ataque o riesgo que ya la declara: MP-09, E-18, R-06...)
Cada pasada: numero, lector, minutos, preguntas_al_autor, llego_a_respuesta.
"""

LECTOR = "pendiente: nombre de quien hizo la prueba, con su sistema operativo"
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

# Las cinco tareas que se le dan a quien prueba, en este orden (se cronometra desde que clona).
TAREAS = [
    ("Poner el bot en marcha", "/salud responde \"estado\": \"ok\" y sabe en qué modo está"),
    ("Preguntar el precio del K7", "la respuesta trae 02_precio_y_compra.md en las fuentes"),
    ("Preguntar desde el chat simulado, como un viewer", "ve la respuesta del bot con @su_usuario"),
    ("Provocar un error a su elección", "entiende qué recibió y por qué"),
    ("Hacer dos preguntas propias sobre el K7", "sabe si la respuesta es correcta"),
]

PASADAS = []

OBSERVACIONES = []
