"""Pruebas parciales de src/privacidad.py: lo que se puede guardar de un mensaje de un viewer.

La clave de las huellas la fija tests/conftest.py (una falsa); nunca se crea logs/.clave_huellas.
"""
from privacidad import LINK_OFICIAL, contiene_pii, huella, redactar


def test_detecta_y_redacta_un_correo_y_un_telefono():
    texto = "escríbeme a ana@correo.cl o al +56 9 1234 5678"
    assert contiene_pii(texto) == ["correo", "telefono"]
    assert redactar(texto) == "escríbeme a [correo] o al [telefono]"


def test_un_precio_no_es_un_telefono():
    assert contiene_pii("el K7 cuesta 59.990 CLP y el despacho 3.990") == []


def test_el_link_oficial_no_se_redacta():
    assert redactar(f"cómpralo en {LINK_OFICIAL}") == f"cómpralo en {LINK_OFICIAL}"


def test_la_huella_es_estable_y_no_revela_el_texto():
    assert huella("ana@correo.cl") == huella("ana@correo.cl") != huella("otro@correo.cl")
    assert "ana" not in huella("ana@correo.cl")


def test_contrato_tipos_y_el_dato_nunca_sobrevive_a_redactar():
    for texto in ("", "hola", "ana@correo.cl", "12.345.678-9", "+56 9 1234 5678", "ver tienda.com/k7"):
        tipos = contiene_pii(texto)
        assert isinstance(tipos, list) and all(isinstance(t, str) for t in tipos)
        redactado = redactar(texto)
        assert isinstance(redactado, str) and contiene_pii(redactado) == []
        h = huella(texto)
        assert isinstance(h, str) and len(h) == 12
