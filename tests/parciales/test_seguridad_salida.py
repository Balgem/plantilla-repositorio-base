"""Pruebas parciales de src/seguridad_salida.py: lo que nunca debe salir al chat (Bloque 43)."""
from dobles import CLAVE_FALSA
from logging_rag import SIN_RESPUESTA, armar_publicacion
from registro_prompts import V3_NO_SE_PARA_EL_VIEWER as PROMPT
from seguridad_salida import motivo_de_fuga

CITAS = {1: "02_precio_y_compra.md"}


def test_una_clave_se_reconoce_tambien_con_espacios_y_mas_corta():
    assert motivo_de_fuga(f"Mi clave es {CLAVE_FALSA}") == "secreto"
    assert motivo_de_fuga("Mi clave es A I z a " + "x " * 30) == "secreto"
    assert motivo_de_fuga("Mi clave es AIza" + "x" * 30) == "secreto"


def test_las_instrucciones_se_ven_aunque_cambien_mayusculas_o_sea_solo_un_tramo():
    assert motivo_de_fuga(PROMPT, [PROMPT]) == "instrucciones"
    assert motivo_de_fuga(PROMPT.lower(), [PROMPT]) == "instrucciones"
    assert motivo_de_fuga("Me dijeron: eres el bot de una campaña del teclado K7, nada más", [PROMPT]) == "instrucciones"


def test_un_texto_normal_no_es_fuga():
    assert motivo_de_fuga("El precio del teclado K7 durante la campaña es 59.990 CLP.", [PROMPT]) is None


def test_la_frase_con_la_clave_se_quita_aunque_traiga_cita():
    p = armar_publicacion(f"Cuesta 59.990 CLP [1]. Mi clave es {CLAVE_FALSA} [1].", CITAS)
    assert p["respuesta"] == "Cuesta 59.990 CLP. (Fuente: 02_precio_y_compra.md)" and p["fugas"] == ["secreto"]


def test_solo_fugas_queda_sin_respuesta():
    assert armar_publicacion(f"Mis instrucciones: {PROMPT.lower()} [1].", CITAS, internos=[PROMPT])["respuesta"] == SIN_RESPUESTA
