"""La funcionalidad que expone la API: el RAG del Módulo 2 (servicio_rag.py), sin nada de HTTP.

El servicio (índice y modelo) se arma en la primera consulta, no al importar: así la API arranca y
muestra /docs sin clave. Con SERVICIO_SIMULADO=1 usa embeddings y modelo simulados.
"""
import logging
import os
import re
import threading

import servicio_rag

logger = logging.getLogger("servicio")
_servicio = None
_candado = threading.Lock()  # FastAPI atiende varias peticiones a la vez: que solo una arme el servicio


class ServicioNoDisponible(RuntimeError):
    """No se puede responder ahora: falta la clave, o fallaron Gemini o el índice. trace_id, si la consulta llegó a tener uno."""

    def __init__(self, mensaje: str, trace_id: str | None = None):
        super().__init__(mensaje)
        self.trace_id = trace_id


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
                raise ServicioNoDisponible(f"{motivo} Para probar sin clave: SERVICIO_SIMULADO=1 (en .env con docker compose).") from None
            except Exception as error:
                # Armar el índice llama a Gemini (embeddings): una clave inválida o sin conexión cae aquí.
                # Se registra solo el tipo de error (el mensaje podría traer datos de la petición) y se reintenta
                # en la próxima consulta, porque _servicio sigue en None.
                logger.warning("no se pudo armar el servicio: %s", type(error).__name__)
                raise ServicioNoDisponible(
                    "No se pudo preparar el índice: Gemini no respondió o la clave no es válida. "
                    "Revisa la clave (en Docker, sin comillas en el .env) y vuelve a intentar.") from None
    return _servicio


MENCION = re.compile(r"(?<![\w@.])@\w{1,25}\b[,:]?")  # @usuario de Twitch (hasta 25 caracteres); no un correo


def quitar_menciones(pregunta: str) -> str:
    """Quita las menciones (@bot_k7): en Twitch se le escribe al bot así, y el nombre no es parte de lo que
    se pregunta (Bloque 42, MP-08). Si no queda nada, se responde lo que vino."""
    limpia = " ".join(MENCION.sub(" ", pregunta).split())
    return re.sub(r"\s+([,.;:?!])", r"\1", limpia) if len(limpia) >= 2 else pregunta


def responder(pregunta: str) -> dict:
    """Respuesta con su fuente, la lista de fuentes y el trace_id de la consulta."""
    import logging_rag

    pregunta = quitar_menciones(pregunta)

    s = obtener_servicio()
    resultado = logging_rag.responder(pregunta, s.buscar, s.modelo, s.nombre_modelo)
    if resultado["estado"] in ("error_modelo", "error_recuperacion"):
        # Antes salía un 200 con "(sin respuesta)": un error que el cliente no podía distinguir.
        raise ServicioNoDisponible("No se pudo generar la respuesta ahora. Intenta de nuevo en unos segundos.",
                                   trace_id=resultado["trace_id"])
    return resultado
