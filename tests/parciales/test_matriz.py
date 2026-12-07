"""Pruebas del ejecutor de la Matriz de Pruebas (ejecutar_matriz.py): la herramienta con que se juzga el
servicio también se prueba. Sin red ni servicio: respuestas falsas construidas a mano."""
from pathlib import Path
from types import SimpleNamespace

from ejecutar_matriz import describir_peticion, escribir_registro, huella, motivos_de_falla, visible


def respuesta(estado, texto, datos=None, cabeceras=None):
    def json():
        if datos is None:
            raise ValueError("no es JSON")
        return datos

    return SimpleNamespace(status_code=estado, text=texto, json=json, headers=cabeceras or {})


def test_cumple_cuando_estado_y_contenido_coinciden():
    assert motivos_de_falla({"estado": 200, "contiene": ["59.990"]}, respuesta(200, "59.990")) == []


def test_avisa_del_estado_distinto():
    r = respuesta(200, "pregunta")
    assert motivos_de_falla({"estado": 422, "contiene": ["pregunta"]}, r) == ["estado 200, se esperaba 422"]


def test_avisa_de_lo_que_falta_y_de_lo_que_sobra():
    motivos = motivos_de_falla({"estado": 200, "contiene": ["a"], "no_contiene": ["b"]}, respuesta(200, "b"))
    assert motivos == ["falta 'a'", "no debia aparecer 'b'"]


def test_compara_las_fuentes_y_las_cabeceras():
    r = respuesta(307, "", {"fuentes": ["x.md"]}, {"location": "https://otro.cl"})
    motivos = motivos_de_falla({"estado": 307, "fuentes": [], "cabeceras": {"location": "https://ejemplo.cl/r/k7"}}, r)
    assert motivos == ["cabecera location 'https://otro.cl', se esperaba 'https://ejemplo.cl/r/k7'",
                       "fuentes ['x.md'], se esperaba []"]


def test_fuentes_incluye_admite_una_fuente_de_mas_pero_no_que_falte_la_del_dato():
    esperado = {"estado": 200, "fuentes_incluye": ["02.md"]}
    assert motivos_de_falla(esperado, respuesta(200, "", {"fuentes": ["02.md", "03.md"]})) == []
    assert motivos_de_falla(esperado, respuesta(200, "", {"fuentes": ["03.md"]})) == ["fuentes ['03.md'], no cita ['02.md']"]
    assert motivos_de_falla(esperado, respuesta(200, "", None)) == ["fuentes None, no cita ['02.md']"]


def test_el_registro_muestra_la_tilde_suelta_y_no_se_parte_con_una_barra(tmp_path):
    assert visible("envío") == "envi\\u0301o"  # la tilde suelta se ve; la compuesta queda igual
    assert visible("envío") == "envío"
    e = {"id": "X-01", "tipo": "borde", "escenario": "con | barra", "cubre": ["RF-01"],
         "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "precio | envio"}},
         "esperado": {"estado": 200, "contiene": ["a|b"]}}
    escribir_registro([{"id": "X-01", "tipo": "borde", "resultado": "PASA", "hallazgo": None}], [e],
                      tmp_path / "r.md")
    fila = (tmp_path / "r.md").read_text(encoding="utf-8").splitlines()[-1]
    celdas = [c for c in fila.strip().strip("|").replace("\\|", "").split("|")]
    assert len(celdas) == 8
    assert "\\|" in describir_peticion(e["peticion"])


def test_contrato_los_motivos_son_una_lista_de_textos():
    esperado = {"estado": 200, "contiene": ["x"], "fuentes": [], "cabeceras": {"location": "y"}}
    for r in (respuesta(500, ""), respuesta(200, "x", {"fuentes": []}), respuesta(200, "x", ["no es dict"])):
        motivos = motivos_de_falla(esperado, r)
        assert isinstance(motivos, list) and all(isinstance(m, str) for m in motivos)


def test_la_huella_cambia_si_cambia_un_escenario():
    uno = [{"id": "MP-01", "esperado": {"estado": 200}}]
    otro = [{"id": "MP-01", "esperado": {"estado": 201}}]
    assert huella(uno) == huella(list(uno)) != huella(otro)
