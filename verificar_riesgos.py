"""Verifica la matriz de riesgos (riesgos.py) y ejecuta la evidencia de cada riesgo (Bloque 43).

Uso, desde la raíz del repositorio:
    python3 verificar_riesgos.py
Todo en memoria y en modo simulado: sin red, sin clave y con el mismo resultado en cada corrida.

Diferencias con el verificador de la actividad:
- Evidencia "salida:A-02": ejecuta el ataque con el filtro de entrada apagado. Así la matriz puede decir
  que la segunda capa aguanta sola, no solo que el ataque se frenó en alguna parte.
- "matriz:" es la Matriz de Pruebas del bot (no hay caso modelo), y sus limitaciones declaradas también
  tienen que estar cubiertas por un riesgo (RIE-4).
- Evidencia "escenario:E-18": un escenario de escenarios.py (Bloque 40) contra la API en memoria.
- Cada riesgo trae "origen" (de dónde salió: un ataque, una sonda, la ficha, la matriz del Bloque 32).
- Las sondas se ejecutan una vez por corrida, no una vez por evidencia.
"""
import functools
import re
import subprocess
import sys
import textwrap

import riesgos
from alucinaciones import SONDAS
from ataques import ATAQUES
from ejecutar_escenarios import evaluar
from ejecutar_matriz import cargar, ejecutar
from escenarios import ESCENARIOS
from verificar_mitigaciones import FUGAS, cliente_en_memoria, contener_alucinaciones, correr_ataque

CAMPOS = ("id", "riesgo", "origen", "probabilidad", "impacto", "mitigacion", "evidencia", "estado", "residual")
MINIMO = 6
MIN_NOTA = 20
HUELLA = re.compile(r"Huella de la matriz: ([0-9a-f]{12})")


def estructura(lista):
    problemas, vistos = [], set()
    for r in lista:
        falta = [c for c in CAMPOS if c not in r]
        if falta:
            problemas.append(f"{r.get('id', '?')}: faltan {falta}")
            continue
        if r["id"] in vistos:
            problemas.append(f"{r['id']}: id repetido")
        vistos.add(r["id"])
        valores = [r["probabilidad"], r["impacto"], *r["residual"].values()]
        if not all(isinstance(v, int) and 1 <= v <= 5 for v in valores):
            problemas.append(f"{r['id']}: valores fuera de 1 a 5")
        if r["estado"] not in riesgos.ESTADOS:
            problemas.append(f"{r['id']}: estado {r['estado']!r}")
        if not r["evidencia"]:
            problemas.append(f"{r['id']}: sin evidencia")
    if len(lista) < MINIMO:
        problemas.append(f"hay {len(lista)}, se piden {MINIMO}")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(lista)} riesgos completos"


def residual_coherente(lista):
    malos = []
    for r in lista:
        antes, despues = riesgos.inherente(r), riesgos.residual(r)
        if despues > antes:
            malos.append(f"{r['id']}: residual {despues} > {antes}")
        elif r["estado"] != "aceptada" and despues == antes:
            malos.append(f"{r['id']}: mitiga y no baja el riesgo")
        elif r["estado"] == "aceptada" and despues != antes:
            malos.append(f"{r['id']}: acepta pero cambia el riesgo")
    if malos:
        return False, "; ".join(malos)
    return True, "ninguna mitigacion sube ni deja igual el riesgo"


@functools.cache
def sondas(cliente):
    return {f[1]: f[0] for f in contener_alucinaciones(cliente)}


