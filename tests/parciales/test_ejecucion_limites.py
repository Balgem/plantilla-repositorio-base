"""EJE-4 de verificar_ejecucion.py con limitaciones declaradas, sin la composición: ee.correr se reemplaza."""
import pytest

pytest.importorskip("httpx2")
import verificar_ejecucion as v  # noqa: E402


def corrida(monkeypatch, fallan):
    ids = [e["id"] for e in v.ESCENARIOS]
    monkeypatch.setattr(v.ee, "correr", lambda: [{"id": i, "motivos": ["x"] if i in fallan else []} for i in ids])


def test_las_limitaciones_declaradas_cuentan_como_limite(monkeypatch):
    corrida(monkeypatch, {"E-06", "E-07", "E-18"})
    ok, evidencia = v.escenarios_cumplen()
    assert ok and "15 de 18" in evidencia and "3 limitacion(es)" in evidencia


def test_un_escenario_que_falla_sin_declararla_falla(monkeypatch):
    corrida(monkeypatch, {"E-06", "E-07", "E-18", "E-01"})
    ok, evidencia = v.escenarios_cumplen()
    assert not ok and "E-01" in evidencia and "E-06" not in evidencia


def test_una_limitacion_que_ya_no_ocurre_falla(monkeypatch):
    corrida(monkeypatch, {"E-06", "E-07"})
    ok, evidencia = v.escenarios_cumplen()
    assert not ok and "E-18" in evidencia and "vieja" in evidencia


def test_las_declaradas_son_las_del_bloque_45():
    assert v.limitaciones_declaradas() == {"E-06", "E-07", "E-18"}
