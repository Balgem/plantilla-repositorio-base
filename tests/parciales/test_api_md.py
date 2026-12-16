"""Pruebas parciales de generar_api_md.py (Bloque 45): la referencia de la API generada."""
import generar_api_md as g


def test_curl_de_un_get():
    assert g.curl({"metodo": "GET", "ruta": "/salud"}) == "curl -s http://127.0.0.1:8001/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    orden = g.curl({"metodo": "POST", "ruta": "/consultas", "json": {"a": "é"}})
    assert "Content-Type: application/json" in orden and "'{\"a\": \"é\"}'" in orden


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 2, "maxLength": 500}) == "2 a 500 caracteres"
    assert "PED" in g.regla({"pattern": "^PED-\\d{4}$"})
    assert g.regla({}) == "sin restriccion"


def test_la_ruta_se_asocia_por_la_plantilla_de_openapi():
    spec = {"paths": {"/salud": {}, "/envios/{pedido_id}": {}}}
    assert g.ruta_de(spec, "/envios/PED-1001") == "/envios/{pedido_id}"
    assert g.ruta_de(spec, "/salud") == "/salud"
    assert g.ruta_de(spec, "/r/k7") is None


def test_el_trace_id_no_hace_distinto_el_documento():
    assert g.bloque_json({"trace_id": "trace-417370f0"}) == g.bloque_json({"trace_id": "trace-9a0b1c2d"})


def test_comprobar_detecta_un_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1


def test_comprobar_acepta_el_documento_nuevo(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "SALIDA", tmp_path / "api.md")
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0


def test_cada_estado_declarado_tiene_su_ejemplo():
    assert g.sin_ejemplos(g.app.openapi()) == []


def test_un_estado_sin_ejemplo_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", [e for e in g.EJEMPLOS if not e.get("sin_clave")])
    assert g.sin_ejemplos(g.app.openapi()) == ["POST /consultas (503)"]


def test_contrato_el_documento_es_texto_con_cada_operacion():
    texto = g.documento()
    assert isinstance(texto, str)
    assert "## GET /salud" in texto and "## POST /consultas" in texto and "## Formato de los errores" in texto
