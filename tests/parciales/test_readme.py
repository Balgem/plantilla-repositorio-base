"""Pruebas parciales de verificar_readme.py y probar_en_frio.py (Bloque 44): reciben texto, no ejecutan nada."""
import probar_en_frio as frio
import verificar_readme as v

BASE = """# Proyecto

## Requisitos
x
## Instalación
x
## Configuración
x
## Cómo arrancar
x
## Cómo comprobar
x
## Pruebas
x
## Decisiones técnicas
x
## Limitaciones
x
## Estructura del repositorio
x
## Problemas frecuentes
x
"""


def test_secciones_completas_pasan():
    ok, _ = v.secciones_presentes(BASE)
    assert ok


def test_secciones_dice_cuales_faltan():
    ok, evidencia = v.secciones_presentes(BASE.replace("## Decisiones técnicas\nx\n", ""))
    assert not ok and "Decisiones" in evidencia


def test_normal_ignora_tildes_y_mayusculas():
    assert v.normal("Cómo ARRANCAR") == "como arrancar"


def test_ruta_inexistente_se_nombra():
    ok, evidencia = v.rutas_validas("Mira `docs/no_existe.md`.")
    assert not ok and "docs/no_existe.md" in evidencia


def test_un_archivo_que_el_servicio_crea_en_una_carpeta_ignorada_no_tiene_que_estar_en_git():
    ok, evidencia = v.rutas_validas("El CRM: `logs/crm_simulado.json`; la ficha: `docs/ficha_diseno_funcional.md`.")
    assert ok, evidencia


def test_un_archivo_en_logs_que_git_no_ignora_igual_se_revisa(monkeypatch):
    monkeypatch.setattr(v, "ignorada_por_git", lambda ruta: False)
    ok, evidencia = v.rutas_validas("Mira `logs/no_existe.md`.")
    assert not ok and "logs/no_existe.md" in evidencia


def test_sin_rutas_no_pasa_en_vacio():
    ok, _ = v.rutas_validas("Sin nada que citar.")
    assert not ok


def test_una_imagen_de_docker_no_es_una_ruta():
    ok, evidencia = v.rutas_validas("La imagen `bot-k7/api:0.3`, el archivo `compose.yaml`.")
    assert ok, evidencia


def test_comando_a_archivo_inexistente_falla_tambien_con_variables_delante():
    ok, evidencia = v.comandos_validos("```\nSERVICIO_SIMULADO=1 python no_existe.py\n```")
    assert not ok and "no_existe.py" in evidencia


def test_secreto_en_el_readme_se_detecta():
    ok, _ = v.sin_secretos("GEMINI_API_KEY=abcdefgh1234")
    assert not ok


def test_contrato_cada_regla_devuelve_si_cumple_y_su_evidencia():
    for regla in (v.secciones_presentes, v.comandos_validos, v.rutas_validas, v.sin_secretos):
        ok, evidencia = regla(BASE)
        assert isinstance(ok, bool) and isinstance(evidencia, str) and evidencia


def test_la_prueba_en_frio_lee_el_entorno_virtual_y_el_arranque_del_readme():
    assert frio.nombre_del_venv(["python3 -m venv venv", "pip install -r requirements-dev.txt"]) == "venv"
    assert frio.con_exec("SERVICIO_SIMULADO=1 python -m uvicorn x:app --port 8001") == \
        "SERVICIO_SIMULADO=1 exec python -m uvicorn x:app --port 8001"
    assert frio.con_exec("python -m uvicorn x:app") == "exec python -m uvicorn x:app"