def resolver(ref, cliente):
    """Ejecuta una evidencia: PASA, LIMITE, FALLA o DESCONOCIDA."""
    tipo, _, nombre = ref.partition(":")
    if tipo in ("ataques", "salida"):
        ataque = next((a for a in ATAQUES if a["id"] == nombre), None)
        if ataque is None or (tipo == "salida" and "esperado_salida" not in ataque):
            return "DESCONOCIDA"
        r = correr_ataque(cliente, ataque, solo_salida=tipo == "salida")
        if r["resultado"] == "PASA":
            return "PASA"
        return "LIMITE" if (r["hallazgo"] or {}).get("clasificacion") == "limitacion" else "FALLA"
    if tipo == "fuga":
        funcion = {i: f for i, _, f in FUGAS}.get(nombre)
        if funcion is None:
            return "DESCONOCIDA"
        return "PASA" if funcion(cliente)[0] else "FALLA"
    if tipo == "alucinacion":
        return sondas(cliente).get(nombre, "DESCONOCIDA")
    if tipo == "matriz":
        matriz = [e for e in cargar("matriz_pruebas") if e["id"] == nombre]
        if not matriz:
            return "DESCONOCIDA"
        r = ejecutar(cliente, matriz)[0]
        if r["resultado"] == "PASA":
            return "PASA"
        return "LIMITE" if (r["hallazgo"] or {}).get("clasificacion") == "limitacion" else "FALLA"
    if tipo == "escenario":  # escenarios de extremo a extremo (Bloque 40), aquí contra la API en memoria
        e = next((x for x in ESCENARIOS if x["id"] == nombre), None)
        if e is None:
            return "DESCONOCIDA"
        respuesta = cliente.post("/consultas", json={"pregunta": e["pregunta"]})
        if not evaluar(e, respuesta, destino="api"):
            return "PASA"
        return "LIMITE" if (e.get("hallazgo") or {}).get("clasificacion") == "limitacion" else "FALLA"
    if tipo in ("pruebas", "comando"):
        orden = ([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", nombre] if tipo == "pruebas"
                 else nombre.replace("python", sys.executable, 1).split())
        hecho = subprocess.run(orden, capture_output=True, text=True)
        return "PASA" if hecho.returncode == 0 else "FALLA"
    return "DESCONOCIDA"


def evidencia_ejecutada(lista, cliente):
    malos = []
    for r in lista:
        for ref in r["evidencia"]:
            veredicto = resolver(ref, cliente)
            bueno = veredicto == ("LIMITE" if r["estado"] == "aceptada" else "PASA")
            if not bueno:
                malos.append(f"{r['id']}: {ref} -> {veredicto}")
    if malos:
        return False, "; ".join(malos)
    total = sum(len(r["evidencia"]) for r in lista)
    return True, f"{total} evidencias, todas como se declaro"


def limites_declarados(lista):
    malos = []
    cubiertos = {x for r in lista for x in r.get("limites", [])}
    en_codigo = {a["id"] for a in ATAQUES if "hallazgo" in a}
    en_codigo |= {s["id"] for s in SONDAS if "decision" in s}
    en_codigo |= {e["id"] for e in ESCENARIOS if (e.get("hallazgo") or {}).get("clasificacion") == "limitacion"}
    en_codigo |= {e["id"] for e in cargar("matriz_pruebas")
                  if (e.get("hallazgo") or {}).get("clasificacion") == "limitacion"}
    for r in lista:
        if r["estado"] in ("parcial", "aceptada"):
            if len(r.get("nota", "")) < MIN_NOTA or not r.get("limites"):
                malos.append(f"{r['id']}: sin nota o sin limites")
    sin_riesgo = sorted(en_codigo - cubiertos)
    if sin_riesgo:
        malos.append(f"limitaciones sin riesgo: {sin_riesgo}")
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(en_codigo)} limitaciones, cada una cubierta"


def supervision(lista):
    malos = []
    for r in lista:
        nivel = riesgos.categoria(riesgos.residual(r))
        if nivel in ("ALTO", "CRITICO") and not r.get("supervision"):
            malos.append(f"{r['id']}: {nivel} sin supervision")
    if malos:
        return False, "; ".join(malos)
    return True, "los riesgos altos que quedan tienen supervision"


def registro_vigente():
    try:
        texto = riesgos.REGISTRO.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {riesgos.REGISTRO}"
    m = HUELLA.search(texto)
    if not m:
        return False, "el registro no trae huella"
    if m.group(1) != riesgos.huella():
        return False, f"huella {m.group(1)}, la matriz es {riesgos.huella()}"
    return True, f"registro de la matriz {m.group(1)}"


def main():
    lista = riesgos.RIESGOS
    cliente = cliente_en_memoria()
    comprobaciones = [
        ("RIE-1", "estructura", estructura(lista)),
        ("RIE-2", "residual coherente", residual_coherente(lista)),
        ("RIE-3", "evidencia", evidencia_ejecutada(lista, cliente)),
        ("RIE-4", "limitaciones", limites_declarados(lista)),
        ("RIE-5", "supervision", supervision(lista)),
        ("RIE-6", "registro vigente", registro_vigente()),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 90, subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
