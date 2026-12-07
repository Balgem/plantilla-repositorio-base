"""Pruebas parciales de texto_de_salida (src/agente_con_herramientas.py): adapta lo que devuelve Gemini.

Gemini 3 devuelve .content como texto o como lista de partes: es el contrato entre el modelo y el
resto de la cadena. Doble: contenidos escritos a mano con las formas que entrega la librería.
"""
from agente_con_herramientas import texto_de_salida

PARTES = [{"type": "text", "text": "El K7 cuesta 59.990 CLP. [1]"}]
VARIAS = [{"type": "text", "text": "Hola. "}, {"type": "text", "text": "Chao."}]


def test_un_texto_queda_igual():
    assert texto_de_salida("El K7 cuesta 59.990 CLP. [1]") == "El K7 cuesta 59.990 CLP. [1]"


def test_una_lista_de_partes_se_une_en_un_texto():
    assert texto_de_salida(PARTES) == "El K7 cuesta 59.990 CLP. [1]"
    assert texto_de_salida(VARIAS) == "Hola. Chao."


def test_lista_vacia_es_texto_vacio():
    assert texto_de_salida([]) == ""


def test_contrato_siempre_texto_y_sin_restos_de_la_estructura():
    for contenido in ("", "hola", [], PARTES, VARIAS, [{"type": "thinking"}], ["suelto"]):
        texto = texto_de_salida(contenido)
        assert isinstance(texto, str)
        assert "'type'" not in texto and "{" not in texto  # nunca el diccionario impreso en el chat
