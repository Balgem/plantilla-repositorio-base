# Componentes de respaldo

Inventario del bot K7 (Bloque 41): qué piezas son reales, cuáles se simulan a propósito y cuáles están
incompletas. Solo las incompletas necesitan un respaldo.

| Pieza | Estado | Respaldo |
|---|---|---|
| Chat simulado, API, corpus e índice (Chroma) | real | no necesita |
| Gemini (embeddings y modelo) | real y completo; simulado a propósito con `SERVICIO_SIMULADO=1` para ejecuciones repetibles y sin clave | no necesita |
| Conexión al chat de Twitch | incompleta: la ficha la deja fuera del MVP (sección 3; RF-07) | el chat simulado |

| Pieza incompleta | Respaldo | Mismo contrato | Cómo se activa | Cómo se ve | Condición de retiro |
|---|---|---|---|---|---|
| Chat de Twitch | el chat simulado (`interfaz/`, contenedor `bot-k7/chat`) | recibe un usuario y su mensaje, y publica `@usuario respuesta` o nada | es el único camino de entrada: no hay otro que elegir | README ("el bot no está conectado a Twitch"), y el registro de ejecución lo declara con modo "respaldo" | un cliente de Twitch conectado que pase los 18 escenarios de `escenarios.py` por el chat real |

Reglas de este proyecto:

- **Gemini no tiene respaldo, a propósito.** Si falta la clave, se acaba la cuota o Gemini no responde, la API
  responde 503 `servicio_no_disponible` y el bot no publica nada en el chat. Responder a viewers reales con un
  modelo de reemplazo sería engañarlos (Bloque 41, "cuándo no conviene un respaldo").
- El modo simulado no es un respaldo: se elige a propósito al levantar la composición
  (`SERVICIO_SIMULADO=1`), `/salud` lo dice en `"modo"` y el registro de ejecución lo declara.
- Toda ejecución que use el chat simulado lo declara en su registro (hoy, todas).
