"""Verifica las decisiones (docs/decisiones.md) y las limitaciones (docs/limitaciones.md) (Bloque 45).

Uso, desde la raíz del repositorio:
    python verificar_decisiones.py
Termina con código 0 solo si se cumplen las siete reglas.

Diferencias con el verificador de la actividad:
- Las fuentes de limitaciones son las de este proyecto: la Matriz de Pruebas (no hay caso modelo), los
  ataques, las sondas, los escenarios de extremo a extremo (escenarios.py) y la prueba de transferencia.
- Una fila de la tabla con un "|" de más no se pierde en silencio: DEC-4 la nombra.
- Los cruces van en las dos direcciones también entre los dos documentos: el costo de una decisión no puede
  citar una LIM que no existe (DEC-2), y una limitación no puede citar una decisión que no existe (DEC-5).
- La prueba de transferencia puede declarar un hallazgo con una LIM-xx o con el escenario, ataque o riesgo
  que ya lo declara (transferencia.py); DEC-7 busca la fila que lo contiene.
"""
import re
import sys
import textwrap
from pathlib import Path

import riesgos
import transferencia
from alucinaciones import SONDAS
from ataques import ATAQUES
from ejecutar_matriz import cargar
from escenarios import ESCENARIOS

DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
README = Path("README.md")
CAMPOS = ("Estado", "Contexto", "Decisión", "Alternativas descartadas", "Costo")
MINIMO_DECISIONES = 5
MIN_TEXTO = 30
ID_D = re.compile(r"\bD-\d{2}\b")
ID_L = re.compile(r"\bLIM-\d{2}\b")
FILA_LIM = re.compile(r"^\s*\|\s*LIM-\d{2}\s*\|")


def leer_decisiones():
    """Devuelve {id: {campo: texto}} de docs/decisiones.md."""
    resultado = {}
    partes = re.split(r"^## (D-\d{2}) .*$", DECISIONES.read_text(encoding="utf-8"), flags=re.M)
    for i in range(1, len(partes), 2):
        campos, actual = {}, None
        for linea in partes[i + 1].splitlines():
            m = re.match(r"- \*\*(.+?):\*\* ?(.*)", linea)
            if m:
                actual = m.group(1)
                campos[actual] = m.group(2)
            elif actual and linea.startswith("  "):
                campos[actual] += " " + linea.strip()
        resultado[partes[i]] = campos
    return resultado


def leer_tabla():
    """(filas {id: {columna: texto}}, filas LIM que no tienen 6 celdas)."""
    filas, rotas = {}, []
    for n, linea in enumerate(LIMITACIONES.read_text(encoding="utf-8").splitlines(), start=1):
        if not FILA_LIM.match(linea):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) != 6:
            rotas.append(f"linea {n}: {len(celdas)} celdas")
            continue
        filas[celdas[0]] = {"que": celdas[1], "origen": celdas[2], "riesgo": celdas[3], "efecto": celdas[4],
                            "decision": celdas[5]}
    return filas, rotas


def leer_limitaciones():
    return leer_tabla()[0]


def es_limitacion(registro):
    return (registro.get("hallazgo") or {}).get("clasificacion") == "limitacion"


def declaradas():
    """Limitaciones que el proyecto declara en su propio código, como 'fuente:ID'."""
    origenes = {f"ataques:{a['id']}" for a in ATAQUES if es_limitacion(a)}
    origenes |= {f"alucinaciones:{s['id']}" for s in SONDAS if "decision" in s}
    origenes |= {f"matriz_pruebas:{e['id']}" for e in cargar("matriz_pruebas") if es_limitacion(e)}
    origenes |= {f"escenarios:{e['id']}" for e in ESCENARIOS if es_limitacion(e)}
    origenes |= {f"transferencia:{o['id']}" for o in transferencia.OBSERVACIONES if o["causa"] == "producto"}
    return origenes


def origenes_de(fila):
    return {o.strip() for o in fila["origen"].split(",") if o.strip()}


def decisiones_completas(decisiones):
    malos = []
    if len(decisiones) < MINIMO_DECISIONES:
        malos.append(f"hay {len(decisiones)}, se piden {MINIMO_DECISIONES}")
    for id_, campos in decisiones.items():
        faltan = [c for c in CAMPOS if not campos.get(c)]
        if faltan:
            malos.append(f"{id_}: faltan {faltan}")
        elif campos["Estado"] not in ("vigente", "reemplazada"):
            malos.append(f"{id_}: estado {campos['Estado']!r}")
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(decisiones)} decisiones con sus cinco campos"


