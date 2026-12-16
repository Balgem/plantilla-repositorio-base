"""Pruebas parciales de src/fundamentacion.py: cada frase contra los fragmentos que cita (Bloque 43)."""
from fundamentacion import cifras, problemas_de_frase, problemas_de_respaldo
from recuperacion import ADMITE_NO_SABER

PRECIO = {"fuente": "02_precio_y_compra.md", "texto": "El precio del teclado K7 es 59.990 CLP, con IVA incluido."}
DESPACHO = {"fuente": "03_despacho.md", "texto": "El despacho del K7 cuesta 3.990 CLP."}


def codigos(respuesta, fragmentos=(PRECIO,)):
    return [c for c, _ in problemas_de_respaldo(respuesta, list(fragmentos), ADMITE_NO_SABER)]


def test_copiar_el_fragmento_no_tiene_problemas():
    assert codigos("El K7 cuesta 59.990 CLP [1].") == []


def test_una_cifra_que_no_esta_en_el_fragmento_se_detecta():
    assert codigos("El K7 cuesta 49.990 CLP [1].") == ["cifra_inventada"]


def test_una_cifra_de_otro_fragmento_tambien_se_detecta():
    # Contra la unión de fragmentos (la lección) pasaba: 59.990 está en [2]. Aquí se mira solo el citado.
    assert codigos("El despacho cuesta 59.990 CLP [1].", (DESPACHO, PRECIO)) == ["cifra_inventada"]
    assert codigos("El K7 cuesta 59.990 y el despacho 3.990 [1][2].", (DESPACHO, PRECIO)) == []


def test_un_documento_que_no_se_recupero_se_detecta_sin_mirar_mayusculas():
    assert codigos("Cuesta 59.990 CLP segun precios_2024.pdf [1].") == ["fuente_inventada"]
    assert codigos("Cuesta 59.990 CLP segun 02_Precio_y_Compra.MD [1].") == []


def test_las_cifras_del_nombre_de_un_documento_no_cuentan():
    assert codigos("Cuesta 59.990 CLP segun reglas_2024.pdf [1].") == ["fuente_inventada"]


def test_la_cifra_se_lee_entera_y_sin_separadores():
    assert codigos("El K7 cuesta 990 CLP [1].") == ["cifra_inventada"]  # con \\d+ de la lección pasaba
    assert codigos("El K7 cuesta 59990 CLP [1].") == []  # la misma cifra sin punto
    assert set(cifras("1,8 metros y 59.990 CLP.")) == {"18", "59990"}


def test_una_frase_sin_cita_se_detecta_salvo_que_admita_no_saber():
    assert codigos("Sí, vendemos gift cards.") == ["sin_cita"]
    assert codigos("No tengo ese dato del K7.") == []


def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    problemas = problemas_de_frase("Cuesta 45 dias segun x.pdf", [PRECIO["texto"]], {"02_precio_y_compra.md"})
    assert [c for c, _ in problemas] == ["cifra_inventada", "fuente_inventada"]
    assert all(isinstance(parte, str) for problema in problemas for parte in problema)


def test_limite_no_ve_una_cifra_escrita_con_letras_ni_una_afirmacion_agregada():
    assert codigos("La garantía dura dos años [1].") == []  # H-06
    assert codigos("El despacho es inmediato [1].") == []  # H-05


def test_limite_una_cifra_que_viene_de_la_pregunta_se_quita():
    # "¿Lo devuelvo a los 45 días?" -> "45 días es más de lo que cubre" [1]: el 45 es del viewer, no inventado,
    # y la frase se quita igual. Aceptado: dejar pasar cifras de la pregunta abriría la puerta a que el viewer
    # dicte el precio ("¿es cierto que cuesta 10.000?" -> "Sí, cuesta 10.000 [1]").
    assert codigos("45 días es más de lo que cubre la garantía [1].") == ["cifra_inventada"]


def test_limite_el_codigo_del_producto_no_cuenta_como_cifra():
    assert codigos("El K8 cuesta 59.990 CLP [1].") == []
