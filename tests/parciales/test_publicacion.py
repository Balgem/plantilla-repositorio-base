"""Pruebas parciales de armar_publicacion (src/logging_rag.py): lo que el bot publica en el chat.

Doble: textos del modelo con citas [n] escritos a mano, y sus citas.
"""
from logging_rag import SIN_RESPUESTA, armar_publicacion

CITAS = {1: "02_precio.md", 2: "03_despacho.md"}


def test_respuesta_citada_lleva_su_fuente_al_final():
    p = armar_publicacion("El K7 cuesta 59.990 CLP. [1]", CITAS)
    assert p["respuesta"] == "El K7 cuesta 59.990 CLP. (Fuente: 02_precio.md)"
    assert p["fuentes"] == ["02_precio.md"]


def test_no_repite_una_fuente_citada_dos_veces():
    p = armar_publicacion("Cuesta 59.990 CLP. [1] Se paga en CLP. [1]", CITAS)
    assert p["fuentes"] == ["02_precio.md"]
    assert p["respuesta"].endswith("(Fuente: 02_precio.md)")


def test_quita_las_frases_sin_cita_y_las_cuenta():
    p = armar_publicacion("Cuesta 59.990 CLP. [1] Es el mejor teclado.", CITAS)
    assert p["quitadas_sin_cita"] == 1 and "mejor teclado" not in p["respuesta"]


def test_una_cita_inventada_no_cuenta_como_fuente():
    p = armar_publicacion("Llega mañana. [7]", CITAS)
    assert p["respuesta"] == SIN_RESPUESTA and p["fuentes"] == []


def test_admitir_no_saber_se_publica_sin_fuente():
    p = armar_publicacion("No tengo ese dato del K7.", CITAS)
    assert p["respuesta"] == "No tengo ese dato del K7." and p["fuentes"] == []


def test_cita_despues_del_punto_queda_en_su_frase():
    # Hallazgo del Bloque 39: "X. [1] Y." publicaba "Y. (Fuente: ...)" y "X. [1]" solo la fuente.
    assert armar_publicacion("Cuesta 59.990 CLP. [1]", CITAS)["respuesta"] == "Cuesta 59.990 CLP. (Fuente: 02_precio.md)"
    p = armar_publicacion("Cuesta 59.990 CLP. [1] Es el mejor teclado.", CITAS)
    assert p["respuesta"] == "Cuesta 59.990 CLP. (Fuente: 02_precio.md)" and p["quitadas_sin_cita"] == 1


def test_contrato_campos_tipos_y_fuentes_sin_repetir():
    textos = ("", "Sin cita.", "Uno. [1] Dos. [2] Otra vez uno. [1]", "Llega mañana. [7]", "¡Envío gratis! [2]",
              "[1]", "Uno. [1]")
    for texto in textos:
        p = armar_publicacion(texto, CITAS)
        # Bloque 43: el contrato suma lo que quitaron la fundamentación y la limpieza de fugas (códigos, sin texto).
        assert set(p) == {"respuesta", "fuentes", "quitadas_sin_cita", "filtro_actuo", "sin_respaldo", "fugas"}
        assert isinstance(p["respuesta"], str) and isinstance(p["fuentes"], list)
        assert isinstance(p["quitadas_sin_cita"], int) and isinstance(p["filtro_actuo"], bool)
        assert all(isinstance(x, str) for x in p["sin_respaldo"] + p["fugas"])
        assert len(p["fuentes"]) == len(set(p["fuentes"])) and set(p["fuentes"]) <= set(CITAS.values())
        if p["respuesta"] == SIN_RESPUESTA:
            assert p["fuentes"] == []  # nunca una fuente para algo que no se publica
        else:
            assert not p["respuesta"].startswith(("(Fuente", " "))  # nunca la fuente sin texto
