"""Pruebas de verificar_entrega.py que no necesitan Docker: el registro de la verificación cruzada,
los archivos citados y la regla de versiones."""
import verificar_entrega as v

CABECERA = """# Verificación cruzada del despliegue
Revisor: Ana
Repositorio revisado: bot-k7 (rama modulo-3)
Fecha: 2026-12-07
Se siguió únicamente: README.md

## Resultado por criterio
"""
CRITERIOS = "".join(f"- VC-{n} (criterio {n}): PASA - evidencia {n}\n" for n in range(1, 7))


def revisar(tmp_path, monkeypatch, texto):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "verificacion_cruzada.md").write_text(texto, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return v.revision_valida()


def test_registro_completo(tmp_path, monkeypatch):
    texto = CABECERA + CRITERIOS + "\n## Hallazgos\n- Hallazgo 1 (VC-2): falta un puerto.\n  Decisión: aceptado - se agregó.\n"
    assert revisar(tmp_path, monkeypatch, texto) == (True, "6 criterios y 1 hallazgos")


def test_sin_hallazgos_debe_decirlo(tmp_path, monkeypatch):
    ok, evidencia = revisar(tmp_path, monkeypatch, CABECERA + CRITERIOS)
    assert not ok and "Sin hallazgos" in evidencia
    (tmp_path / "docs" / "verificacion_cruzada.md").write_text(CABECERA + CRITERIOS + "\nSin hallazgos\n", encoding="utf-8")
    assert v.revision_valida()[0]


def test_falla_sin_hallazgo_y_decision_invalida(tmp_path, monkeypatch):
    texto = CABECERA + CRITERIOS.replace("VC-3 (criterio 3): PASA", "VC-3 (criterio 3): FALLA") \
        + "- Hallazgo 1 (VC-2): algo.\n  Decisión: pendiente - luego.\n"
    ok, evidencia = revisar(tmp_path, monkeypatch, texto)
    assert not ok
    assert "VC-3 falla y no tiene hallazgo" in evidencia and "decision invalida: pendiente" in evidencia


def test_criterio_con_parentesis_vacios_o_sin_resultado(tmp_path, monkeypatch):
    texto = CABECERA + CRITERIOS.replace("- VC-1 (criterio 1): PASA - evidencia 1\n", "") + "Sin hallazgos\n"
    ok, evidencia = revisar(tmp_path, monkeypatch, texto)
    assert not ok and "VC-1 sin resultado PASA o FALLA" in evidencia


def test_archivos_citados_ignora_urls_y_env():
    readme = "Copia `.env.example` a `.env`. Corre `python3 verificar_stack.py` y abre https://x.cl/docs/a.md"
    assert v.archivos_citados(readme) == [".env.example", "verificar_stack.py"]


def test_imagen_sin_etiqueta_cuenta_como_latest():
    assert v.sin_etiqueta_o_latest("bot-k7/api")
    assert v.sin_etiqueta_o_latest("bot-k7/api:latest")
    assert v.sin_etiqueta_o_latest("localhost:5000/bot")  # el ":" del puerto no es una etiqueta
    assert not v.sin_etiqueta_o_latest("bot-k7/api:0.3")
