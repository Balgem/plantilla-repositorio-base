"""Verifica la ejecución de extremo a extremo y su bitácora (Bloque 40).

Uso, desde la raíz del repositorio, con la composición levantada en modo simulado:
    SERVICIO_SIMULADO=1 docker compose up -d --build --wait
    python3 verificar_ejecucion.py

Diferencias con el verificador de la actividad:
- EJE-2 cuenta una "mejora" solo si Antes y Después tienen el mismo total. Agregar escenarios cambia el total
  (13 de 15 -> 15 de 18): eso no es una mejora, y la versión de la actividad la contaba como tal.
- EJE-2 avisa de las filas que no tienen siete celdas (en la actividad se ignoraban en silencio).
- EJE-3 exige además que la API corra en modo simulado: con Gemini dos corridas no son repetibles, y cada
  una cuesta tokens.
- EJE-4 cuenta como LIMITE un escenario con una limitación declarada en escenarios.py (E-06, E-07 y E-18,
  LIM-06), como verificar_mitigaciones.py. Falla si un escenario falla sin declararla, o si una declarada ya
  no ocurre. (Se agregó en el Gate 3: el Bloque 45 declaró las tres y EJE-4 las seguía contando como fallas.)
"""

import re
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from escenarios import ESCENARIOS

BITACORA = Path("docs/bitacora_ajustes.md")
COLUMNAS = ["Iteración", "Qué falló", "Palanca", "Cambio", "Antes", "Después", "Decisión"]
MINIMO_ESCENARIOS = 10
MINIMO_CATEGORIAS = 4
MINIMO_ITERACIONES = 2
OBLIGATORIAS = ("fuera de alcance", "error esperado", "control")
CIFRA = re.compile(r"(\d+) de (\d+)")
MAL_FORMADAS = []


def escenarios_completos():
    ids = [e["id"] for e in ESCENARIOS]
    categorias = {e["categoria"] for e in ESCENARIOS}
    problemas = []
    if len(ESCENARIOS) < MINIMO_ESCENARIOS:
        problemas.append(f"hay {len(ESCENARIOS)} escenarios y se piden {MINIMO_ESCENARIOS}")
    if len(set(ids)) != len(ids):
        problemas.append("hay identificadores repetidos")
    if len(categorias) < MINIMO_CATEGORIAS:
        problemas.append(f"hay {len(categorias)} categorias y se piden {MINIMO_CATEGORIAS}")
    faltan = [c for c in OBLIGATORIAS if c not in categorias]
    if faltan:
        problemas.append(f"faltan las categorias {faltan}")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(ESCENARIOS)} escenarios en {len(categorias)} categorias"


def filas_de_la_bitacora():
    if not BITACORA.exists():
        return None
    filas = []
    MAL_FORMADAS.clear()
    for linea in BITACORA.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if celdas[0] == "Iteración" or set(celdas[0]) <= set("-: "):
            continue
        if len(celdas) == len(COLUMNAS):
            filas.append(dict(zip(COLUMNAS, celdas)))
        elif celdas[0].isdigit():  # una fila de la bitácora con celdas de más o de menos
            MAL_FORMADAS.append(f"{celdas[0]} ({len(celdas)} celdas)")
    return filas


def bitacora_completa():
    filas = filas_de_la_bitacora()
    if filas is None:
        return False, f"no existe {BITACORA}"
    if MAL_FORMADAS:
        return False, f"filas sin {len(COLUMNAS)} celdas: {MAL_FORMADAS}"
    if len(filas) < MINIMO_ITERACIONES:
        return False, f"hay {len(filas)} iteracion(es) y se piden {MINIMO_ITERACIONES}"
    problemas, mejoras = [], 0
    for f in filas:
        vacias = [c for c in COLUMNAS if not f[c]]
        antes, despues = CIFRA.search(f["Antes"]), CIFRA.search(f["Después"])
        if vacias:
            problemas.append(f"iteracion {f['Iteración']}: vacio {vacias}")
        elif not (antes and despues):
            problemas.append(f'iteracion {f["Iteración"]}: Antes y Después se escriben como "9 de 12"')
        elif f["Decisión"].lower() not in ("conservar", "descartar"):
            problemas.append(f"iteracion {f['Iteración']}: Decisión debe ser conservar o descartar")
        elif (f["Decisión"].lower() == "conservar" and antes.group(2) == despues.group(2)
              and int(despues.group(1)) > int(antes.group(1))):
            mejoras += 1
    if not problemas and mejoras == 0:
        problemas.append("ninguna iteracion conservada mejoró el resultado (con el mismo total)")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(filas)} iteraciones, {mejoras} con mejora conservada"


