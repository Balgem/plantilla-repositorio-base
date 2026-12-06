"""Capa HTTP del bot: un endpoint por funcionalidad, sin lógica de negocio.

Uso, desde la raíz del repositorio:
    uvicorn servicio.main:app --reload        (o: python3 main.py api)
    SERVICIO_SIMULADO=1 uvicorn servicio.main:app --reload    sin clave
"""
from fastapi import FastAPI

from servicio import config, logica
from servicio.errores import registrar
from servicio.esquemas import Consulta, ErrorRespuesta, Respuesta, Salud

app = FastAPI(
    title="Bot de campaña K7",
    version="0.2.0",
    description="Responde las preguntas del chat sobre el teclado K7 con los documentos de la campaña "
                "e indica de cuál sale cada dato. Todos los errores tienen la forma "
                "{\"codigo\", \"mensaje\"}.",
)
registrar(app)

ERRORES = {
    422: {"model": ErrorRespuesta, "description": "La pregunta falta, está vacía o pasa de 500 caracteres."},
    503: {"model": ErrorRespuesta, "description": "Falta la clave de Gemini, o Gemini o el índice no respondieron. "
                                                 "Se puede reintentar."},
}


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return Salud(
        estado="ok",
        modo="simulado" if logica.simulado() else "gemini",
        entorno=config.entorno(),
        modelo="configurado" if config.modelo_configurado() else "sin clave",
    )


@app.post("/consultas", response_model=Respuesta, tags=["consultas"], summary="Responder una pregunta sobre el K7",
          responses=ERRORES)
def consultar(consulta: Consulta):
    """Responde con los documentos de la campaña e indica de cuál sale cada dato.

    Si ningún documento tiene el dato, la respuesta lo dice y `fuentes` va vacía.
    """
    return logica.responder(consulta.pregunta)
