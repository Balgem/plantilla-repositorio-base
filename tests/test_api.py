"""La tabla de casos (casos.py) desde dentro, sin servidor (Bloque 36).

Por omisión el servicio corre simulado y se omiten los casos que necesitan Gemini.
Con Gemini (usa la clave de .env; unas 4 consultas): PRUEBAS_CON_GEMINI=1 python3 -m pytest tests/test_api.py
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from casos import CASOS, ejecutar_caso  # noqa: E402
from servicio import logica  # noqa: E402
from servicio.main import app  # noqa: E402

CON_GEMINI = os.getenv("PRUEBAS_CON_GEMINI") == "1"
cliente = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def modo_del_servicio(monkeypatch):
    if not CON_GEMINI:
        monkeypatch.setenv("SERVICIO_SIMULADO", "1")
        if logica._servicio is not None and not logica._servicio.simulado:
            monkeypatch.setattr(logica, "_servicio", None)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    if caso.get("necesita_gemini") and not CON_GEMINI:
        pytest.skip("revisa el contenido de una respuesta real: PRUEBAS_CON_GEMINI=1")
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:80]}"
    )
