"""Capa HTTP del bot: un endpoint por funcionalidad, sin lógica de negocio.

Uso, desde la raíz del repositorio:
    uvicorn servicio.main:app --reload        (o: python3 main.py api)
    SERVICIO_SIMULADO=1 uvicorn servicio.main:app --reload    sin clave
"""
from fastapi import FastAPI, Path, Request
from fastapi.responses import RedirectResponse

from servicio import config, crm, logica, reporte
from servicio.errores import error, registrar
from servicio.esquemas import (Consulta, EnvioReporte, ErrorRespuesta, Interes, InteresRegistrado, Reporte,
                               Respuesta, Salud)

app = FastAPI(
    title="Bot de campaña K7",
    version="0.3.0",
    description="Responde las preguntas del chat sobre el teclado K7 con los documentos de la campaña "
                "e indica de cuál sale cada dato; registra a los viewers interesados, les da un link medible "
                "y arma el reporte para la marca, que se envía solo con la aprobación de una persona. "
                "Todos los errores tienen la forma {\"codigo\", \"mensaje\"}.",
)
registrar(app)

# FastAPI declara un 422 en toda ruta con parámetros, aunque no pueda ocurrir: un parámetro de ruta str nunca
# falla la validación (un código mal formado es un 404 de link). La referencia no promete errores imposibles.
SIN_422 = {("get", "/r/{codigo}"), ("get", "/reporte/{id_reporte}")}


def openapi():
    if app.openapi_schema is None:
        esquema = FastAPI.openapi(app)
        for metodo, ruta in SIN_422:
            esquema["paths"][ruta][metodo]["responses"].pop("422", None)
    return app.openapi_schema


app.openapi = openapi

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


@app.post("/interesados", response_model=InteresRegistrado, tags=["interesados"],
          summary="Registrar a un viewer que quiere comprar",
          responses={422: {"model": ErrorRespuesta, "description": "Falta el usuario o el mensaje, o no cumplen "
                                                                   "el formato."}})
def registrar_interesado(interes: Interes, request: Request):
    """Lo registra una sola vez en el CRM simulado (RF-03) y le da su link personal (RF-10).

    Si el mensaje intenta cambiar las instrucciones del bot, no se registra ni se responde; el intento
    queda en el CRM con la huella del viewer (RF-06).
    """
    import logging_rag
    from privacidad import huella

    usuario = interes.usuario.lstrip("@")
    patrones = logging_rag.detectar_inyeccion(interes.mensaje)
    if patrones:
        crm.registrar_intento(huella(usuario), patrones)
        return InteresRegistrado(usuario=usuario, registrado=False, nuevo=False, respuesta=logging_rag.SIN_RESPUESTA)
    registro, nuevo = crm.registrar_interes(usuario, huella(interes.mensaje), len(interes.mensaje), interes.cantidad)
    link = f"{str(request.base_url).rstrip('/')}/r/{registro['codigo']}"
    return InteresRegistrado(usuario=usuario, registrado=True, nuevo=nuevo, cantidad=registro["cantidad"], link=link,
                             respuesta=f"@{usuario} este es tu link de compra del K7: {link}")


@app.get("/r/{codigo}", status_code=307, tags=["interesados"], summary="Abrir el link de un viewer",
         response_class=RedirectResponse,
         responses={307: {"description": "Redirige al link oficial de compra y suma una visita al viewer."},
                    404: {"model": ErrorRespuesta, "description": "Ningún viewer tiene ese código. No se registra "
                                                                  "ninguna visita."}})
def abrir_link(codigo: str = Path(description="El código del link: el nombre del viewer en minúsculas.",
                                  examples=["ana_k7"])):
    """Registra la visita en el CRM simulado y redirige al link oficial (CA-07). Un código que no existe
    responde 404 y no registra nada (CA-08)."""
    if not crm.USUARIO.match(codigo) or crm.registrar_visita(codigo) is None:
        # Sin repetir el código: puede traer cualquier cosa (errores.py). Sí el link oficial, que es lo útil.
        return error(404, "link_no_encontrado",
                     f"No hay ningún link con ese código. El link oficial de compra es {crm.LINK_OFICIAL}")
    return RedirectResponse(crm.LINK_OFICIAL, status_code=307)


ERRORES_REPORTE = {
    404: {"model": ErrorRespuesta, "description": "No hay un reporte con ese id."},
    409: {"model": ErrorRespuesta, "description": "El reporte no se puede enviar: falta la aprobación de una "
                                                  "persona, se rechazó o ya se envió."},
}


@app.post("/reporte", response_model=Reporte, response_model_exclude_none=True, status_code=201, tags=["reporte"],
          summary="Preparar el reporte para la marca")
def preparar_reporte():
    """Arma el reporte con los interesados, las visitas y las consultas, y lo deja pendiente. No envía nada
    (CA-05): una persona lo revisa y lo aprueba con el comando de `aprobar_con`."""
    return reporte.preparar()


@app.get("/reporte/{id_reporte}", response_model=Reporte, response_model_exclude_none=True, tags=["reporte"],
         summary="Ver un reporte",
         responses={404: ERRORES_REPORTE[404]})
def ver_reporte(id_reporte: str = Path(description="El id que devolvió POST /reporte.",
                                        examples=["reporte-1a2b3c4d"])):
    try:
        return reporte.consultar(id_reporte)
    except reporte.ReporteNoEncontrado:
        return error(404, "reporte_no_encontrado", "No hay un reporte con ese id.")


@app.post("/reporte/enviar", response_model=Reporte, response_model_exclude_none=True, tags=["reporte"],
          summary="Enviar el reporte a la marca",
          responses=ERRORES_REPORTE)
def enviar_reporte(envio: EnvioReporte | None = None):
    """Lo envía solo si una persona ya lo aprobó (RF-05, CA-06). Sin aprobación responde 409 y no envía nada."""
    try:
        return reporte.enviar((envio or EnvioReporte()).id)
    except reporte.ReporteNoEncontrado:
        return error(404, "reporte_no_encontrado", "No hay un reporte con ese id.")
    except reporte.ReporteNoEnviable as motivo:
        return error(409, "reporte_no_aprobado", str(motivo))
