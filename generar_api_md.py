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
- Hitos H3 y H4: cada generación empieza con el CRM y los reportes vacíos en una carpeta temporal
  (estado_limpio), los ejemplos pueden preparar el estado que necesitan, el id del reporte y la fecha se
  muestran como "reporte-…" y "AAAA-MM-DD", y un 307 muestra su cabecera location (no tiene cuerpo).
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# Antes de importar el servicio: el documento no puede depender de la terminal ni del .env de quien lo genera.
FIJO = {"SERVICIO_SIMULADO": "1", "ENTORNO": "desarrollo", "GEMINI_API_KEY": "", "API_KEY": "",
        "GEMINI_MODEL": ""}
os.environ.update(FIJO)

from fastapi.testclient import TestClient  # noqa: E402

from ejemplos_api import EJEMPLOS  # noqa: E402
from servicio import logica, reporte  # noqa: E402  (servicio pone src/ en el path)
from servicio.main import app  # noqa: E402

import reporte_marca  # noqa: E402
import supervision  # noqa: E402

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8001"
TRAZA = re.compile(r"trace-[0-9a-f]+")
ID_REPORTE = re.compile(r"reporte-[0-9a-f]{8}\b")
FECHA = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def estado_limpio():
    """CRM, reportes, aprobaciones y log de consultas nuevos y vacíos: el documento sale igual cada vez."""
    carpeta = Path(tempfile.mkdtemp(prefix="api_md_"))
    for variable, nombre in (("CRM_ARCHIVO", "crm.json"), ("REPORTE_CHECKPOINTS", "reporte.db"),
                             ("REPORTE_ARCHIVO", "reporte_marca.md"), ("REPORTE_LOGS", "rag.jsonl")):
        os.environ[variable] = str(carpeta / nombre)
    supervision.ARCHIVO_APROBACIONES = carpeta / "aprobaciones.jsonl"


def nuevo_cliente():
    estado_limpio()
    return TestClient(app, raise_server_exceptions=False, follow_redirects=False, base_url=BASE)


def con_id(valor, id_):
    if isinstance(valor, str):
        return valor.replace("{id}", id_)
    if isinstance(valor, dict):
        return {k: con_id(v, id_) for k, v in valor.items()}
    return valor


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
    ej = con_id(ej, "reporte-…")
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        return (f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']} \\\n"
                '  -H "Content-Type: application/json" \\\n'
                f"  -d '{cuerpo}'")
    if ej["metodo"] != "GET":  # POST /reporte no lleva cuerpo, pero sigue siendo POST
        return f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']}"
    if ej["ruta"].startswith("/r/"):  # -i: una redirección se ve en las cabeceras
        return f"curl -si {BASE}{ej['ruta']}"
    return f"curl -s {BASE}{ej['ruta']}"


def respuesta(r):
    """(estado, cuerpo); un 307 no tiene cuerpo: se muestra su cabecera location."""
    if not r.content:
        return r.status_code, {"location": r.headers.get("location")}
    return r.status_code, r.json()


def preparar(cliente, ej):
    for q in ej.get("preparar", []):
        cliente.request(q["metodo"], q["ruta"], json=q.get("json"))
    if "reporte" not in ej:
        return ej
    id_ = cliente.post("/reporte").json()["id"]
    if ej["reporte"] == "aprobado":  # lo que hace una persona con src/reporte_marca.py --aprobar
        reporte_marca.resolver(reporte._app(), id_, True, [], por="cris")
    return {**ej, "ruta": con_id(ej["ruta"], id_), "json": con_id(ej.get("json"), id_)}


def ejecutar(cliente, ej):
    ej = preparar(cliente, ej)
    if not ej.get("sin_clave"):
        return respuesta(cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json")))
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
    """La plantilla de OpenAPI que corresponde a una ruta concreta, o None. Una ruta literal gana: /reporte/enviar
    también calza con /reporte/{id_reporte}, y no es esa operación."""
    if ruta in spec["paths"]:
        return ruta
    for plantilla in spec["paths"]:
        if re.fullmatch(re.sub(r"\{[^}]+\}", r"[^/]+", plantilla), ruta):
            return plantilla
    return None


def bloque_json(cuerpo):
    texto = TRAZA.sub("trace-…", json.dumps(cuerpo, ensure_ascii=False, indent=2))
    return FECHA.sub("AAAA-MM-DD", ID_REPORTE.sub("reporte-…", texto))


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    lineas = [f"#### {ej['id']}. {ej['titulo']}", "", "```bash", curl(ej), "```", ""]
    if ej.get("preparar") or ej.get("reporte"):
        antes = [f"`{q['metodo']} {q['ruta']}`" for q in ej.get("preparar", [])]
        if ej.get("reporte"):
            antes.append("un reporte preparado" + (" y aprobado por una persona" if ej["reporte"] == "aprobado" else ""))
        lineas += [f"Antes: {', '.join(antes)}.", ""]
    if estado == 307:
        return lineas + [f"Respuesta: estado **307**, sin cuerpo; cabecera `location: {cuerpo['location']}`.", ""]
    return lineas + [f"Respuesta: estado **{estado}**.", "", "```json", bloque_json(cuerpo), "```", ""]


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
    cliente = cliente or nuevo_cliente()
    producidos = set()
    for ej in EJEMPLOS:
        plantilla = ruta_de(spec, ej["ruta"])
        if plantilla:
            producidos.add((ej["metodo"], plantilla, str(ejecutar(cliente, ej)[0])))
    return [f"{m.upper()} {ruta} ({codigo})" for ruta, metodos in spec["paths"].items()
            for m, op in metodos.items() for codigo in op["responses"]
            if (m.upper(), ruta, codigo) not in producidos]


def documento():
    cliente = nuevo_cliente()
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
