"""Pruebas parciales de la prueba de transferencia (Bloque 45), con datos de ejemplo: los reales se anotan
después de cada sesión y estas pruebas no deben depender de ellos."""
import pytest

import registrar_transferencia as reg
import transferencia as t
import verificar_transferencia as v

PASADAS = [{"numero": 1, "lector": "X", "minutos": 34, "preguntas_al_autor": 1, "llego_a_respuesta": True},
           {"numero": 2, "lector": "Y", "minutos": 19, "preguntas_al_autor": 0, "llego_a_respuesta": True}]
OBS = [
    {"id": "T-01", "pasada": 1, "momento": "arrancar", "que_paso": "a", "pregunto": True,
     "causa": "documentacion", "arreglo": "b", "verificacion": ("README.md", "Instalación"), "estado": "resuelta"},
    {"id": "T-02", "pasada": 1, "momento": "preguntar", "que_paso": "c", "pregunto": False,
     "causa": "producto", "arreglo": "d", "ref": "E-18", "estado": "declarada"},
]


@pytest.fixture
def datos(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [dict(p) for p in PASADAS])
    monkeypatch.setattr(t, "OBSERVACIONES", [dict(o) for o in OBS])


def test_la_meta_exige_tiempo_y_cero_preguntas():
    buena = {"llego_a_respuesta": True, "minutos": 30, "preguntas_al_autor": 0}
    assert reg.cumple(buena)
    assert not reg.cumple({**buena, "minutos": 31})
    assert not reg.cumple({**buena, "preguntas_al_autor": 1})
    assert not reg.cumple({**buena, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden_y_una_de_mas_se_detecta(datos):
    assert v.preguntas_coherentes()[0]
    t.PASADAS[0]["preguntas_al_autor"] = 5
    ok, evidencia = v.preguntas_coherentes()
    assert not ok and "pasada 1" in evidencia


def test_un_producto_sin_limitacion_no_pasa(datos):
    t.OBSERVACIONES[1]["ref"] = "pendiente"
    ok, evidencia = v.productos_declarados()
    assert not ok and "T-02" in evidencia


def test_la_huella_cambia_si_cambia_una_observacion_o_la_meta(datos, monkeypatch):
    antes = reg.huella()
    t.OBSERVACIONES[0]["que_paso"] = "otra cosa"
    assert reg.huella() != antes
    despues = reg.huella()
    monkeypatch.setattr(t, "META", {"minutos": 45, "preguntas": 0})
    assert reg.huella() != despues


def test_sin_pasadas_dice_que_falta_la_prueba_y_no_se_cae(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [])
    monkeypatch.setattr(t, "OBSERVACIONES", [])
    for regla in (v.estructura, v.meta_cumplida, v.preguntas_coherentes, v.arreglos_aplicados, v.productos_declarados):
        ok, evidencia = regla()
        assert not ok and isinstance(evidencia, str)


def test_un_arreglo_escrito_a_mano_en_api_md_no_cuenta(datos, monkeypatch):
    t.OBSERVACIONES[0]["verificacion"] = ("docs/api.md", "Referencia de la API")
    assert v.arreglos_aplicados()[0]
    monkeypatch.setattr(v, "texto_generado", lambda: "otra cosa")
    ok, evidencia = v.arreglos_aplicados()
    assert not ok and "a mano" in evidencia
