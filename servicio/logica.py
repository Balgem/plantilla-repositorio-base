"""La funcionalidad que expone la API: el RAG del Módulo 2 (servicio_rag.py), sin nada de HTTP.

El servicio (índice y modelo) se arma en la primera consulta, no al importar: así la API arranca y
muestra /docs sin clave. Con SERVICIO_SIMULADO=1 usa embeddings y modelo simulados.
"""
import os
import threading

import servicio_rag

_servicio = None
_candado = threading.Lock()  # FastAPI atiende varias peticiones a la vez: que solo una arme el servicio


class ServicioNoDisponible(RuntimeError):
    """El servicio no se pudo armar (por ejemplo, falta la clave de Gemini)."""


def simulado() -> bool:
    return os.getenv("SERVICIO_SIMULADO") == "1"


def obtener_servicio():
    global _servicio
    with _candado:
        if _servicio is None:
            try:
                _servicio = servicio_rag.crear_servicio(simulado=simulado(), consola=False)
            except SystemExit as error:  # crear_servicio sale así cuando no hay clave
                motivo = str(error).splitlines()[0]
                raise ServicioNoDisponible(f"{motivo} Sin clave: SERVICIO_SIMULADO=1 uvicorn servicio.main:app") from None
    return _servicio


def responder(pregunta: str) -> dict:
    """Respuesta con su fuente, la lista de fuentes y el trace_id de la consulta."""
    import logging_rag

    s = obtener_servicio()
    return logging_rag.responder(pregunta, s.buscar, s.modelo, s.nombre_modelo)
