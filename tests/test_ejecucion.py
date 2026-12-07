"""Pruebas de verificar_ejecucion.py que no necesitan la composición: la lectura de la bitácora."""
import verificar_ejecucion as ve

CABECERA = "# Bitácora\n\n| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |\n|---|---|---|---|---|---|---|\n"


def revisar(tmp_path, monkeypatch, filas):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "bitacora_ajustes.md").write_text(CABECERA + filas, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return ve.bitacora_completa()


def test_bitacora_con_una_mejora_conservada(tmp_path, monkeypatch):
    filas = "| 1 | E-04 | configuración | x | 9 de 12 | 11 de 12 | conservar |\n| 2 | E-09 | configuración | y | 11 de 12 | 10 de 12 | descartar |\n"
    assert revisar(tmp_path, monkeypatch, filas) == (True, "2 iteraciones, 1 con mejora conservada")


def test_agregar_escenarios_no_cuenta_como_mejora(tmp_path, monkeypatch):
    filas = "| 1 | E-04 | x | y | 9 de 12 | 9 de 12 | conservar |\n| 2 | controles | escenarios | z | 9 de 12 | 11 de 14 | conservar |\n"
    ok, evidencia = revisar(tmp_path, monkeypatch, filas)
    assert not ok and "ninguna iteracion conservada mejoró" in evidencia


def test_cifras_y_decisiones_mal_escritas(tmp_path, monkeypatch):
    filas = "| 1 | E-04 | x | y | 9 casos | 11 de 12 | conservar |\n| 2 | E-07 | x | y | 9 de 12 | 10 de 12 | quizás |\n"
    ok, evidencia = revisar(tmp_path, monkeypatch, filas)
    assert not ok and 'iteracion 1: Antes y Después' in evidencia and "iteracion 2: Decisión" in evidencia


def test_una_fila_con_una_columna_de_mas_no_desaparece_en_silencio(tmp_path, monkeypatch):
    filas = "| 1 | E-04 | x | y | 9 de 12 | 11 de 12 | conservar |\n| 2 | E-07 | x | y | z | 11 de 12 | 12 de 12 | conservar |\n"
    ok, evidencia = revisar(tmp_path, monkeypatch, filas)
    assert not ok and "filas sin 7 celdas: ['2 (8 celdas)']" in evidencia


def test_la_bitacora_del_repositorio_esta_bien_escrita():
    assert ve.bitacora_completa()[0]
