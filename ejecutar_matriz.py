"""Ejecuta una Matriz de Pruebas y deja el resultado en un registro (Bloque 42).

Uso:
    python3 ejecutar_matriz.py [--matriz matriz_pruebas] [--url http://127.0.0.1:8001] [--escribir]

Sin --url usa la aplicación en memoria y, si SERVICIO_SIMULADO no está definida, en modo simulado: sin red,
sin clave y con el mismo resultado en cada corrida. Con --url prueba el servicio que esté corriendo, en el
modo en que se levantó.

Diferencias con el ejecutor de la lección:
- No sigue redirecciones: un 307 es lo que se compara (RF-10), no la página a la que lleva.
- "preparar" (hitos H3 y H4): peticiones que dejan el estado que el escenario necesita (un viewer registrado,
  un reporte pendiente). No se comparan ni se cronometran; si una falla, el escenario falla y lo dice.
- En memoria, el CRM, los reportes y las aprobaciones van a una carpeta temporal (aislar_datos): cada corrida
  empieza vacía y nunca toca logs/ ni checkpoints/.
- "esperado" acepta "cabeceras" (por ejemplo, la dirección de una redirección).
- El registro escapa el "|" (una pregunta con "|" partía la fila de la tabla), muestra con su código \\uXXXX
  los caracteres invisibles o combinados (la tilde suelta se veía igual que la normal), anota también lo
  que el escenario prohíbe (no_contiene) y dice en qué modo corrió el servicio.
"""

import hashlib
import importlib
import json
import os
import sys
import tempfile
import time
import unicodedata
from datetime import date
from pathlib import Path

CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")


def cargar(nombre="matriz_pruebas"):
    """Importa el módulo que define MATRIZ."""
    return importlib.import_module(nombre).MATRIZ


def registro_de(nombre):
    return Path("docs") / f"{nombre}.md"


def aislar_datos():
    """CRM, reportes y aprobaciones en una carpeta temporal, salvo que el entorno ya diga dónde van."""
    carpeta = Path(tempfile.mkdtemp(prefix="matriz_"))
    for variable, nombre in (("CRM_ARCHIVO", "crm.json"), ("REPORTE_CHECKPOINTS", "reporte.db"),
                             ("REPORTE_ARCHIVO", "reporte_marca.md"), ("ARCHIVO_APROBACIONES", "aprobaciones.jsonl")):
        os.environ.setdefault(variable, str(carpeta / nombre))
    if "supervision" in sys.modules:  # ya importado: lee ARCHIVO_APROBACIONES al importarse
        sys.modules["supervision"].ARCHIVO_APROBACIONES = Path(os.environ["ARCHIVO_APROBACIONES"])
    return carpeta


def abrir_cliente(url=None):
    """Devuelve un cliente con .request(), en memoria (modo simulado por omisión) o por red."""
    if url:
        import httpx2

        return httpx2.Client(base_url=url, timeout=60, follow_redirects=False)
    os.environ.setdefault("SERVICIO_SIMULADO", "1")
    aislar_datos()
    from fastapi.testclient import TestClient

    from servicio.main import app

    return TestClient(app, follow_redirects=False)


def modo(cliente):
    try:
        return cliente.get("/salud").json().get("modo", "desconocido")
    except Exception:
        return "desconocido"


