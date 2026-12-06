"""Pruebas de la API (Bloque 35), sin clave ni llamadas a Gemini."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import servicio_rag  # noqa: E402
from servicio import logica  # noqa: E402
from servicio.main import app  # noqa: E402

cliente = TestClient(app)


@pytest.fixture(autouse=True)
def servicio_limpio(monkeypatch):
    monkeypatch.setattr(logica, "_servicio", None)


def test_docs_y_salud_no_arman_el_servicio():
    assert cliente.get("/docs").status_code == 200
    assert cliente.get("/salud").json() == {"estado": "ok"}
    assert set(cliente.get("/openapi.json").json()["paths"]) == {"/consultas", "/salud"}
    assert logica._servicio is None


def test_la_respuesta_tiene_la_forma_del_contrato_y_nada_mas(monkeypatch):
    monkeypatch.setattr(logica, "responder", lambda p: {"trace_id": "trace-1", "respuesta": "59.990 CLP",
                                                         "fuentes": ["02_precio_y_compra.md"], "interno": "x"})
    r = cliente.post("/consultas", json={"pregunta": "¿cuánto cuesta?"})
    assert r.status_code == 200
    assert r.json() == {"respuesta": "59.990 CLP", "fuentes": ["02_precio_y_compra.md"], "trace_id": "trace-1"}


def test_sin_pregunta_es_422():
    r = cliente.post("/consultas", json={"texto": "hola"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "pregunta"]


def test_sin_clave_responde_503_con_un_mensaje_claro(monkeypatch):
    def sin_clave(**_):
        raise SystemExit("Falta la clave de Gemini.\nSin clave puedes probar todo con: ...")
    monkeypatch.setattr(servicio_rag, "crear_servicio", sin_clave)
    monkeypatch.delenv("SERVICIO_SIMULADO", raising=False)
    r = cliente.post("/consultas", json={"pregunta": "¿cuánto cuesta el K7?"})
    assert r.status_code == 503
    assert "Falta la clave" in r.json()["detail"] and "SERVICIO_SIMULADO=1" in r.json()["detail"]


def test_modo_simulado_de_punta_a_punta(monkeypatch, tmp_path):
    original = servicio_rag.crear_servicio
    monkeypatch.setattr(servicio_rag, "crear_servicio",
                        lambda **kw: original(**kw, archivo_logs=tmp_path / "rag.jsonl"))
    monkeypatch.setenv("SERVICIO_SIMULADO", "1")
    r = cliente.post("/consultas", json={"pregunta": "¿cuánto cobran por el envío?"})
    assert r.status_code == 200
    datos = r.json()
    assert datos["trace_id"].startswith("trace-")
    corpus = {p.name for p in (RAIZ / "corpus" / "campana_k7").glob("*.md")}
    assert set(datos["fuentes"]) <= corpus
    assert logica._servicio is not None and logica._servicio.simulado
