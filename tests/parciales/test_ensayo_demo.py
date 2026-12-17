"""Pruebas parciales de ensayo_demo.py (Gate 3). No arrancan ningún servicio: prueban las funciones puras."""
import ensayo_demo as e


def paso(**cambios):
    return {**e.PASOS[1], **cambios}


def test_un_paso_con_la_respuesta_esperada_pasa():
    ok, _ = e.evaluar(paso(), 200, '{"respuesta":"59.990 (Fuente: 02_precio_y_compra.md)"}', 0.1)
    assert ok


def test_un_estado_distinto_falla():
    ok, evidencia = e.evaluar(paso(), 503, "59.990 02_precio_y_compra.md", 0.1)
    assert not ok and "503" in evidencia


def test_un_texto_ausente_falla():
    ok, evidencia = e.evaluar(paso(), 200, '{"respuesta":"59.990"}', 0.1)
    assert not ok and "02_precio_y_compra.md" in evidencia


def test_una_respuesta_lenta_falla():
    ok, evidencia = e.evaluar(paso(), 200, "59.990 02_precio_y_compra.md", 2.5)
    assert not ok and "2.5" in evidencia


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _, respuestas = e.ensayar(None)
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados) and respuestas == [None] * len(e.PASOS)


def test_hablar_mas_de_la_cuenta_no_cabe():
    assert not e.tiempo(habla=70, servicio=0.0)[0]
    assert e.tiempo(habla=40, servicio=0.0)[0]


def test_el_tiempo_cuenta_el_teclado_de_cada_paso():
    _, evidencia = e.tiempo(habla=0, servicio=0.0)
    assert f"{len(e.PASOS) * e.SEGUNDOS_POR_PASO} s de teclado" in evidencia


def test_lo_que_se_dice_en_la_demo_cabe_con_el_teclado():
    habla = sum(e.segundos_de_habla(p) for p in e.PASOS)
    assert e.tiempo(habla, servicio=0.0)[0]


def test_lo_que_cambia_en_cada_corrida_no_cambia_el_respaldo():
    a = e.estable('{"trace_id":"trace-1a2b3c4d","id":"reporte-1a2b3c4d","resumen":"K7 · 2026-12-16"}')
    b = e.estable('{"trace_id":"trace-9f8e7d6c","id":"reporte-9f8e7d6c","resumen":"K7 · 2027-01-02"}')
    assert a == b


def test_el_respaldo_trae_el_comando_de_la_defensa_contra_docker():
    texto = e.documento([[p["estado"], "x"] for p in e.PASOS])
    assert texto.count("curl ") >= len(e.PASOS) and "http://127.0.0.1:8001/r/ana_k7" in texto
    assert "SERVICIO_SIMULADO=1 docker compose up" in texto


def test_el_respaldo_no_repite_como_preparacion_lo_que_ya_se_hizo_en_vivo():
    texto = e.documento([[p["estado"], "x"] for p in e.PASOS])
    assert texto.count("/interesados") == 1  # PASO-3 lo hace; PASO-4 no lo vuelve a mostrar


def test_el_servicio_del_ensayo_no_ve_la_clave_ni_toca_los_datos_del_proyecto(tmp_path):
    entorno = e.entorno_del_servicio(tmp_path)
    assert entorno["GEMINI_API_KEY"] == "" and entorno["API_KEY"] == ""  # vacía: si falta, se lee del .env
    assert entorno["SERVICIO_SIMULADO"] == "1"
    assert all(entorno[v].startswith(str(tmp_path)) for v in ("CRM_ARCHIVO", "REPORTE_CHECKPOINTS"))


def test_con_url_no_se_escribe_el_respaldo(capsys):
    assert e.main(["--url", "http://127.0.0.1:9", "--respaldo"]) == 1
    assert "sin --url" in capsys.readouterr().out
