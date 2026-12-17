"""Pruebas parciales de rubrica_gate3.py y verificar_gate3.py. No ejecutan ninguna fuente: tardaría y
dependería del entorno. Prueban las funciones puras con resultados inventados."""
from pathlib import Path

import rubrica_gate3 as r
import verificar_gate3 as g


def perfectos():
    return {f: (5, 5) for f in g.FUENTES}


def test_los_pesos_suman_cien():
    assert sum(c["peso"] for c in r.CRITERIOS) == 100


def test_toda_fuente_de_la_rubrica_tiene_su_orden_y_viceversa():
    usadas = {f for c in r.CRITERIOS for f in c["fuentes"]} | {f for nc in r.NO_COMPENSABLES for f in nc["fuentes"]}
    assert usadas == set(g.FUENTES)


def test_cada_orden_apunta_a_un_archivo_que_existe():
    for nombre, (orden, _) in g.FUENTES.items():
        archivos = [a for a in orden[1:] if a.endswith(".py")]
        if orden[1:3] == ["-m", "pytest"] and nombre == "pytest":
            continue  # todo el proyecto
        assert archivos and all(Path(a).is_file() for a in archivos), nombre


def test_todo_perfecto_da_cien_y_aprueba():
    filas = g.puntuar(perfectos())
    puntaje = sum(p for _, p, _ in filas)
    assert puntaje == 100 and g.decidir(puntaje, g.no_compensables_que_fallan(perfectos()), [])[0] == "APRUEBA"


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1) / 2 and por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items() if f not in ("readme", "transferencia")}
    assert {c["id"]: p for c, p, _ in g.puntuar(resultados)}["C7"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_sin_evidencia_de_un_no_compensable_tambien_falla():
    resultados = perfectos()
    del resultados["secretos"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "sin evidencia" in fallan[0][1]
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]  # lo confirma el evaluador, no un programa
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_sin_docker_el_resultado_es_provisional_aunque_todo_pase():
    assert g.decidir(100.0, [], ["stack"])[0] == "PROVISIONAL"


def test_bajo_el_umbral_no_aprueba():
    assert g.decidir(59.9, [], [])[0] == "NO APRUEBA"


def test_la_nota_tiene_60_por_ciento_de_exigencia():
    assert g.nota(0) == 1.0 and g.nota(60) == 4.0 and g.nota(80) == 5.5 and g.nota(100) == 7.0


def test_leer_cifras_de_cada_forma_de_salida():
    assert g.leer_cifras("x\n6 de 7 comprobaciones cumplidas", 1) == (6, 7)
    assert g.leer_cifras("7 de 7 reglas cumplidas", 1) == (7, 8)  # falló después de contar
    assert g.leer_cifras("5 de 5 pasos cumplidos", 0) == (5, 5)
    assert g.leer_cifras("2 failed, 176 passed, 3 skipped", 1, es_pytest=True) == (176, 178)
    assert g.leer_cifras("Ficha verificada", 0) == (1, 1) and g.leer_cifras("", 1) == (0, 1)


def test_la_primera_causa_junta_las_lineas_con_sangria():
    salida = "PASA  A\nFALLA GUION-5 cifras -> dice 1 pruebas\n      y hay 2\nPASA  B\n"
    assert g.primera_causa(salida, 1) == "GUION-5 cifras -> dice 1 pruebas y hay 2"


def test_el_informe_dice_lo_que_no_demuestra_y_lo_que_falla():
    resultados = perfectos()
    resultados["transferencia"] = (1, 6)
    filas = g.puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    texto = g.informe("sin Docker", resultados, filas, puntaje, [], g.decidir(puntaje, [], ["stack"]),
                      {"transferencia": "TRA-2 pasadas -> falta la prueba"})
    assert "## Lo que este informe no demuestra" in texto and "| transferencia | TRA-2" in texto
    assert "PROVISIONAL" in texto


def test_docker_se_levanta_en_modo_simulado():
    assert g.SIMULADO["SERVICIO_SIMULADO"] == "1"
