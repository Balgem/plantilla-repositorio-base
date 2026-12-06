"""Verifica la API contra los criterios de aceptación de H1 (CA-01 a CA-03) y su documentación (Bloque 35).

Uso, desde la raíz del repositorio:
    python3 verificar_servicio.py               con Gemini (usa la clave de .env; 2 consultas, menos de 0,001 USD)
    python3 verificar_servicio.py --simulado    sin clave: documentación, arranque y forma de la respuesta

CA-02 y CA-03 hablan del contenido de la respuesta, así que solo se comprueban con Gemini.
"""
import os
import sys

SIMULADO = "--simulado" in sys.argv
if SIMULADO:
    os.environ["SERVICIO_SIMULADO"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from servicio import logica  # noqa: E402
from servicio.main import app  # noqa: E402

cliente = TestClient(app)
PREGUNTA_CA01 = "¿cuánto cuesta el K7?"
PREGUNTA_CA03 = "¿cuánto pesa el teclado?"
_respuestas = {}


def consultar(pregunta):
    """Cada pregunta va una sola vez al servicio, aunque la usen dos criterios."""
    if pregunta not in _respuestas:
        _respuestas[pregunta] = cliente.post("/consultas", json={"pregunta": pregunta})
    return _respuestas[pregunta]


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [f"{nombre}.{campo}" for nombre in ("Consulta", "Respuesta", "Salud")
           for campo, datos in esquemas[nombre]["properties"].items() if "description" not in datos]
    if sin:
        return False, f"sin descripcion: {sin}"
    ejemplo = esquemas["Consulta"]["properties"]["pregunta"].get("examples")
    return ejemplo == [PREGUNTA_CA01], f"todos los campos con descripcion; ejemplo de /docs: {ejemplo}"


def arranca_sin_servicio():
    # Abrir la documentación no debe armar el índice ni llamar a Gemini (por eso arranca sin clave).
    if logica._servicio is not None:
        return False, "el servicio se armo antes de la primera consulta"
    return True, "abrir /docs no armo el servicio"


def ca_01():
    r = consultar(PREGUNTA_CA01)
    if r.status_code != 200:
        return False, f"estado {r.status_code}: {r.json().get('detail')}"
    return set(r.json()) == {"respuesta", "fuentes", "trace_id"}, f"estado 200, campos {sorted(r.json())}"


def ca_02():
    datos = consultar(PREGUNTA_CA01).json()
    ok = "02_precio_y_compra.md" in datos["fuentes"] and "59.990" in datos["respuesta"]
    return ok, f"fuentes: {datos['fuentes']}, respuesta: {datos['respuesta']!r}"


def ca_03():
    datos = consultar(PREGUNTA_CA03).json()
    ok = datos["fuentes"] == [] and datos["respuesta"].startswith("No tengo")
    return ok, f"fuentes: {datos['fuentes']}, respuesta: {datos['respuesta']!r}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables, False),
    ("DOC-2", "campos documentados y ejemplo de CA-01", campos_documentados, False),
    ("ARR-1", "arranca sin armar el servicio", arranca_sin_servicio, False),
    ("CA-01", "JSON con respuesta, fuentes y trace_id", ca_01, False),
    ("CA-02", "fuente 02_precio_y_compra.md y 59.990", ca_02, True),
    ("CA-03", "sin el dato: 'No tengo' y fuentes vacia", ca_03, True),
]


def ejecutar(comprobaciones):
    cumplidas = aplicadas = 0
    for id_, descripcion, prueba, necesita_gemini in comprobaciones:
        if SIMULADO and necesita_gemini:
            print(f"OMITE {id_} {descripcion} -> solo con Gemini (sin --simulado)")
            continue
        aplicadas += 1
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {type(error).__name__}({error})"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    modo = "modo simulado" if SIMULADO else "con Gemini"
    print(f"\n{cumplidas} de {aplicadas} comprobaciones cumplidas ({modo})")
    return cumplidas == aplicadas


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
