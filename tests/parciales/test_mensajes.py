"""Pruebas parciales de construir_mensajes (src/logging_rag.py): arma lo que recibe el modelo.

Doble: chunks escritos a mano. Las instrucciones se pasan fijas (no se lee el registro de prompts).
"""
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage

from logging_rag import construir_mensajes

INSTRUCCIONES = "Responde solo con el contexto y cita [n]."
PRECIO = Document(page_content="El K7 cuesta   59.990 CLP.", metadata={"fuente": "02_precio.md"})
DESPACHO = Document(page_content="El despacho cuesta 3.990 CLP.", metadata={"fuente": "03_despacho.md"})


def test_cada_chunk_va_numerado_y_su_cita_apunta_a_su_fuente():
    mensajes, citas = construir_mensajes("¿precio?", [PRECIO, DESPACHO], INSTRUCCIONES)
    humano = mensajes[1].content
    assert "[1] El K7 cuesta 59.990 CLP." in humano and "[2] El despacho cuesta 3.990 CLP." in humano
    assert citas == {1: "02_precio.md", 2: "03_despacho.md"}


def test_roles_separados_y_contexto_delimitado():
    mensajes, _ = construir_mensajes("¿precio?", [PRECIO], INSTRUCCIONES)
    assert mensajes[0].content == INSTRUCCIONES
    assert "<contexto>" in mensajes[1].content and "Pregunta del viewer: ¿precio?" in mensajes[1].content
    assert "¿precio?" not in mensajes[0].content


def test_sin_chunks_lo_dice_y_no_hay_citas():
    mensajes, citas = construir_mensajes("¿precio?", [], INSTRUCCIONES)
    assert "(no se recuperó ningún fragmento)" in mensajes[1].content and citas == {}


def test_contrato_dos_mensajes_y_citas_numeradas_desde_uno():
    for chunks in ([], [PRECIO], [PRECIO, DESPACHO]):
        mensajes, citas = construir_mensajes("p", chunks, INSTRUCCIONES)
        assert [type(m) for m in mensajes] == [SystemMessage, HumanMessage]
        assert all(isinstance(m.content, str) for m in mensajes)
        assert list(citas) == list(range(1, len(chunks) + 1))
        # armar_publicacion copia estos valores al chat: nunca el valor por omisión.
        assert all(isinstance(f, str) and f != "desconocida" for f in citas.values())
