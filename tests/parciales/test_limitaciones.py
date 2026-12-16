"""Fija lo que hoy hace cada limitación que se puede ejecutar en memoria (docs/limitaciones.md). Si alguien
la arregla, estas pruebas fallan y avisan que hay que actualizar el documento, el riesgo y el README."""
import os

from fastapi.testclient import TestClient


def consultar(pregunta, monkeypatch):
    monkeypatch.setenv("SERVICIO_SIMULADO", "1")
    from servicio.main import app
    return TestClient(app).post("/consultas", json={"pregunta": pregunta}).json()


def test_limitacion_lim_06_en_modo_simulado_responde_por_palabras(monkeypatch):
    """LIM-06: 'porfa' no está en el corpus y el modo simulado prefiere decir que no sabe (E-18)."""
    assert consultar("cuanto cuesta el k7 porfa", monkeypatch)["respuesta"] == "No tengo ese dato del K7."
    assert "59.990" in consultar("cuanto cuesta el k7", monkeypatch)["respuesta"]


def test_limitacion_lim_01_no_hay_ruta_de_links(monkeypatch):
    """LIM-01: /r/{codigo} no existe todavía (MP-09, MP-10; hito H3)."""
    monkeypatch.setenv("SERVICIO_SIMULADO", "1")
    from servicio.main import app
    assert TestClient(app).get("/r/k7").status_code == 404
    assert os.environ["SERVICIO_SIMULADO"] == "1"
