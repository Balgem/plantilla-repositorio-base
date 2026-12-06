"""Un único formato para todos los errores de la API: {"codigo", "mensaje", "campos"?, "trace_id"?}.

Ningún error repite el valor que envió el cliente (puede traer datos personales) ni el texto de una
excepción inesperada (puede traer rutas o claves).
"""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.logica import ServicioNoDisponible

logger = logging.getLogger("servicio")
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}
MENSAJES = {404: "La ruta no existe.", 405: "Esta ruta no acepta ese método."}


def error(estado, codigo, mensaje, headers=None, **extra):
    contenido = {"codigo": codigo, "mensaje": mensaje, **{k: v for k, v in extra.items() if v is not None}}
    return JSONResponse(status_code=estado, content=contenido, headers=headers)


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        # "tipo" es el nombre estable de la regla (string_too_short, missing...): un programa puede compararlo
        # aunque Pydantic cambie la redacción del "problema", que además viene en inglés.
        campos.append({"campo": ".".join(partes) or "cuerpo", "tipo": e["type"], "problema": e["msg"]})
    return error(422, "entrada_invalida", "La petición no cumple el formato esperado.", campos=campos)


async def error_http(request, exc):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    # Los 404 y 405 de Starlette traen un texto en inglés; los que lanza un endpoint traen el suyo.
    mensaje = MENSAJES.get(exc.status_code) if exc.detail in ("Not Found", "Method Not Allowed") else str(exc.detail)
    # Sin headers se pierde, por ejemplo, la cabecera Allow que un 405 debe llevar.
    return error(exc.status_code, codigo, mensaje, headers=getattr(exc, "headers", None))


async def servicio_no_disponible(request, exc: ServicioNoDisponible):
    logger.warning("servicio no disponible en %s %s (trace_id=%s)", request.method, request.url.path, exc.trace_id)
    return error(503, "servicio_no_disponible", str(exc), trace_id=exc.trace_id)


async def error_interno(request, exc):
    logger.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(500, "error_interno", "Ocurrió un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(ServicioNoDisponible, servicio_no_disponible)
    app.add_exception_handler(Exception, error_interno)
