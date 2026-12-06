"""Imprime los hechos de la ficha que necesita quien la revisa (Bloque 34). No juzga ni aprueba.

Uso:
    python3 resumen_ficha.py                     la ficha del repositorio
    python3 resumen_ficha.py otra/ruta/ficha.md  otra ficha (por ejemplo, la de práctica o la de un par)
"""
import os
import sys

from ficha_datos import RUTA, cargar


def lista(elementos):
    return ", ".join(elementos) if elementos else "ninguno"


def resumen(ficha):
    rf, rnf, cajones = ficha["rf"], ficha["rnf"], ficha["cajones"]
    con_criterio = {r for c in ficha["criterios"] for r in c["cubre"]}
    probados = {c for h in ficha["hitos"] for c in h["criterios"]}
    ids_criterios = {c["id"] for c in ficha["criterios"]}
    exigidos = cajones["Imprescindible"] + list(rnf)

    print(f"RF: {len(rf)} | RNF: {len(rnf)}")
    print(f"Alcance: imprescindibles {len(cajones['Imprescindible'])}, deseables {len(cajones['Deseable'])}, "
          f"fuera de alcance {len(cajones['Fuera de alcance'])}")
    print(f"Criterios de aceptacion: {len(ficha['criterios'])}")
    print("Imprescindibles y RNF sin criterio:", lista([r for r in exigidos if r not in con_criterio]))
    total = sum(h["horas"] for h in ficha["hitos"])
    disponibles, margen = ficha["disponibles"], ficha["margen"]
    linea = f"Hitos: {len(ficha['hitos'])} | Horas planificadas: {total:.1f} h"
    if disponibles is not None and margen is not None:
        linea += f" de {disponibles - margen:.1f} h posibles ({disponibles:.1f} h menos {margen:.1f} h de margen)"
    print(linea)
    print("Criterios que ningun hito comprueba:", lista(sorted(ids_criterios - probados)))
    print("Hitos sin criterio:", lista([h["id"] for h in ficha["hitos"] if not h["criterios"]]))


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else RUTA
    if not os.path.exists(ruta):
        sys.exit(f"No existe {ruta}.")
    resumen(cargar(ruta))