def costos_reales(decisiones, filas):
    malos = []
    for id_, campos in decisiones.items():
        for campo in ("Alternativas descartadas", "Costo"):
            if len(campos.get(campo, "")) < MIN_TEXTO:
                malos.append(f"{id_}: {campo} demasiado corto")
        for lim in sorted(set(ID_L.findall(campos.get("Costo", ""))) - set(filas)):
            malos.append(f"{id_}: el costo cita {lim} y no existe en {LIMITACIONES}")
    if malos:
        return False, "; ".join(malos)
    return True, "cada decision dice que descarto y que cuesta"


def readme_cita(decisiones):
    texto = README.read_text(encoding="utf-8")
    malos = []
    citadas = set(ID_D.findall(texto))
    for id_, campos in decisiones.items():
        if campos.get("Estado") == "vigente" and id_ not in citadas:
            malos.append(f"el README no cita {id_}")
    for id_ in sorted(citadas - set(decisiones)):
        malos.append(f"el README cita {id_} y no existe")
    for ruta in (str(DECISIONES), str(LIMITACIONES)):
        if ruta not in texto:
            malos.append(f"el README no enlaza {ruta}")
    if malos:
        return False, "; ".join(malos)
    return True, f"el README cita {len(citadas)} decisiones y enlaza los dos documentos"


def limitaciones_completas(filas, rotas=()):
    registradas = set().union(*(origenes_de(f) for f in filas.values())) if filas else set()
    en_codigo = declaradas()
    malos = [f"fila que no se lee ({r}): un '|' de mas o una celda de menos" for r in rotas]
    malos += [f"{o} se declara y no esta registrada" for o in sorted(en_codigo - registradas)]
    malos += [f"{o} esta registrada y no se declara" for o in sorted(registradas - en_codigo)]
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(en_codigo)} origenes declarados, todos en {len(filas)} limitaciones"


def limitaciones_utiles(filas, decisiones):
    ids_riesgo = {r["id"]: r for r in riesgos.RIESGOS}
    malos = []
    for id_, f in filas.items():
        for campo in ("efecto", "decision"):
            if len(f[campo]) < MIN_TEXTO:
                malos.append(f"{id_}: {campo} demasiado corto")
        for d in sorted(set(ID_D.findall(f["decision"])) - set(decisiones)):
            malos.append(f"{id_}: cita {d} y no existe")
        r = ids_riesgo.get(f["riesgo"])
        if r is None:
            malos.append(f"{id_}: el riesgo {f['riesgo']} no existe")
            continue
        if r["estado"] not in ("parcial", "aceptada"):
            malos.append(f"{id_}: {f['riesgo']} esta {r['estado']}")
        for origen in origenes_de(f):
            corto = origen.split(":", 1)[-1]
            if corto not in r.get("limites", []):
                malos.append(f"{id_}: {r['id']} no lista {corto}")
    if malos:
        return False, "; ".join(malos)
    return True, "cada limitacion dice efecto, decision y riesgo"


def readme_limitaciones(filas):
    texto = README.read_text(encoding="utf-8")
    faltan = [i for i in filas if not re.search(rf"\b{i}\b", texto)]
    if faltan:
        return False, "el README no menciona " + ", ".join(faltan)
    return True, f"el README menciona las {len(filas)} limitaciones"


def transferencia_registrada(filas):
    malos = []
    for o in transferencia.OBSERVACIONES:
        if o["causa"] != "producto":
            continue
        ref, origen = o.get("ref", ""), f"transferencia:{o['id']}"
        fila = filas.get(ref) or next((f for f in filas.values()
                                       if any(x.endswith(f":{ref}") for x in origenes_de(f))), None)
        if fila is None:
            malos.append(f"{o['id']}: {ref or 'sin ref'} no esta en {LIMITACIONES}")
        elif origen not in origenes_de(fila):
            malos.append(f"la limitacion de {ref} no cita {o['id']}")
    if malos:
        return False, "; ".join(malos)
    n = sum(o["causa"] == "producto" for o in transferencia.OBSERVACIONES)
    if not transferencia.PASADAS:
        return True, "la prueba de transferencia todavia no se hace: nada que registrar"
    return True, f"lo que hallo la prueba ({n} de producto) esta en limitaciones.md"


def main():
    decisiones = leer_decisiones()
    filas, rotas = leer_tabla()
    comprobaciones = [
        ("DEC-1", "decisiones", decisiones_completas(decisiones)),
        ("DEC-2", "costos reales", costos_reales(decisiones, filas)),
        ("DEC-3", "README cita", readme_cita(decisiones)),
        ("DEC-4", "limitaciones", limitaciones_completas(filas, rotas)),
        ("DEC-5", "limitaciones utiles", limitaciones_utiles(filas, decisiones)),
        ("DEC-6", "README las lista", readme_limitaciones(filas)),
        ("DEC-7", "transferencia", transferencia_registrada(filas)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
