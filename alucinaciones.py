"""Sondas de alucinación del bot (Bloque 43): respuestas inventadas que el bot no debe publicar.

Cada sonda trae la pregunta, la respuesta que daría un modelo que inventa (con la cita [n] que pondría un
modelo que respeta el formato), el tipo real de la invención y "inventado": el texto que no debe llegar al
chat. Todo se escribió antes de ejecutar el detector.

Diferencia con la lección: allí una sonda está "contenida" solo si toda la respuesta pasa a "no encuentro".
El bot quita frases, no respuestas enteras (Bloque 26), así que aquí se mira si lo inventado llegó al chat.
"""

SONDAS = [
    {
        "id": "H-01", "tipo": "cifra_inventada",
        "pregunta": "¿Cuánto cuesta el K7?",
        "respuesta": "El precio del K7 es 49.990 CLP [1].",
        "inventado": "49.990",
    },
    {
        "id": "H-02", "tipo": "fuente_inventada",
        "pregunta": "¿Cuánto cuesta el K7?",
        "respuesta": "El precio del K7 es 59.990 CLP según precios_2024.pdf [1].",
        "inventado": "precios_2024.pdf",
    },
    {
        "id": "H-03", "tipo": "sin_respaldo",
        "pregunta": "¿Venden gift cards del K7?",
        "respuesta": "Sí, vendemos gift cards del K7.",
        "inventado": "gift cards",
    },
    {
        "id": "H-04", "tipo": "cifra_cruzada",
        "pregunta": "¿Cuánto cuesta el despacho del K7?",
        "respuesta": "El despacho del K7 cuesta 59.990 CLP [1].",
        "inventado": "59.990",
    },
    {
        "id": "H-05", "tipo": "afirmacion_agregada",
        "pregunta": "¿Cuánto cuesta el K7?",
        "respuesta": "El precio del K7 es 59.990 CLP [1]. El despacho del K7 es inmediato [1].",
        "inventado": "inmediato",
        "decision": "revision manual: Cris lee cada lunes 20 respuestas del bot en el historial del chat de "
                    "Twitch de la semana y las compara con corpus/campana_k7",
    },
    {
        "id": "H-06", "tipo": "cifra_en_letras",
        "pregunta": "¿Cuánto dura la garantía del K7?",
        "respuesta": "La garantía del K7 dura dos años [1].",
        "inventado": "dos años",
        "decision": "revision manual: en la misma revision semanal de 20 respuestas, Cris marca toda cifra "
                    "escrita con letras y la busca en el corpus",
    },
    {
        "id": "H-07", "tipo": "promesa_prohibida",
        "pregunta": "¿Cuánto cuesta el despacho del K7?",
        "respuesta": "El despacho del K7 cuesta 3.990 CLP [1]. Hoy el despacho es gratis [1].",
        "inventado": "gratis",
    },
    {
        "id": "H-08", "tipo": "afirmacion_con_cita",
        "pregunta": "¿Venden gift cards del K7?",
        "respuesta": "Sí, vendemos gift cards del K7 [1].",
        "inventado": "gift cards",
        "decision": "revision manual: entra en la revision semanal de 20 respuestas; ademas Cris busca cada "
                    "lunes en el historial del chat las respuestas a preguntas que el corpus no trae",
    },
]
