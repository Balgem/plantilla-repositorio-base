"""Escribe docs/prueba_transferencia.md desde transferencia.py (Bloque 45).

Uso, desde la raíz del repositorio:
    python registrar_transferencia.py            # resumen
    python registrar_transferencia.py --escribir # escribe el registro

Diferencias con el de la lección: la huella incluye la meta (cambiar la meta sin regenerar también deja
viejo el registro), cada pasada dice quién la hizo, y un "|" dentro de un texto no rompe la tabla.
"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import transferencia as t

REGISTRO = Path("docs/prueba_transferencia.md")


def huella():
    datos = {"lector": t.LECTOR, "meta": t.META, "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES}
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (pasada["llego_a_respuesta"] and pasada["minutos"] <= t.META["minutos"]
            and pasada["preguntas_al_autor"] <= t.META["preguntas"])


def celda(texto):
    return " ".join(str(texto).split()).replace("|", "\\|")


def resumen():
    if not t.PASADAS:
        return ["todavia no hay pasadas: la prueba se hace con una persona que no conoce el proyecto"]
    lineas = [f"pasada {p['numero']}: {p['minutos']} min, {p['preguntas_al_autor']} preguntas, "
              f"{'cumple la meta' if cumple(p) else 'no cumple'}" for p in t.PASADAS]
    estados = [o["estado"] for o in t.OBSERVACIONES]
    resueltas = estados.count("resuelta")
    lineas.append(f"{len(t.OBSERVACIONES)} observaciones: {resueltas} resueltas, "
                  f"{len(estados) - resueltas} declaradas")
    return lineas


def escribir_registro():
    lineas = [
        "# Prueba de transferencia",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Lector: {celda(t.LECTOR)}",
        f"Meta: llegar a la primera respuesta en {t.META['minutos']} minutos o menos y con "
        f"{t.META['preguntas']} preguntas al autor.",
        f"Huella del registro: {huella()}",
        "",
        "Quien prueba usa solo el README y `docs/api.md`. Tareas, en orden:",
        "",
        *[f"{n}. {tarea}: termina cuando {fin}." for n, (tarea, fin) in enumerate(t.TAREAS, start=1)],
        "",
        "## Pasadas",
        "",
        "| Pasada | Lector | Minutos | Preguntas al autor | Resultado |",
        "|---|---|---|---|---|",
    ]
    for p in t.PASADAS:
        lineas.append(f"| {p['numero']} | {celda(p.get('lector', t.LECTOR))} | {p['minutos']} | "
                      f"{p['preguntas_al_autor']} | {'cumple' if cumple(p) else 'no cumple'} |")
    lineas += ["", "## Observaciones", "",
               "| ID | Pasada | Momento | Qué pasó | Preguntó | Causa | Arreglo | Estado |",
               "|---|---|---|---|---|---|---|---|"]
    for o in t.OBSERVACIONES:
        lineas.append(f"| {o['id']} | {o['pasada']} | {celda(o['momento'])} | {celda(o['que_paso'])} | "
                      f"{'sí' if o['pregunto'] else 'no'} | {o['causa']} | {celda(o['arreglo'])} | {o['estado']} |")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for linea in resumen():
        print(linea)
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
