"""Pruebas de contar_friccion.py (Bloque 44): las dos trampas del script de la lección."""
import contar_friccion as cf


def test_una_fila_con_un_pipe_dentro_se_avisa_y_no_se_pierde_en_silencio(tmp_path):
    diario = tmp_path / "d.md"
    diario.write_text("| 1 | pip freeze | grep x | faltaba | Instalación |\n| 2 | a | b | Requisitos |\n",
                      encoding="utf-8")
    filas, rotas = cf.leer_diario(diario)
    assert filas == ["Requisitos"] and rotas == ["línea 1: 5 celdas"]


def test_un_comentario_dentro_de_un_bloque_de_codigo_no_es_una_seccion(tmp_path):
    readme = tmp_path / "R.md"
    readme.write_text("# X\n\nuno\ndos\ntres\n\n```bash\n# Instalación\n```\n\n## Requisitos\n", encoding="utf-8")
    assert cf.falta_en(readme, "Instalación") and not cf.falta_en(readme, "Requisitos")


def test_la_seccion_se_compara_sin_tildes_ni_mayusculas(tmp_path):
    readme = tmp_path / "R.md"
    readme.write_text("# X\n\nuno\ndos\ntres\n\n## Instalación para desarrollo\n", encoding="utf-8")
    assert not cf.falta_en(readme, "instalacion")


def test_el_diario_del_repositorio_se_cuenta_entero():
    filas, rotas = cf.leer_diario()
    assert rotas == [] and len(filas) == 14