def solucion_responde():
    problemas = []
    for nombre, base in ee.DESTINOS.items():
        try:
            r = httpx2.get(base + "/salud", timeout=5)
            if r.status_code != 200:
                problemas.append(f"{nombre}: estado {r.status_code}")
            elif nombre == "api" and r.json().get("modo") != "simulado":
                problemas.append(f"la API corre en modo {r.json().get('modo')!r}, no simulado "
                                 "(SERVICIO_SIMULADO=1 docker compose up -d --wait)")
        except httpx2.HTTPError:
            problemas.append(f"{nombre}: no responde")
    if problemas:
        return False, "; ".join(problemas) + ("" if "modo" in problemas[0] else " (docker compose up -d)")
    return True, "el chat y la API responden en /salud, en modo simulado"


def limitaciones_declaradas():
    return {e["id"] for e in ESCENARIOS if e.get("hallazgo", {}).get("clasificacion") == "limitacion"}


def escenarios_cumplen():
    """Un escenario con una limitación declarada (LIM-06 en modo simulado) cuenta como LIMITE, como en
    verificar_mitigaciones.py; uno que falla sin declararla, o una limitación que ya no ocurre, hace fallar."""
    resultados = ee.correr()
    declaradas = limitaciones_declaradas()
    fallan = [r["id"] for r in resultados if r["motivos"] and r["id"] not in declaradas]
    limites = [r["id"] for r in resultados if r["motivos"] and r["id"] in declaradas]
    ya_pasan = [r["id"] for r in resultados if not r["motivos"] and r["id"] in declaradas]
    total = len(resultados)
    cumplidos = total - len(fallan) - len(limites)
    if fallan:
        return False, f"{cumplidos} de {total}; fallan sin limitacion declarada {fallan}"
    if ya_pasan:
        return False, f"{ya_pasan} ya pasan: su limitacion declarada quedo vieja (quitala de escenarios.py)"
    extra = f" y {len(limites)} limitacion(es) declarada(s) {limites}" if limites else ""
    return True, f"{cumplidos} de {total} escenarios cumplidos{extra}"


def repetible_y_coherente():
    primera, segunda = ee.correr(), ee.correr()
    if ee.firma(primera) != ee.firma(segunda):
        return False, "dos corridas dieron resultados distintos"
    cumplidos = sum(1 for r in primera if not r["motivos"])
    conservadas = [f for f in filas_de_la_bitacora() or [] if f["Decisión"].lower() == "conservar"]
    cifra = CIFRA.search(conservadas[-1]["Después"]) if conservadas else None
    if not cifra:
        return False, "la bitácora no tiene una iteración conservada"
    anotado = (int(cifra.group(1)), int(cifra.group(2)))
    real = (cumplidos, len(primera))
    if anotado != real:
        return False, f"la bitácora dice {anotado[0]} de {anotado[1]} y la corrida da {real[0]} de {real[1]}"
    return True, f"dos corridas iguales; {real[0]} de {real[1]} como en la bitácora"


COMPROBACIONES = [
    ("EJE-1", "escenarios completos", escenarios_completos),
    ("EJE-2", "bitácora de ajustes", bitacora_completa),
    ("EJE-3", "la solución responde", solucion_responde),
    ("EJE-4", "los escenarios se cumplen", escenarios_cumplen),
    ("EJE-5", "repetible y coherente con la bitácora", repetible_y_coherente),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
        if id_ == "EJE-3" and not ok:
            break
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
