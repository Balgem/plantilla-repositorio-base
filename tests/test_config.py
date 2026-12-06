"""Pruebas de servicio/config.py y de buscar_secretos.py (Bloque 38), con claves falsas."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import buscar_secretos as bs  # noqa: E402
from servicio import config  # noqa: E402
from servicio.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def sin_variables(monkeypatch, tmp_path):
    for nombre in ("GEMINI_API_KEY", "API_KEY", "ENTORNO"):
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setattr(config, "ARCHIVO_ENV", tmp_path / ".env")  # nunca el .env real


def test_sin_clave_el_servicio_arranca_y_salud_lo_dice():
    datos = TestClient(app).get("/salud").json()
    assert datos["estado"] == "ok" and datos["modelo"] == "sin clave" and datos["entorno"] == "desarrollo"
    with pytest.raises(config.ConfiguracionIncompleta):
        config.clave_modelo()


def test_con_clave_salud_dice_configurado_sin_mostrarla(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-falsa-123")
    monkeypatch.setenv("ENTORNO", "produccion")
    r = TestClient(app).get("/salud")
    assert r.json()["modelo"] == "configurado" and r.json()["entorno"] == "produccion"
    assert "clave-falsa-123" not in r.text
    assert config.clave_modelo() == "clave-falsa-123"


def test_lee_el_env_sin_cargarlo_en_el_entorno(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("API_KEY=clave-falsa-456\n", encoding="utf-8")
    assert config.modelo_configurado()
    import os
    assert "API_KEY" not in os.environ


@pytest.mark.parametrize("linea, ruta, detecta", [
    # Los valores se arman por partes para que este archivo no tenga él mismo una asignación con forma de secreto.
    ("GEMINI_API_KEY" + '="clave-falsa-123"', "a.py", True),
    ("GEMINI_API_KEY" + "=clave-falsa-123", "Dockerfile", True),
    ("CLAVE_HUELLAS" + "=una-frase-secreta", "notas.md", True),
    ("clave = os.environ.get('GEMINI_API_KEY')", "a.py", False),
    ("GEMINI_API_KEY=", ".env.example", False),
    ("docker run -e GEMINI_API_KEY=$GEMINI_API_KEY", "README.md", False),
    ("AIza" + "B" * 35, "notas.md", True),
])
def test_buscar_secretos_detecta_valores_y_no_referencias(tmp_path, monkeypatch, linea, ruta, detecta):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ruta).write_text(linea + "\n", encoding="utf-8")
    assert bool(bs.buscar_en_archivos()) is detecta


def test_el_repositorio_no_tiene_secretos(monkeypatch):
    monkeypatch.chdir(RAIZ)
    assert bs.buscar_en_archivos() == []
    assert bs.ejemplo_sin_valores()[0]
