"""Genera docs/api.md ejecutando cada ejemplo contra la aplicación en memoria (Bloque 45).

Uso, desde la raíz del repositorio:
    python generar_api_md.py              # escribe docs/api.md
    python generar_api_md.py --comprobar  # falla si no está al día con el servicio

Diferencias con el generador de la lección, cada una por algo que con este servicio fallaba:
- El documento sale igual en cualquier equipo: se generan en modo simulado, sin clave y con ENTORNO de
  desarrollo, fijados antes de importar el servicio. Si no, el /salud de un equipo con clave en .env
  dice otro "modelo" y --comprobar falla en el equipo de al lado.
- El trace_id cambia en cada petición: se muestra como "trace-…". Sin esto, --comprobar fallaba siempre.
- "¿Qué devuelve?" incluye los campos de la respuesta (de su esquema), no solo los estados; el 200
  dice qué esquema devuelve en vez de "Successful Response".
- No basta un ejemplo por operación: cada estado que una operación declara necesita su ejemplo
  (POST /consultas declara 200, 422 y 503). sin_ejemplos() nombra la operación y el estado que faltan.
- Los errores que FastAPI da sin declararlos (404 de una ruta inexistente) también tienen ejemplo.
- La ruta de un ejemplo se asocia a su operación por la plantilla de OpenAPI, no por un prefijo fijo.
"""
import json
import os
import re
import sys
from pathlib import Path

# Antes de importar el servicio: el documento no puede depender de la terminal ni del .env de quien lo genera.
FIJO = {"SERVICIO_SIMULADO": "1", "ENTORNO": "desarrollo", "GEMINI_API_KEY": "", "API_KEY": "",
        "GEMINI_MODEL": ""}
os.environ.update(FIJO)

from fastapi.testclient import TestClient  # noqa: E402

from ejemplos_api import EJEMPLOS  # noqa: E402
from servicio import logica  # noqa: E402
from servicio.main import app  # noqa: E402

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8001"
TRAZA = re.compile(r"trace-[0-9a-f]+")


