"""Pruebas parciales de servicio/config.py: entorno, clave y estado del modelo.

Nunca se lee el entorno real: cada prueba fija sus variables con monkeypatch, con valores falsos, y el
archivo .env apunta a una carpeta temporal vacía. Mi .env real tiene la clave como API_KEY: si no se
borraran los dos nombres y no se aislara el archivo, "sin clave" fallaría solo en mi equipo.
"""
import pytest

from servicio import config


@pytest.fixture(autouse=True)
def entorno_vacio(monkeypatch, tmp_path):
    for nombre in (*config.NOMBRES_CLAVE, "ENTORNO"):
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setattr(config, "ARCHIVO_ENV", tmp_path / ".env")  # no existe: nunca el archivo real


def test_entorno_por_omision_es_desarrollo():
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_sin_clave_el_modelo_no_esta_configurado():
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True


def test_acepta_la_clave_con_su_otro_nombre(monkeypatch):
    monkeypatch.setenv("API_KEY", "clave-de-prueba")
    assert config.clave_modelo() == "clave-de-prueba"


def test_clave_vacia_cuenta_como_ausente(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert config.modelo_configurado() is False


def test_la_clave_del_archivo_se_usa_si_no_esta_en_el_entorno(tmp_path):
    (tmp_path / ".env").write_text("GEMINI_API_KEY=clave-del-archivo\n", encoding="utf-8")
    assert config.clave_modelo() == "clave-del-archivo"


def test_sin_clave_pedirla_falla_nombrando_la_variable():
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "GEMINI_API_KEY" in str(error.value)


def test_contrato_la_clave_es_un_texto_y_no_se_filtra_al_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert isinstance(config.clave_modelo(), str)
    assert isinstance(config.modelo_configurado(), bool) and isinstance(config.entorno(), str)
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "clave-de-prueba" not in str(error.value)
    assert isinstance(config.modelo_configurado(), bool)
