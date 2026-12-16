"""El reporte para la marca desde la API (hito H4, RF-05), con la aprobación humana del Módulo 2 (D-07).

Usa el mismo grafo durable de src/reporte_marca.py y la misma base de checkpoints que su consola. Por eso la
aprobación no tiene ruta en la API: la da una persona con
    python3 src/reporte_marca.py --aprobar ID
(en Docker: docker compose exec api python3 src/reporte_marca.py --aprobar ID). La API prepara el reporte,
dice en qué estado está y lo envía solo si ya está aprobado (CA-05 y CA-06). Enviar es escribir
reporte_marca.md en logs/, que simula el envío.

Los datos salen del CRM simulado (interesados y visitas) y de los logs de /consultas (consultas, errores e
intentos de inyección), no de las trazas del agente.
"""
import json
import os
import threading
import uuid
from pathlib import Path

import logging_rag
import reporte_marca

from servicio import crm

_candado = threading.Lock()
_apps: dict = {}


class ReporteNoEncontrado(LookupError):
    """No hay un reporte con ese id."""


class ReporteNoEnviable(RuntimeError):
    """El reporte existe pero no se puede enviar (falta aprobarlo, se rechazó o ya se envió)."""


def archivo_checkpoints() -> Path:
    return Path(os.getenv("REPORTE_CHECKPOINTS") or reporte_marca.ARCHIVO_CHECKPOINTS)


def archivo_reporte() -> Path:
    return Path(os.getenv("REPORTE_ARCHIVO") or crm.RAIZ / "logs" / "reporte_marca.md")


def _app():
    """Un grafo por base de checkpoints (las pruebas cambian la base por una temporal)."""
    ruta = archivo_checkpoints()
    if ruta not in _apps:
        _apps[ruta] = reporte_marca.app_durable(ruta)
    return _apps[ruta]


def comando_aprobar(id_: str) -> str:
    return f"python3 src/reporte_marca.py --aprobar {id_}"


def _eventos_de_consultas() -> list[dict]:
    ruta = Path(os.getenv("REPORTE_LOGS") or logging_rag.ARCHIVO_LOGS)  # generar_api_md.py lo fija
    if not ruta.exists():
        return []
    eventos = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        try:
            evento = json.loads(linea)
        except ValueError:  # una línea a medio escribir no tumba el reporte
            continue
        if isinstance(evento, dict):  # ni una línea que es JSON pero no un evento ("texto", 3, [])
            eventos.append(evento)
    return eventos


def datos_del_servicio() -> dict:
    """Los mismos campos que reporte_marca.datos_del_stream, más las visitas a los links (H3)."""
    eventos = _eventos_de_consultas()
    contar = lambda nombre: sum(1 for e in eventos if e.get("evento") == nombre)  # noqa: E731
    bloqueadas = [e for e in eventos if e.get("evento") == "pregunta_descartada_por_inyeccion"]
    datos_crm = crm.contenido()
    interesados = list(datos_crm["interesados"].values())
    intentos = [{"viewer": None, "patrones": e.get("patrones", []), "momento": e.get("ts", "")} for e in bloqueadas]
    intentos += datos_crm["intentos"]  # estos sí traen la huella del viewer
    return {
        "turnos": contar("consulta_recibida"),
        "con_error": contar("error_modelo") + contar("error_recuperacion"),
        "herramientas": {"consultar_campana": contar("consulta_recibida") - len(bloqueadas)},
        "interesados": len(interesados),
        "unidades": sum(i["cantidad"] for i in interesados),
        "visitas": sum(i["visitas"] for i in interesados),
        "viewers_con_visitas": sum(1 for i in interesados if i["visitas"]),
        "comentarios_marcados": [],  # la API no marca comentarios negativos: eso lo hace el agente
        "intentos_inyeccion": intentos,
    }


def preparar() -> dict:
    """Arma el reporte y lo deja esperando la aprobación de una persona. Nada se envía (CA-05)."""
    id_ = f"reporte-{uuid.uuid4().hex[:8]}"
    with _candado:
        resultado = _app().invoke({"datos": datos_del_servicio(), "envio": "api"},
                                  config=reporte_marca.config_de(id_))
    pendiente = resultado["__interrupt__"][0].value
    return {"id": id_, "estado": "pendiente", "resumen": pendiente["resumen"], "aprobar_con": comando_aprobar(id_)}


def _estado_de(snapshot) -> str:
    valores = snapshot.values
    if snapshot.next:
        return "pendiente"
    if valores.get("enviado"):
        return "enviado"
    return "aprobado" if valores.get("aprobado") else "rechazado"


def consultar(id_: str) -> dict:
    with _candado:
        snapshot = _app().get_state(reporte_marca.config_de(id_))
    if not snapshot.values or snapshot.values.get("envio") != "api":
        raise ReporteNoEncontrado(id_)
    estado = _estado_de(snapshot)
    resumen = snapshot.values.get("reporte") or reporte_marca.armar_reporte(
        {**snapshot.values["datos"], "comentarios_marcados": snapshot.values.get("comentarios", [])}, [])
    respuesta = {"id": id_, "estado": estado, "resumen": resumen}
    if estado == "pendiente":
        respuesta["aprobar_con"] = comando_aprobar(id_)
    if snapshot.values.get("decidido_por"):
        respuesta["decidido_por"] = snapshot.values["decidido_por"]
    return respuesta


def _ultimo() -> str | None:
    """El reporte de la API preparado más recientemente."""
    app = _app()
    ultimos = {}
    for c in app.checkpointer.list(None):
        hilo = c.config["configurable"]["thread_id"]
        ultimos[hilo] = max(ultimos.get(hilo, ""), c.checkpoint["ts"])
    for hilo in sorted(ultimos, key=ultimos.get, reverse=True):
        if app.get_state(reporte_marca.config_de(hilo)).values.get("envio") == "api":
            return hilo
    return None


def enviar(id_: str | None = None) -> dict:
    """Envía el reporte solo si una persona lo aprobó (CA-06). Sin id, el último que se preparó."""
    with _candado:
        app = _app()
        id_ = id_ or _ultimo()
        if id_ is None:
            raise ReporteNoEnviable("No hay ningún reporte aprobado para enviar. Prepáralo con POST /reporte y "
                                    "una persona lo aprueba con python3 src/reporte_marca.py --aprobar ID.")
        config = reporte_marca.config_de(id_)
        snapshot = app.get_state(config)
        if not snapshot.values or snapshot.values.get("envio") != "api":
            raise ReporteNoEncontrado(id_)
        estado = _estado_de(snapshot)
        if estado == "pendiente":
            raise ReporteNoEnviable(f"El reporte {id_} todavía no está aprobado: una persona tiene que revisarlo "
                                    f"y aprobarlo antes con {comando_aprobar(id_)}.")
        if estado == "rechazado":
            raise ReporteNoEnviable(f"El reporte {id_} fue rechazado en la aprobación: no se envía. "
                                    "Prepara uno nuevo con POST /reporte.")
        if estado == "enviado":
            raise ReporteNoEnviable(f"El reporte {id_} ya se envió; no se manda dos veces a la marca.")
        texto = snapshot.values["reporte"]
        ruta = archivo_reporte()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")  # simula el envío a la marca
        reporte_marca.REPORTES_ENVIADOS.append(texto)
        app.update_state(config, {"enviado": True, "resultado": "reporte enviado"}, as_node="enviar")
    return {"id": id_, "estado": "enviado", "resumen": texto, "decidido_por": snapshot.values.get("decidido_por")}
