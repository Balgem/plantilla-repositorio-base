"""Pruebas de verificar_dockerfile.py sobre el Dockerfile del proyecto y variantes con errores (sin Docker)."""
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import verificar_dockerfile as vd  # noqa: E402

DOCKERFILE = (RAIZ / "Dockerfile").read_text(encoding="utf-8")


def resultados(texto):
    ins = vd.instrucciones(texto)
    return {id_: prueba(ins)[0] for id_, _, prueba in vd.COMPROBACIONES}


@pytest.fixture(autouse=True)
def desde_la_raiz(monkeypatch):
    monkeypatch.chdir(RAIZ)  # DF-6 lee .dockerignore desde la carpeta actual


def test_el_dockerfile_del_proyecto_cumple_las_7_reglas():
    assert all(resultados(DOCKERFILE).values())


@pytest.mark.parametrize("cambio, regla", [
    (("FROM python:3.13.18-slim", "FROM python:latest"), "DF-1"),
    (("COPY prompts/ prompts/", "COPY . ."), None),  # copiar todo después de pip no rompe DF-2: lo cuida el .dockerignore
    (('"--host", "0.0.0.0", ', ""), "DF-3"),
    (("USER app", "USER root"), "DF-4"),
    (("ENV PYTHONDONTWRITEBYTECODE=1", "ENV GEMINI_API_KEY=x PYTHONDONTWRITEBYTECODE=1"), "DF-5"),
])
def test_cada_regla_detecta_su_error(cambio, regla):
    r = resultados(DOCKERFILE.replace(*cambio))
    fallan = [k for k, ok in r.items() if not ok]
    assert fallan == ([regla] if regla else [])


def test_copiar_el_codigo_antes_de_instalar_rompe_df2():
    texto = DOCKERFILE.replace("COPY requirements.txt .", "COPY . .\nCOPY requirements.txt .")
    assert resultados(texto)["DF-2"] is False


def test_sin_healthcheck_rompe_df7():
    inicio = DOCKERFILE.index("HEALTHCHECK")
    fin = DOCKERFILE.index("CMD [")
    assert resultados(DOCKERFILE[:inicio] + DOCKERFILE[fin:])["DF-7"] is False


def test_el_dockerignore_deja_fuera_lo_sensible_y_el_entorno():
    lineas = set((RAIZ / ".dockerignore").read_text(encoding="utf-8").split())
    assert {".env", ".git", "venv", ".venv", "logs", "vectorstore"} <= lineas


def test_las_dependencias_de_ejecucion_no_traen_las_de_prueba():
    ejecucion = (RAIZ / "requirements.txt").read_text(encoding="utf-8")
    dev = (RAIZ / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "pytest" not in ejecucion and dev.startswith("-r requirements.txt")
    assert "fastapi==" in ejecucion and "uvicorn==" in ejecucion and "pytest==" in dev
