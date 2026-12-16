"""Cuenta las fricciones del diario por sección del README (Bloque 44).

Uso, desde la raíz del repositorio:
    python3 contar_friccion.py
    python3 contar_friccion.py --readme README.md
Con --readme comprueba que el README tenga cada sección que el diario pide (código 1 si falta alguna).

Diferencias con el script de la lección:
- Avisa de las filas numeradas que no tienen 4 celdas (un "|" dentro de una celda) en vez de saltarlas
  en silencio, y termina con código 1: una fricción que no se cuenta es una fricción perdida.
- Cuenta las secciones normalizadas: "Instalacion" e "Instalación" son la misma, no dos.
- Ignora las líneas que empiezan con "#" dentro de un bloque de código: un comentario de bash no es una
  sección del README.
"""
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DIARIO = Path("docs/diario_de_friccion.md")
FILA = re.compile(r"^\s*\|\s*\d+\s*\|")


def normal(texto):
    base = unicodedata.normalize("NFKD", texto).casefold()
    return " ".join("".join(c for c in base if not unicodedata.combining(c)).split())


def secciones(texto):
    """Devuelve {titulo normalizado: cuerpo} de los encabezados (# a ###). Una línea con "#" dentro de un
    bloque de código no abre una sección, pero el bloque sí queda en el cuerpo (de ahí salen los comandos)."""
    resultado, titulo, cuerpo, dentro = {}, None, [], False
    for linea in texto.splitlines(keepends=True):
        if linea.lstrip().startswith("```"):
            dentro = not dentro
        m = None if dentro else re.match(r"^#{1,3} +(.+)$", linea.rstrip("\n"))
        if m:
            if titulo is not None:
                resultado[titulo] = "".join(cuerpo)
            titulo, cuerpo = normal(m.group(1)), []
        elif titulo is not None:
            cuerpo.append(linea)
    if titulo is not None:
        resultado[titulo] = "".join(cuerpo)
    return resultado


def leer_diario(ruta=DIARIO):
    """(secciones de las filas numeradas, filas numeradas que no tienen 4 celdas)."""
    filas, rotas = [], []
    for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1):
        if not FILA.match(linea):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 4:
            filas.append(celdas[3])
        else:
            rotas.append(f"línea {n}: {len(celdas)} celdas")
    return filas, rotas


def falta_en(readme, seccion):
    partes = secciones(readme.read_text(encoding="utf-8"))
    if normal(seccion) == "descripcion":
        primero = next(iter(partes.values()), "")
        return len([l for l in primero.splitlines() if l.strip()]) < 3
    return not any(normal(seccion) in t for t in partes)


def main(argumentos):
    filas, rotas = leer_diario()
    nombres = {}
    for s in filas:
        nombres.setdefault(normal(s), s)
    cuentas = Counter(normal(s) for s in filas)
    for clave, n in sorted(cuentas.items(), key=lambda x: (-x[1], x[0])):
        print(f"{nombres[clave]:<22}{n}")
    print(f"\n{len(filas)} fricciones en {len(cuentas)} secciones")
    for r in rotas:
        print(f"FILA ROTA ({r}): tiene un '|' dentro de una celda y no se contó")
    if "--readme" not in argumentos:
        return 1 if rotas else 0
    readme = Path(argumentos[argumentos.index("--readme") + 1])
    faltan = [nombres[c] for c in cuentas if falta_en(readme, nombres[c])]
    for s in faltan:
        print(f"FALTA la seccion {s}")
    if faltan or rotas:
        return 1
    print(f"{readme} tiene las {len(cuentas)} secciones del diario")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
