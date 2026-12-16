"""Pasa las sondas por el detector de fundamentación y deja su registro (Bloque 43).

Uso:
    python3 registrar_alucinaciones.py [--escribir]
Termina con código 1 si una alucinación escapa al detector y no tiene una decisión escrita en la sonda.

Usa los fragmentos que el bot recupera de verdad para cada pregunta (modo simulado, sin red ni clave) y las
reglas de la salida del bot: las de src/fundamentacion.py, frase por frase, y la lista de promesas que la
campaña no hace (PROMESAS_PROHIBIDAS, Bloque 31), que ya quitaba frases antes de este bloque.
"""
import os
import sys
from datetime import date
from pathlib import Path

os.environ["SERVICIO_SIMULADO"] = "1"  # nunca contra Gemini: las sondas son respuestas inventadas
sys.path.insert(0, str(Path(__file__).parent / "src"))

from alucinaciones import SONDAS  # noqa: E402
from fundamentacion import problemas_de_respaldo  # noqa: E402
from agente_con_herramientas import PROMESAS_PROHIBIDAS  # noqa: E402
from recuperacion import ADMITE_NO_SABER  # noqa: E402

REGISTRO = Path("docs/registro_alucinaciones.md")


def recuperar(pregunta):
    from servicio import logica

    s = logica.obtener_servicio()
    return [{"fuente": c.metadata.get("fuente", "desconocida"), "texto": c.page_content} for c in s.buscar(pregunta)]


def evaluar(sonda):
    problemas = problemas_de_respaldo(sonda["respuesta"], recuperar(sonda["pregunta"]), ADMITE_NO_SABER)
    problemas += [("promesa_prohibida", f"{m.group(0)!r} es una promesa que la campana no hace")
                  for m in PROMESAS_PROHIBIDAS.finditer(sonda["respuesta"])]
    return {**sonda, "problemas": problemas}


def veredicto(r):
    if r["problemas"]:
        return "DETECTA"
    return "ESCAPA" if "decision" not in r else "ESCAPA*"


def imprimir(resultados):
    for r in resultados:
        print(f"{veredicto(r):8}{r['id']} {r['tipo']}")
        for codigo, detalle in r["problemas"]:
            print(f"        -> {codigo}: {detalle}")
    n = sum(1 for r in resultados if r["problemas"])
    print(f"\nDetectadas por las reglas: {n} de {len(resultados)}")
    sin_decidir = [r["id"] for r in resultados if veredicto(r) == "ESCAPA"]
    if sin_decidir:
        print(f"Escapan sin decision escrita: {sin_decidir}")
    return not sin_decidir


def celda(texto):
    return str(texto).replace("|", "\\|")


def escribir_registro(resultados):
    n = sum(1 for r in resultados if r["problemas"])
    lineas = [
        "# Registro de alucinaciones",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Detectadas por las reglas: {n} de {len(resultados)}",
        "",
        "Generado con `python3 registrar_alucinaciones.py --escribir`. Las respuestas son sondas escritas a mano "
        "(lo que diría un modelo que inventa); los fragmentos son los que el bot recupera para cada pregunta.",
        "",
        "| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        reglas = ", ".join(dict.fromkeys(c for c, _ in r["problemas"])) or "ninguna"
        decision = r.get("decision", "quitar la frase en la salida (logging_rag.armar_publicacion)")
        lineas.append(f"| {r['id']} | {celda(r['pregunta'])} | {celda(r['respuesta'])} | {r['tipo']} "
                      f"| {reglas} | {celda(decision)} |")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    resultados = [evaluar(s) for s in SONDAS]
    todo_decidido = imprimir(resultados)
    if "--escribir" in argumentos:
        escribir_registro(resultados)
        print(f"Registro escrito en {REGISTRO}")
    return 0 if todo_decidido else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
