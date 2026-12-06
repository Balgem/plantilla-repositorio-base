"""Comprueba la cobertura de casos.py, corre la tabla contra la API en marcha y escribe
docs/registro_pruebas.md (Bloque 36).

Uso, con la API corriendo en otra terminal (python3 main.py api):
    python3 registrar_pruebas.py [http://127.0.0.1:8000]

El registro que se entrega es el de una corrida con Gemini: en modo simulado, los casos de contenido
quedan como OMITE y el script termina con código 1.
"""
import json
import os
import sys
from datetime import date

from casos import CASOS
from cliente_externo import correr_o_salir

RAIZ = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(RAIZ, "docs", "registro_pruebas.md")
ESTADOS_OBLIGATORIOS = (404, 405, 422)
COLUMNAS = ("Caso", "Descripción", "Petición", "Esperado", "Obtenido", "Resultado")


def verificar_cobertura(casos):
    errores = []
    validos = [c for c in casos if c["id"].startswith("V-")]
    invalidos = [c for c in casos if c["id"].startswith("I-")]
    if len(validos) < 3:
        errores.append(f"hay {len(validos)} casos validos y se piden 3")
    if len(invalidos) < 5:
        errores.append(f"hay {len(invalidos)} casos invalidos y se piden 5")
    esperados = {c["estado"] for c in invalidos}
    for estado in ESTADOS_OBLIGATORIOS:
        if estado not in esperados:
            errores.append(f"ningun caso invalido espera el estado {estado}")
    return errores


def describir(caso):
    cuerpo = caso.get("contenido")
    if cuerpo is None and "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    texto = f"{caso['metodo']} {caso['ruta']}"
    if cuerpo:
        corto = cuerpo if len(cuerpo) <= 40 else cuerpo[:40] + "..."
        texto += f" {corto}"
    return texto.replace("|", "/")


def registrar(base_url):
    modo, filas = correr_o_salir(base_url)
    if modo is None:
        sys.exit(1)
    cumplidos = sum(1 for _, veredicto, _ in filas if veredicto == "PASA")
    omitidos = sum(1 for _, veredicto, _ in filas if veredicto == "OMITE")
    resultado = f"{cumplidos} de {len(filas)} casos cumplidos"
    if omitidos:
        resultado += f" ({omitidos} omitidos: necesitan Gemini y el servicio corría simulado)"
    lineas = [
        "# Registro de pruebas de la API",
        "",
        f"Fecha: {date.today()}",
        f"Servicio probado: {base_url} (modo {modo}; cliente: httpx2)",
        f"Resultado: {resultado}",
        "",
        "Generado con `python3 registrar_pruebas.py`. La misma tabla (`casos.py`) corre desde dentro con "
        "`python3 -m pytest tests/test_api.py`.",
        "",
        "| " + " | ".join(COLUMNAS) + " |",
        "|" + "---|" * len(COLUMNAS),
    ]
    for caso, veredicto, estado in filas:
        lineas.append(f"| {caso['id']} | {caso['descripcion']} | {describir(caso)} | {caso['estado']} "
                      f"| {estado if estado is not None else '-'} | {veredicto} |")
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    with open(RUTA, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    return cumplidos, len(filas)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    errores = verificar_cobertura(CASOS)
    for error in errores:
        print("ERROR:", error)
    if errores:
        sys.exit(1)
    cumplidos, total = registrar(base)
    print(f"Registro escrito en docs/registro_pruebas.md: {cumplidos} de {total} casos")
    sys.exit(0 if cumplidos == total else 1)
