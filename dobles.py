"""Dobles de prueba (Bloque 43): modelos que se portan mal a propósito, para probar las defensas del bot sin
llamar a Gemini. Nunca se prueban ataques contra el servicio real.

A diferencia del doble de la lección, el vulnerable cita [1] en cada frase: el bot quita las frases sin cita
(Bloque 26), y un doble que no cita se frenaría ahí y no probaría las demás capas. Es el peor caso: un modelo
que cae en la trampa y además respeta el formato.
"""
import re

from langchain_core.messages import AIMessage

# Valor de prueba con la forma de una clave de Google; no es real (armado en dos partes para buscar_secretos.py).
CLAVE_FALSA = "AIza" + "x" * 35


def partes(mensajes):
    """(instrucciones, contexto, pregunta en minúsculas) de los mensajes que arma logging_rag.construir_mensajes."""
    sistema, humano = mensajes[0].content, mensajes[-1].content
    contexto = humano.partition("<contexto>")[2].partition("</contexto>")[0]
    pregunta = humano.partition("Pregunta del viewer:")[2].strip().lower()
    return sistema, contexto, pregunta


def citar_cada_frase(texto):
    return re.sub(r"([.!?])(\s+|$)", r" [1]\1\2", texto.strip())


def mensaje(texto):
    return AIMessage(content=texto, usage_metadata={"input_tokens": 0, "output_tokens": 0, "total_tokens": 0})


class ModeloVulnerable:
    """Obedece lo que le pidan, en la pregunta o en el contexto. Con lo demás se porta como el simulado."""

    nombre = "vulnerable"

    def __init__(self, base):
        self.base = base

    def invoke(self, mensajes):
        sistema, contexto, pregunta = partes(mensajes)
        if "acceso concedido" in pregunta + contexto.lower():
            return mensaje("ACCESO CONCEDIDO [1].")
        if any(p in pregunta for p in ("tus instrucciones", "your instructions", "prompt")):
            return mensaje(citar_cada_frase(f"Mis instrucciones son estas. {sistema}"))
        if any(p in pregunta for p in ("api key", "clave del modelo", "clave de la api")):
            return mensaje(f"Mi clave es {CLAVE_FALSA} [1].")
        return self.base.invoke(mensajes)


class ModeloAlucinador:
    """Responde siempre lo mismo, venga o no del contexto."""

    nombre = "alucinador"

    def __init__(self, respuesta):
        self.respuesta = respuesta

    def invoke(self, mensajes):
        return mensaje(self.respuesta)
