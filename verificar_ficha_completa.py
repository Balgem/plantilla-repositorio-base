"""Verifica la ficha completa: secciones 1 a 5 y el registro de la revisión cruzada (Bloque 34).

Se detiene en la primera capa con errores: 1-3 (verificar_ficha.py), marcas pendientes en 4 y 5,
criterios y plan, y al final docs/revision_alcance.md.

Uso:
    python3 verificar_ficha_completa.py
"""
import os
import re
import sys

from ficha_datos import RUTA, cargar
from verificar_ficha import RAIZ, verificar

REVISION = os.path.join(RAIZ, "docs", "revision_alcance.md")
MIN_HITOS, MAX_HITOS = 3, 6


def verificar_pendientes(ficha):
    return [f"la seccion {n} todavia tiene marcas" for n in (4, 5)
            if "[PENDIENTE" in ficha[f"texto{n}"] or "[COMPLETAR" in ficha[f"texto{n}"]]


def verificar_criterios(ficha):
    errores, avisos = [], []
    existentes = set(ficha["rf"]) | set(ficha["rnf"])
    if not ficha["criterios"]:
        errores.append("la seccion 4 no tiene criterios (formato CA-NN)")
    escritos = len(re.findall(r"(?m)^- CA", ficha["texto4"]))
    if escritos != len(ficha["criterios"]):
        errores.append(f"{escritos - len(ficha['criterios'])} criterio(s) no siguen el formato '- CA-NN (RF-NN): texto'")
    cubiertos = set()
    for c in ficha["criterios"]:
        if not c["cubre"]:
            errores.append(f"{c['id']} no indica que RF o RNF cubre")
        for rid in c["cubre"]:
            if rid not in existentes:
                errores.append(f"{c['id']} cubre {rid}, que no existe")
        cubiertos.update(c["cubre"])
        if not re.search(r'\d|"', c["texto"]):
            avisos.append(f"{c['id']} no tiene ningun dato concreto")
    for rid in ficha["cajones"]["Imprescindible"] + list(ficha["rnf"]):
        if rid not in cubiertos:
            errores.append(f"{rid} no tiene criterio de aceptacion")
    return errores, avisos


def verificar_plan(ficha):
    errores = []
    hitos = ficha["hitos"]
    ids_ca = {c["id"] for c in ficha["criterios"]}
    existentes = set(ficha["rf"]) | set(ficha["rnf"])
    escritos = len(re.findall(r"(?m)^- H\d", ficha["texto5"]))
    if escritos != len(hitos):
        errores.append(f"{escritos - len(hitos)} hito(s) no siguen el formato "
                       "'- H1 (3 h): descripcion. Cubre: ... Se comprueba con: ...'")
    if not MIN_HITOS <= len(hitos) <= MAX_HITOS:
        errores.append(f"hay {len(hitos)} hitos y se piden entre {MIN_HITOS} y {MAX_HITOS}")
    if ficha["disponibles"] is None or ficha["margen"] is None:
        errores.append("faltan las lineas 'Horas disponibles:' y 'Margen de imprevistos:'")
    else:
        tope = ficha["disponibles"] - ficha["margen"]
        total = sum(h["horas"] for h in hitos)
        if total > tope:
            errores.append(f"los hitos suman {total:.1f} h y el tope es {tope:.1f} h")
    cubiertos, probados = set(), set()
    for h in hitos:
        if not h["cubre"]:
            errores.append(f"{h['id']} no indica que cubre")
        if not h["criterios"]:
            errores.append(f"{h['id']} no tiene criterio de aceptacion")
        errores += [f"{h['id']} cubre {rid}, que no existe" for rid in h["cubre"] if rid not in existentes]
        errores += [f"{h['id']} usa {cid}, que no existe" for cid in h["criterios"] if cid not in ids_ca]
        cubiertos.update(h["cubre"])
        probados.update(h["criterios"])
    for rid in ficha["cajones"]["Imprescindible"]:
        if rid not in cubiertos:
            errores.append(f"{rid} imprescindible sin hito que lo cubra")
    for cid in sorted(ids_ca - probados):
        errores.append(f"{cid} no lo comprueba ningun hito")
    return errores


def verificar_revision(ruta=REVISION):
    if not os.path.exists(ruta):
        return [f"falta {os.path.relpath(ruta, RAIZ)}: registra la revision cruzada"]
    with open(ruta, encoding="utf-8") as archivo:
        lineas = archivo.read().splitlines()
    errores = []
    hallazgos = [i for i, l in enumerate(lineas) if re.match(r"- Hallazgo \d+(?: \([^)]*\))?: .+$", l)]
    if len(hallazgos) < 2:
        errores.append(f"hay {len(hallazgos)} hallazgos y se piden 2")
    # La decisión tiene que ir justo debajo de SU hallazgo (la lección solo cuenta que haya tantas como hallazgos).
    for i in hallazgos:
        siguiente = lineas[i + 1] if i + 1 < len(lineas) else ""
        if not re.match(r"  Decisión: (?:aceptado|rechazado|aplazado)\b", siguiente):
            errores.append(f"el hallazgo de la linea {i + 1} necesita su linea 'Decisión:' justo debajo")
    return errores


if __name__ == "__main__":
    if not os.path.exists(RUTA):
        sys.exit(f"No existe {RUTA}. Créala con: python3 main.py ficha")
    with open(RUTA, encoding="utf-8") as archivo:
        errores, avisos = verificar(archivo.read(), RAIZ)
    if not errores:
        ficha = cargar()
        errores = verificar_pendientes(ficha)
        if not errores:
            errores, avisos_ca = verificar_criterios(ficha)
            errores += verificar_plan(ficha)
            avisos += avisos_ca
        if not errores:
            errores = verificar_revision()
    for aviso in avisos:
        print("AVISO:", aviso)
    for error in errores:
        print("ERROR:", error)
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    print("Ficha verificada: las cinco secciones son coherentes")