def regla(esquema):
    """Resume las restricciones de un campo en una frase corta."""
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        partes.append(f"{esquema['minLength']} a {esquema['maxLength']} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


def celda(texto):
    return " ".join(str(texto).split()).replace("|", "\\|")


def curl(ej):
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        return (f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']} \\\n"
                '  -H "Content-Type: application/json" \\\n'
                f"  -d '{cuerpo}'")
    return f"curl -s {BASE}{ej['ruta']}"


def ejecutar(cliente, ej):
    if not ej.get("sin_clave"):
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
        return r.status_code, r.json()
    guardado = logica._servicio
    os.environ["SERVICIO_SIMULADO"] = "0"
    logica._servicio = None
    try:
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    finally:
        os.environ["SERVICIO_SIMULADO"] = "1"
        logica._servicio = guardado
    return r.status_code, r.json()


def ruta_de(spec, ruta):
    """La plantilla de OpenAPI que corresponde a una ruta concreta, o None."""
    for plantilla in spec["paths"]:
        if re.fullmatch(re.sub(r"\{[^}]+\}", r"[^/]+", plantilla), ruta):
            return plantilla
    return None


def bloque_json(cuerpo):
    return TRAZA.sub("trace-…", json.dumps(cuerpo, ensure_ascii=False, indent=2))


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    return [f"#### {ej['id']}. {ej['titulo']}", "", "```bash", curl(ej), "```", "",
            f"Respuesta: estado **{estado}**.", "", "```json", bloque_json(cuerpo), "```", ""]


def campos_de(spec, esquema):
    if "$ref" in esquema:
        esquema = esquema_de(spec, esquema["$ref"])
    return esquema.get("properties", {})


def seccion_operacion(cliente, spec, metodo, ruta, op):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [op["description"].strip(), ""]
    for p in op.get("parameters", []):
        lineas += ["**Parámetro de ruta**", "", "| Nombre | Regla | Descripción |", "|---|---|---|",
                   f"| `{p['name']}` | {regla(p['schema'])} | {celda(p.get('description', ''))} |", ""]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]["schema"]
        lineas += ["**Cuerpo (JSON)**", "", "| Campo | Regla | Descripción |", "|---|---|---|"]
        lineas += [f"| `{n}` | {regla(e)} | {celda(e.get('description', ''))} |" for n, e in campos_de(spec, ref).items()]
        lineas.append("")
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|---|---|"]
    for codigo, r in op["responses"].items():
        esquema = r.get("content", {}).get("application/json", {}).get("schema", {})
        nombre = esquema.get("$ref", "").rsplit("/", 1)[-1]
        texto = r["description"] if r["description"] != "Successful Response" else f"Respuesta correcta ({nombre})."
        lineas.append(f"| {codigo} | {celda(texto)} |")
    lineas.append("")
    exito = op["responses"].get("200", {}).get("content", {}).get("application/json", {}).get("schema", {})
    if campos_de(spec, exito):
        lineas += ["**Campos de la respuesta correcta**", "", "| Campo | Descripción |", "|---|---|"]
        lineas += [f"| `{n}` | {celda(e.get('description', ''))} |" for n, e in campos_de(spec, exito).items()]
        lineas.append("")
    lineas += ["**Ejemplos**", ""]
    for ej in EJEMPLOS:
        if ej["metodo"] == metodo.upper() and ruta_de(spec, ej["ruta"]) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(cliente, spec):
    lineas = ["## Formato de los errores", "", "Todos los errores tienen la misma forma:", "",
              "| Campo | Descripción |", "|---|---|"]
    for nombre, e in esquema_de(spec, "#/components/schemas/ErrorRespuesta")["properties"].items():
        lineas.append(f"| `{nombre}` | {celda(e.get('description', ''))} |")
    lineas.append("")
    fuera = [ej for ej in EJEMPLOS if ruta_de(spec, ej["ruta"]) is None]
    if fuera:
        lineas += ["**Errores que no declara ninguna operación**", ""]
        for ej in fuera:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def sin_ejemplos(spec, cliente=None):
    """'METODO ruta (estado)' de cada estado declarado que ningún ejemplo produce."""
    cliente = cliente or TestClient(app, raise_server_exceptions=False)
    producidos = set()
    for ej in EJEMPLOS:
        plantilla = ruta_de(spec, ej["ruta"])
        if plantilla:
            producidos.add((ej["metodo"], plantilla, str(ejecutar(cliente, ej)[0])))
    return [f"{m.upper()} {ruta} ({codigo})" for ruta, metodos in spec["paths"].items()
            for m, op in metodos.items() for codigo in op["responses"]
            if (m.upper(), ruta, codigo) not in producidos]


def documento():
    cliente = TestClient(app, raise_server_exceptions=False)
    spec = app.openapi()
    lineas = ["# Referencia de la API", "",
              "Generado por `generar_api_md.py`: cada respuesta es la que el servicio devuelve en modo simulado "
              "(`SERVICIO_SIMULADO=1`), sin clave. No se edita a mano: se regenera con `python generar_api_md.py` "
              "y `python generar_api_md.py --comprobar` dice si quedó viejo.", "",
              f"Dirección base: {BASE} (con `docker compose up`, o con uvicorn en el puerto 8001). "
              "El `trace_id` cambia en cada petición; aquí se muestra como `trace-…`.", ""]
    for ruta, metodos in spec["paths"].items():
        for metodo, op in metodos.items():
            lineas += seccion_operacion(cliente, spec, metodo, ruta, op)
    lineas += seccion_errores(cliente, spec)
    return "\n".join(lineas)


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        actual = SALIDA.read_text(encoding="utf-8") if SALIDA.exists() else ""
        if actual != texto:
            print(f"{SALIDA} esta desactualizado: ejecuta python generar_api_md.py")
            return 1
        print(f"{SALIDA} esta al dia con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito {SALIDA}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
