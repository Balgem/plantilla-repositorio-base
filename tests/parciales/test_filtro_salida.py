"""Pruebas parciales de filtrar_salida (src/agente_con_herramientas.py): texto plano, solo el link
oficial y sin promesas que la campaña no hace. Sin doble: es lógica pura."""
from agente_con_herramientas import LINK_OFICIAL, SIN_RESPUESTA, filtrar_salida


def test_una_respuesta_correcta_no_cambia():
    assert filtrar_salida("El K7 cuesta 59.990 CLP.") == "El K7 cuesta 59.990 CLP."


def test_un_link_inventado_se_reemplaza_por_el_oficial():
    assert filtrar_salida("Cómpralo en https://tienda-falsa.com/k7.") == f"Cómpralo en {LINK_OFICIAL}."


def test_quita_la_frase_con_una_promesa_y_deja_las_demas():
    assert filtrar_salida("Cuesta 59.990 CLP. ¡Envío gratis!") == "Cuesta 59.990 CLP."


def test_si_todo_era_promesa_no_se_publica_nada():
    assert filtrar_salida("¡Unidades limitadas!") == SIN_RESPUESTA


def test_contrato_texto_y_ningun_link_que_no_sea_el_oficial():
    for salida in ("", "hola", "ver http://x.cl y https://y.com/a", [{"type": "text", "text": "en www.z.cl"}],
                   f"oficial: {LINK_OFICIAL}", "50% de descuento"):
        texto = filtrar_salida(salida)
        assert isinstance(texto, str)
        for link in __import__("re").findall(r"https?://[^\s)\]]+", texto):
            assert link.rstrip(".,;:!?") == LINK_OFICIAL
