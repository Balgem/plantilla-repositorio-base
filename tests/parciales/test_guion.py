"""Pruebas parciales de medir_guion.py (Gate 3): cada regla sobre el guion real y sobre un fallo provocado."""
import re

import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))


def test_el_guion_del_proyecto_cumple_las_reglas_baratas():
    for regla in (m.secciones_y_tiempo, m.palabras_por_seccion, m.identificadores, m.riesgos_mayores,
                  m.tecnologias, m.diapositivas, m.demo_coincide, m.pendientes_y_secretos):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_que_no_cabe_en_su_tiempo_falla():
    largo = TEXTO.replace("## 2. Arquitectura", "Otra frase de relleno. " * 12 + "\n\n## 2. Arquitectura")
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok and "problema" in evidencia


def test_un_tiempo_que_no_suma_ocho_falla():
    ok, evidencia = m.secciones_y_tiempo(TEXTO.replace("## 2. Arquitectura (2 min)", "## 2. Arquitectura (3 min)"))
    assert not ok and "9" in evidencia


def test_una_seccion_fuera_de_orden_falla():
    a, b = "## 1. Problema (1 min)", "## 5. Cierre (1 min)"
    ok, evidencia = m.secciones_y_tiempo(TEXTO.replace(a, "@@").replace(b, a).replace("@@", b))
    assert not ok and "orden" in evidencia


def test_un_identificador_que_no_existe_falla():
    ok, evidencia = m.identificadores(TEXTO.replace("(D-13)", "(D-99)"))
    assert not ok and "D-99 no existe" in evidencia


def test_un_codigo_de_otra_cosa_no_se_lee_como_identificador():
    """CA-04, RF-03, MP-09 o H-05 no son decisiones ni riesgos: sin los límites de palabra, CA-04 era A-04."""
    assert m.citados("CA-04, RF-03, MP-09, H-05 y PASO-1") == set()


def test_riesgos_sin_los_de_mayor_residual_falla():
    ok, evidencia = m.riesgos_mayores(TEXTO.replace("R-06", "R-02"))
    assert not ok and "R-06" in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok and f"dice {DICE} pruebas y hay {DICE + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    assert not m.cifras("Un guion sin numeros.")[0]


def test_una_tecnologia_que_no_esta_en_el_codigo_falla():
    ok, evidencia = m.tecnologias(TEXTO + "\nLa cola de mensajes usa Redis.\n")
    assert not ok and "Redis" in evidencia


def test_el_entorno_virtual_no_cuenta_como_codigo_del_proyecto():
    assert not any({"venv", ".venv"} & set(r.parts) for r in m.archivos_de_codigo())


def test_demasiadas_diapositivas_falla():
    filas = "".join(f"| {n} | Cierre | Otra |\n" for n in range(7, 10))
    ok, evidencia = m.diapositivas(TEXTO.rstrip() + "\n" + filas)
    assert not ok and "9 diapositivas" in evidencia


def test_un_paso_de_la_demo_que_no_coincide_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("PASO-4 Su link cuenta la visita", "PASO-4 Otra cosa"))
    assert not ok and "PASO-4" in evidencia


def test_un_paso_de_menos_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("- PASO-7 El reporte espera a una persona\n", ""))
    assert not ok and "6 pasos" in evidencia


def test_un_guion_sin_pasos_no_pasa_en_vacio():
    ok, evidencia = m.demo_coincide(re.sub(r"^- PASO-\d+ .*$", "- algo", TEXTO, flags=re.M))
    assert not ok and "no lista pasos" in evidencia


def test_la_demo_ignora_tildes_y_mayusculas_del_titulo():
    assert m.demo_coincide(TEXTO.replace("PASO-6 Una limitación a la vista", "PASO-6 una limitacion a la VISTA"))[0]


def test_todo_en_espanol_no_es_un_pendiente():
    assert m.pendientes_y_secretos("Todo corre en modo simulado y todo se prueba.")[0]
    assert not m.pendientes_y_secretos("TODO: escribir el cierre")[0]
    assert not m.pendientes_y_secretos("[COMPLETAR] qué haría con una semana más")[0]


def test_una_clave_en_el_guion_falla_sin_mostrarla():
    clave = "AIza" + "B" * 35
    ok, evidencia = m.pendientes_y_secretos(TEXTO + f"\nGEMINI_API_KEY={clave}\n")
    assert not ok and clave not in evidencia
