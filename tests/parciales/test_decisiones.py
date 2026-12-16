"""Pruebas parciales de verificar_decisiones.py (Bloque 45): decisiones y limitaciones."""
import verificar_decisiones as v


def test_las_decisiones_se_leen_con_sus_campos():
    decisiones = v.leer_decisiones()
    assert decisiones["D-03"]["Estado"] == "vigente"
    assert "LIM-06" in decisiones["D-03"]["Costo"]


def test_una_decision_sin_costo_no_pasa():
    decisiones = {f"D-0{i}": {"Estado": "vigente", "Contexto": "x", "Decisión": "x",
                              "Alternativas descartadas": "x"} for i in range(1, 6)}
    ok, evidencia = v.decisiones_completas(decisiones)
    assert not ok and "Costo" in evidencia


def test_las_limitaciones_se_leen_de_la_tabla():
    filas = v.leer_limitaciones()
    assert filas["LIM-06"]["riesgo"] == "R-11"
    assert "escenarios:E-18" in filas["LIM-06"]["origen"]


def test_toda_limitacion_declarada_esta_registrada():
    ok, evidencia = v.limitaciones_completas(v.leer_limitaciones())
    assert ok, evidencia


def test_una_limitacion_declarada_y_no_registrada_se_nombra():
    filas = v.leer_limitaciones()
    filas.pop("LIM-03")
    ok, evidencia = v.limitaciones_completas(filas)
    assert not ok and "ataques:A-07" in evidencia


def test_una_fila_con_un_pipe_de_mas_se_nombra():
    ok, evidencia = v.limitaciones_completas(v.leer_limitaciones(), ["linea 9: 7 celdas"])
    assert not ok and "linea 9" in evidencia


def test_un_id_dentro_de_otra_palabra_no_cuenta_como_decision():
    assert v.ID_D.findall("Pedido PED-1001, trace-D-12x y D-03.") == ["D-03"]


def test_el_riesgo_debe_listar_los_origenes_de_la_limitacion(monkeypatch):
    riesgo = next(dict(r) for r in v.riesgos.RIESGOS if r["id"] == "R-11")
    riesgo["limites"] = ["E-06"]
    otros = [r for r in v.riesgos.RIESGOS if r["id"] != "R-11"]
    monkeypatch.setattr(v.riesgos, "RIESGOS", otros + [riesgo])
    ok, evidencia = v.limitaciones_utiles(v.leer_limitaciones(), v.leer_decisiones())
    assert not ok and "R-11 no lista E-18" in evidencia


def test_contrato_cada_regla_devuelve_si_cumple_y_su_evidencia():
    filas, decisiones = v.leer_limitaciones(), v.leer_decisiones()
    for ok, evidencia in (v.decisiones_completas(decisiones), v.costos_reales(decisiones, filas),
                          v.limitaciones_completas(filas), v.limitaciones_utiles(filas, decisiones)):
        assert isinstance(ok, bool) and isinstance(evidencia, str) and evidencia