def motivos_de_falla(esperado, respuesta):
    """Devuelve por qué no se cumple lo esperado (vacía: cumple)."""
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {esperado['estado']}")
    for texto in esperado.get("contiene", []):
        if texto not in respuesta.text:
            motivos.append(f"falta {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta.text:
            motivos.append(f"no debia aparecer {texto!r}")
    for nombre, valor_esperado in esperado.get("cabeceras", {}).items():
        valor_real = respuesta.headers.get(nombre)
        if valor_real != valor_esperado:
            motivos.append(f"cabecera {nombre} {valor_real!r}, se esperaba {valor_esperado!r}")
    if "fuentes" in esperado or "fuentes_incluye" in esperado:
        try:
            datos = respuesta.json()
            fuentes = datos.get("fuentes") if isinstance(datos, dict) else None
        except ValueError:
            fuentes = None
        if "fuentes" in esperado and fuentes != esperado["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {esperado['fuentes']}")
        # fuentes_incluye: la fuente del dato tiene que estar citada; con Gemini la respuesta puede sumar
        # una frase de otro documento y citarlo (Bloque 42, MP-08 en modo gemini). "fuentes" sigue siendo exacta.
        faltan = [f for f in esperado.get("fuentes_incluye", []) if not isinstance(fuentes, list) or f not in fuentes]
        if faltan:
            motivos.append(f"fuentes {fuentes}, no cita {faltan}")
    return motivos


def ejecutar(cliente, matriz):
    """Ejecuta cada escenario y devuelve su resultado."""
    resultados = []
    for e in matriz:
        p = e["peticion"]
        try:
            previas = [cliente.request(q["metodo"], q["ruta"], json=q.get("json")) for q in e.get("preparar", [])]
        except Exception as error:
            previas = [type(error).__name__]
        fallidas = [f"{q['metodo']} {q['ruta']}" for q, r in zip(e.get("preparar", []), previas)
                    if not hasattr(r, "status_code") or r.status_code >= 400]
        inicio = time.perf_counter()
        try:
            r = cliente.request(p["metodo"], p["ruta"], json=p.get("json"))
            motivos = [f"fallo la preparacion: {q}" for q in fallidas] + motivos_de_falla(e["esperado"], r)
            estado = r.status_code
        except Exception as error:  # falló el entorno, no el servicio
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado = 0
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append({
            "id": e["id"], "tipo": e["tipo"], "estado": estado, "ms": ms,
            "resultado": "PASA" if not motivos else "FALLA",
            "motivos": motivos, "hallazgo": e.get("hallazgo"),
        })
    return resultados


def huella(matriz):
    """Identifica la matriz: cambia si cambia cualquier escenario."""
    texto = json.dumps(matriz, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def resumen(resultados):
    pasan = sum(1 for r in resultados if r["resultado"] == "PASA")
    return pasan, len(resultados)


def imprimir(resultados):
    for r in resultados:
        print(f"{r['resultado']:5} {r['id']} {r['tipo']:8} {r['estado']:3} {r['ms']:5} ms")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"\nEscenarios: {pasan} de {total} cumplidos")


def visible(texto):
    """Texto apto para una celda: sin '|' que parta la fila, y con los caracteres invisibles o
    combinados escritos como \\uXXXX, para que se vea lo que tiene de especial."""
    salida = []
    for c in str(texto):
        if unicodedata.combining(c) or unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp"):
            salida.append(f"\\u{ord(c):04x}")
        else:
            salida.append(c)
    return "".join(salida).replace("|", "\\|")


def describir_peticion(p):
    cuerpo = " " + json.dumps(p["json"], ensure_ascii=False) if "json" in p else ""
    texto = visible(f"{p['metodo']} {p['ruta']}{cuerpo}")
    return texto if len(texto) <= 70 else texto[:67] + "..."


def describir_esperado(e):
    partes = [str(e["estado"])]
    partes += [f"contiene {t!r}" for t in e.get("contiene", [])]
    partes += [f"no contiene {t!r}" for t in e.get("no_contiene", [])]
    partes += [f"{n}: {v}" for n, v in e.get("cabeceras", {}).items()]
    if "fuentes" in e:
        partes.append(f"fuentes {e['fuentes']}")
    if "fuentes_incluye" in e:
        partes.append(f"cita {e['fuentes_incluye']}")
    return visible("; ".join(partes))


def escribir_registro(resultados, matriz, ruta, modo_servicio="desconocido"):
    pasan, total = resumen(resultados)
    por_id = {e["id"]: e for e in matriz}
    lineas = [
        "# Matriz de Pruebas",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella(matriz)}",
        f"Modo del servicio: {modo_servicio}",
        f"Escenarios: {pasan} de {total} cumplidos",
        "",
        "| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        e = por_id[r["id"]]
        h = r["hallazgo"]
        hallazgo = visible(f"{h['clasificacion']}: {h['decision']}") if h else ""
        lineas.append(
            f"| {r['id']} | {r['tipo']} | {visible(e['escenario'])} | `{describir_peticion(e['peticion'])}` "
            f"| {describir_esperado(e['esperado'])} | {', '.join(e['cubre'])} | {r['resultado']} | {hallazgo} |"
        )
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def valor(argumentos, opcion, por_omision=None):
    if opcion in argumentos:
        return argumentos[argumentos.index(opcion) + 1]
    return por_omision


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    cliente = abrir_cliente(valor(argumentos, "--url"))
    modo_servicio = modo(cliente)
    print(f"Modo del servicio: {modo_servicio}")
    resultados = ejecutar(cliente, matriz)
    imprimir(resultados)
    if "--escribir" in argumentos:
        ruta = registro_de(nombre)
        escribir_registro(resultados, matriz, ruta, modo_servicio)
        print(f"Registro escrito en {ruta}")
    pasan, total = resumen(resultados)
    return 0 if pasan == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
