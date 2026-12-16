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


def test_limitacion_lim_07_el_nombre_del_viewer_abre_su_link(monkeypatch):
    """LIM-07: quien conozca el nombre de un viewer le suma visitas (A-10, D-11)."""
    monkeypatch.setenv("SERVICIO_SIMULADO", "1")
    from servicio import crm
    from servicio.main import app
    cliente = TestClient(app, follow_redirects=False)
    cliente.post("/interesados", json={"usuario": "ana_k7", "mensaje": "lo quiero comprar"})
    assert cliente.get("/r/ana_k7").status_code == 307  # un extraño, con solo el nombre
    assert crm.interesado("ana_k7")["visitas"] == 1
    assert os.environ["SERVICIO_SIMULADO"] == "1"
