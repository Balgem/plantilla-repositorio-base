"""Capa HTTP del bot: un endpoint por funcionalidad, sin lógica de negocio.

Uso, desde la raíz del repositorio:
    uvicorn servicio.main:app --reload        (o: python3 main.py api)
    SERVICIO_SIMULADO=1 uvicorn servicio.main:app --reload    sin clave
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from servicio import logica
from servicio.esquemas import Consulta, Respuesta, Salud

app = FastAPI(
    title="Bot de campaña K7",
    version="0.1.0",
    description="Responde las preguntas del chat sobre el teclado K7 con los documentos de la campaña "
                "e indica de cuál sale cada dato.",
)


@app.exception_handler(logica.ServicioNoDisponible)
def servicio_no_disponible(request: Request, error: logica.ServicioNoDisponible):
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return Salud(estado="ok")


@app.post("/consultas", response_model=Respuesta, tags=["consultas"], summary="Responder una pregunta sobre el K7")
def consultar(consulta: Consulta):
    """Responde con los documentos de la campaña e indica de cuál sale cada dato.

    Si ningún documento tiene el dato, la respuesta lo dice y `fuentes` va vacía.
    """
    return logica.responder(consulta.pregunta)
