"""Pruebas parciales de las piezas simuladas (src/simulacion.py): embeddings y modelo sin red ni clave.

Con datos simulados la ejecución de extremo a extremo tiene que ser repetible Y tener sentido: una pregunta
por el precio debe quedar más cerca del fragmento del precio que de cualquier otro.
"""
import math

from simulacion import DIMENSION, embeddings_simulados

PRECIO = "El precio del teclado K7 durante la campaña es 59.990 CLP, con IVA incluido."
CAJA = "La caja del K7 trae el teclado, el cable USB-C a USB-A de 1,8 metros y un extractor."
DESPACHO = "El despacho del K7 cuesta 3.990 CLP y se paga aparte del precio del teclado."


def coseno(a, b):
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


def test_la_pregunta_queda_mas_cerca_del_fragmento_de_su_tema():
    e = embeddings_simulados()
    pregunta = e.embed_query("¿cuál es el precio del K7?")
    precio, caja = e.embed_documents([PRECIO, CAJA])
    assert coseno(pregunta, precio) > coseno(pregunta, caja)


def test_tildes_y_mayusculas_no_cambian_el_vector():
    e = embeddings_simulados()
    assert e.embed_query("¿CUÁNTO cuesta el DESPACHO?") == e.embed_query("cuanto cuesta el despacho")


def test_cuesta_y_precio_hablan_de_lo_mismo():
    # "¿cuánto cuesta el K7?" debe encontrar "El precio del teclado K7...": los embeddings de Gemini lo saben.
    e = embeddings_simulados()
    assert coseno(e.embed_query("¿cuánto cuesta?"), e.embed_query("el precio")) == 1.0


def test_sin_palabras_en_comun_no_hay_parecido():
    e = embeddings_simulados()
    assert coseno(e.embed_query("¿venden gift cards?"), e.embed_query(PRECIO)) == 0.0


def test_dos_palabras_distintas_no_comparten_posicion():
    # Con 768 posiciones, "cuest" caía en la misma que "https": "¿cuánto cuesta?" traía el fragmento del link.
    e = embeddings_simulados()
    assert coseno(e.embed_query("cuesta"), e.embed_query("https://ejemplo.cl/r/k7")) == 0.0


def test_contrato_vectores_del_largo_fijo_repetibles_y_de_numeros():
    e = embeddings_simulados()
    for texto in ("", "hola", PRECIO, DESPACHO, "¿?"):
        v = e.embed_query(texto)
        assert len(v) == DIMENSION and all(isinstance(x, float) for x in v)
        assert v == e.embed_query(texto) == e.embed_documents([texto])[0]  # mismo texto, mismo vector


# --- El modelo simulado ---

from langchain_core.documents import Document  # noqa: E402
from langchain_core.messages import HumanMessage, SystemMessage  # noqa: E402

from logging_rag import construir_mensajes  # noqa: E402
from simulacion import modelo_simulado  # noqa: E402

DESPACHO_CHUNK = Document(page_content="# Despacho del K7\n\nEl despacho del K7 llega a todo Chile.\n\n"
                                       "El despacho del K7 cuesta 3.990 CLP y se paga aparte.",
                          metadata={"fuente": "03_despacho.md"})
FAQ_CHUNK = Document(page_content="¿El K7 funciona en Mac? Sí. El K7 funciona en Windows, macOS y Linux.",
                     metadata={"fuente": "05_preguntas_frecuentes.md"})


VOCABULARIO = "precio teclado despacho cuesta llega Chile funciona Mac macOS Windows Linux sirve jugar"


def responder(pregunta, chunks, vocabulario=VOCABULARIO):
    mensajes, _ = construir_mensajes(pregunta, chunks, "Responde solo con el contexto y cita [n].")
    return modelo_simulado(vocabulario).invoke(mensajes).content


def test_responde_con_la_frase_del_fragmento_que_contesta_la_pregunta():
    assert responder("¿cuánto cuesta el despacho?", [DESPACHO_CHUNK]) == "El despacho del K7 cuesta 3.990 CLP y se paga aparte [1]."


def test_no_responde_con_la_pregunta_de_una_pregunta_frecuente():
    assert "macOS" in responder("¿funciona en Mac?", [FAQ_CHUNK])


def test_mac_y_macos_cuentan_como_la_misma_palabra():
    # "mac" (3 letras) y "macos" son raíces distintas: la frase con "macOS" no se reconocía como respuesta.
    assert "macOS" in responder("¿sirve en un Mac?", [FAQ_CHUNK])


def test_sin_contexto_dice_que_no_tiene_el_dato():
    assert responder("¿venden gift cards?", []) == "No tengo ese dato del K7."


def test_si_ninguna_frase_tiene_que_ver_con_la_pregunta_admite_no_saber():
    # Gemini decide si el contexto alcanza; el modelo simulado lo imita: sin ninguna palabra en común, no responde.
    assert responder("¿venden gift cards?", [DESPACHO_CHUNK]) == "No tengo ese dato del K7."


PRECIO_CHUNK = Document(page_content="# Precio y compra del K7\n\nEl precio del teclado K7 es 59.990 CLP.",
                        metadata={"fuente": "02_precio_y_compra.md"})


def test_si_preguntan_por_algo_que_ningun_documento_nombra_admite_no_saber():
    # "mouse" no aparece en ningún documento: el bot no puede saber su precio, aunque comparta "precio".
    assert responder("¿cuánto cuesta el mouse M3?", [PRECIO_CHUNK]) == "No tengo ese dato del K7."
    assert responder("¿cuánto cuesta el K7?", [PRECIO_CHUNK]) == "El precio del teclado K7 es 59.990 CLP [1]."
    assert "macOS" in responder("¿sirve en un Mac?", [FAQ_CHUNK])  # "sirve" sí está en el corpus


def test_contrato_el_modelo_devuelve_texto_con_cita_o_admite_no_saber():
    for pregunta, chunks in (("p", []), ("¿cuánto cuesta el despacho?", [DESPACHO_CHUNK]), ("mac", [FAQ_CHUNK])):
        texto = responder(pregunta, chunks)
        assert isinstance(texto, str) and texto
        assert texto == "No tengo ese dato del K7." or texto.endswith(" [1].")
    assert [type(m) for m in construir_mensajes("p", [], "x")[0]] == [SystemMessage, HumanMessage]
