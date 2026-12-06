"""Pruebas de ficha_datos.py, resumen_ficha.py y verificar_ficha_completa.py (Bloque 34)."""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import ficha_datos  # noqa: E402
import verificar_ficha_completa as vfc  # noqa: E402

PRACTICA = Path(__file__).with_name("ficha_practica.md")


def errores_de(ruta):
    ficha = ficha_datos.cargar(ruta)
    errores, _ = vfc.verificar_criterios(ficha)
    return errores + vfc.verificar_plan(ficha)


def test_la_ficha_del_proyecto_es_coherente():
    ficha = ficha_datos.cargar()
    assert vfc.verificar_pendientes(ficha) == []
    assert vfc.verificar_criterios(ficha) == ([], [])
    assert vfc.verificar_plan(ficha) == []
    assert vfc.verificar_revision() == []


def test_la_ficha_de_practica_da_los_4_errores_de_la_leccion():
    assert errores_de(PRACTICA) == [
        "RF-03 no tiene criterio de aceptacion",
        "los hitos suman 18.0 h y el tope es 16.0 h",
        "H4 no tiene criterio de aceptacion",
        "CA-06 no lo comprueba ningun hito",
    ]


def test_un_criterio_inexistente_en_un_hito_es_error(tmp_path):
    ruta = tmp_path / "ficha.md"
    ruta.write_text(PRACTICA.read_text(encoding="utf-8").replace(
        "Se comprueba con: pruebas manuales.", "Se comprueba con: CA-99."), encoding="utf-8")
    assert "H4 usa CA-99, que no existe" in errores_de(ruta)


def test_un_hito_mal_escrito_no_desaparece_sin_aviso(tmp_path):
    ruta = tmp_path / "ficha.md"
    ruta.write_text(PRACTICA.read_text(encoding="utf-8").replace("- H1 (3 h)", "- H1 (3 horas)"), encoding="utf-8")
    assert any("1 hito(s) no siguen el formato" in e for e in errores_de(ruta))


def test_horas_con_coma_decimal():
    hitos = {h["id"]: h["horas"] for h in ficha_datos.cargar()["hitos"]}
    assert hitos["H2"] == 4.5


VALIDO = "# Revisión\n\n- Hallazgo 1 (criterio 4): uno.\n{d1}\n\n- Hallazgo 2: dos.\n  Decisión: rechazado. Motivo: x.\n"


@pytest.mark.parametrize("linea, valida", [
    ("  Decisión: aceptado. Cambio: x.", True),
    (" Decisión: aceptado. Cambio: x.", False),
    ("    Decisión: aceptado. Cambio: x.", False),
    ("\tDecisión: aceptado. Cambio: x.", False),
    ("  Decision: aceptado. Cambio: x.", False),
    ("  Decisión: Aceptado. Cambio: x.", False),
])
def test_formato_de_la_decision(tmp_path, linea, valida):
    ruta = tmp_path / "revision.md"
    ruta.write_text(VALIDO.format(d1=linea), encoding="utf-8")
    assert (vfc.verificar_revision(ruta) == []) is valida


def test_decision_bajo_otro_hallazgo_no_cuenta(tmp_path):
    ruta = tmp_path / "revision.md"
    ruta.write_text("- Hallazgo 1: uno.\n- Hallazgo 2: dos.\n  Decisión: aceptado. Cambio: x.\n"
                    "  Decisión: rechazado. Motivo: y.\n", encoding="utf-8")
    assert vfc.verificar_revision(ruta)


def test_sin_registro_de_revision(tmp_path):
    assert vfc.verificar_revision(tmp_path / "no_existe.md")[0].startswith("falta")
