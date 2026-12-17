"""Calcula el puntaje del Gate 3 con la evidencia del proyecto.

Uso, desde la raíz del repositorio:
    python verificar_gate3.py                         sin Docker: el resultado es provisional
    python verificar_gate3.py --con-docker            también lo que vive en los contenedores
    python verificar_gate3.py --con-docker --escribir además guarda docs/gate3.md

No repite ninguna comprobación: ejecuta los verificadores del proyecto, lee cuántas cumplió cada uno y las
agrupa por criterio de rubrica_gate3.py. Con --con-docker maneja los contenedores: parte con todo apagado
(la prueba en frío usa el puerto 8001), "stack" levanta y apaga la solución, se vuelve a levantar para
"ejecucion" y "registro", y al terminar la deja apagada. Código de salida: 0 APRUEBA, 1 NO APRUEBA,
2 PROVISIONAL.

Diferencias con el verificador de la actividad:
- Las órdenes son las de este proyecto: "servicio" es verificar_servicio.py --simulado (sin clave ni costo)
  e "ia" son las pruebas del RAG, de los filtros, del agente y del reporte con aprobación.
- Docker se levanta en modo simulado (SERVICIO_SIMULADO=1): verificar_ejecucion.py lo exige, y así ninguna
  comprobación gasta la clave de Gemini.
- El tope por fuente es de 600 s: la prueba en frío instala las dependencias en un clon limpio.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from rubrica_gate3 import CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL

INFORME = Path("docs/gate3.md")
TOPE_DE_UNA_FUENTE = 600
PY = sys.executable
IA = [
    "tests/parciales/test_fundamentacion.py", "tests/parciales/test_filtro_salida.py",
    "tests/parciales/test_filtro_documentos.py", "tests/parciales/test_inyeccion.py",
    "tests/parciales/test_publicacion.py", "tests/parciales/test_salida_modelo.py",
    "tests/parciales/test_mensajes.py", "tests/parciales/test_chunks.py",
    "tests/parciales/test_seguridad_salida.py", "tests/test_recuperacion.py", "tests/test_logging_rag.py",
    "tests/test_evaluacion_recuperacion.py", "tests/test_agente_con_herramientas.py",
    "tests/test_grafo_reporte.py", "tests/test_reporte_marca.py", "tests/test_interesados_y_reporte.py",
]
# fuente -> (orden, requiere Docker)
FUENTES = {
    "ficha": ([PY, "verificar_ficha_completa.py"], False),
    "decisiones": ([PY, "verificar_decisiones.py"], False),
    "frio": ([PY, "probar_en_frio.py"], False),
    "demo": ([PY, "ensayo_demo.py"], False),
    "respaldo": ([PY, "ensayo_demo.py", "--comprobar"], False),
    "mitigaciones": ([PY, "verificar_mitigaciones.py"], False),
    "ia": ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *IA], False),
    "servicio": ([PY, "verificar_servicio.py", "--simulado"], False),
    "api_md": ([PY, "generar_api_md.py", "--comprobar"], False),
    "dockerfile": ([PY, "verificar_dockerfile.py"], False),
    "compose": ([PY, "verificar_entrega.py"], False),
    "pytest": ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], False),
    "matriz": ([PY, "verificar_matriz.py"], False),
    "parciales": ([PY, "verificar_parciales.py"], False),
    "riesgos": ([PY, "verificar_riesgos.py"], False),
    "secretos": ([PY, "buscar_secretos.py"], False),
    "readme": ([PY, "verificar_readme.py"], False),
    "transferencia": ([PY, "verificar_transferencia.py"], False),
    "guion": ([PY, "medir_guion.py"], False),
    "stack": ([PY, "verificar_stack.py"], True),
    "ejecucion": ([PY, "verificar_ejecucion.py"], True),
    "registro": ([PY, "verificar_registro.py"], True),
}
LIMITES_DEL_INFORME = [
    "Que la presentacion se haya construido: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto "
    "y 8 segundos de teclado por paso.",
    "Que las respuestas con Gemini sean como las del modo simulado: la demo, el respaldo y casi todas las "
    "comprobaciones corren sin clave.",
    "Que los criterios no compensables sean los definitivos: son una propuesta del equipo de diseno "
    "instruccional que el validador debe confirmar.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que viva en los contenedores, si el modo fue sin Docker.",
]
CUMPLIDAS = re.compile(r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)")
SIMULADO = {**os.environ, "SERVICIO_SIMULADO": "1"}


def cifras_de_pytest(salida):
    cuentas = {}
    for clave in ("passed", "failed", "error"):
        cuentas[clave] = sum(int(n) for n in re.findall(rf"(\d+) {clave}", salida))
    return cuentas["passed"], sum(cuentas.values())


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cumplidas, total = cifras_de_pytest(salida)
        if total:
            return cumplidas, total
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo falló después de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    """La primera línea que explica un fallo, ya sin sangrías."""
    lineas = salida.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith(("FALLA", "FAILED")):
            causa = [linea.split(" ", 1)[1].strip()]
            for siguiente in lineas[i + 1:]:
                if not siguiente.startswith("      "):
                    break
                causa.append(siguiente.strip())
            return " ".join(causa)
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def correr_fuente(nombre):
    """(cumplidas, total, causa del primer fallo o cadena vacía)."""
    orden, docker = FUENTES[nombre]
    entorno = {**(SIMULADO if docker else os.environ), "PYTHONUTF8": "1"}
    try:
        r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=entorno, timeout=TOPE_DE_UNA_FUENTE)
    except subprocess.TimeoutExpired:
        return 0, 1, f"tardo mas de {TOPE_DE_UNA_FUENTE} s"
    salida = r.stdout + r.stderr
    cumplidas, total = leer_cifras(salida, r.returncode, "pytest" in orden)
    causa = primera_causa(salida, r.returncode)
    return cumplidas, total, causa if cumplidas != total else ""


def puntuar(resultados):
    """[(criterio, puntos, evidencia)] con la media por fuente."""
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        fracciones = [resultados[f][0] / resultados[f][1] for f in usadas]
        puntos = c["peso"] * sum(fracciones) / len(fracciones)
        evidencia = ", ".join(f"{f} {resultados[f][0]}/{resultados[f][1]}" for f in usadas)
        filas.append((c, puntos, evidencia))
    return filas


def no_compensables_que_fallan(resultados):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue  # solo lo confirma el evaluador
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [f for f in usadas if resultados[f][0] != resultados[f][1]]
        if not usadas:
            fallan.append((nc, "sin evidencia"))
        elif rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
    return fallan


def decidir(puntaje, fallan, omitidas):
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", "faltan las comprobaciones con Docker: " + ", ".join(omitidas)
    return "APRUEBA", f"puntaje de al menos {UMBRAL} y nada que falle"


def nota(puntaje):
    """Nota de 1,0 a 7,0 con 60 % de exigencia: UMBRAL puntos dan 4,0."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    """[(id, qué confirma)] de lo que ningún programa puede comprobar."""
    return [(nc["id"], nc["evaluador"]) for nc in NO_COMPENSABLES if "evaluador" in nc]


def entregables_que_faltan():
    faltan = []
    for nombre, archivos in ENTREGABLES:
        ausentes = [a for a in archivos if not Path(a).is_file()]
        if ausentes:
            faltan.append((nombre, ausentes))
    return faltan


def huella(resultados):
    return hashlib.sha256(json.dumps(resultados, sort_keys=True).encode()).hexdigest()[:12]


def informe(modo, resultados, filas, puntaje, fallan, veredicto, causas=None):
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    lineas = [
        "# Informe del Gate 3", "",
        f"Fecha: {datetime.date.today().isoformat()}",
        f"Modo: {modo}",
        f"Huella de la evidencia: {huella(resultados)}",
        f"Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
        f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4.0)",
        f"Resultado: {veredicto[0]} ({veredicto[1]})", "",
        "Generado por `python verificar_gate3.py --escribir`. Cada fila sale de ejecutar un verificador del "
        "proyecto; las órdenes están en `FUENTES` de `verificar_gate3.py`.", "",
        "## Criterios", "",
        "| ID | Criterio | Peso | Puntos | Evidencia |",
        "|----|----------|------|--------|-----------|",
    ]
    for c, puntos, evidencia in filas:
        lineas.append(f"| {c['id']} | {c['nombre']} | {c['peso']} | {puntos:.1f} | {evidencia} |")
    if causas:
        lineas += ["", "## Lo que falla", "", "| Fuente | Primera causa |", "|--------|---------------|"]
        lineas += [f"| {f} | {c.replace('|', '/')} |" for f, c in causas.items()]
    lineas += ["", "## No compensables", "", "| ID | Criterio | Estado |", "|----|----------|--------|"]
    for nc in NO_COMPENSABLES:
        sin_programa = "cumple" if nc["fuentes"] else "lo confirma el evaluador"
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {rotos.get(nc['id'], sin_programa)} |")
    lineas += ["", "## Lo que confirma el evaluador", "", "| ID | Que confirma |", "|----|--------------|"]
    lineas += [f"| {id_} | {que} |" for id_, que in confirma_el_evaluador()]
    lineas += ["", "## Entregables", "", "| Entregable | Archivos |", "|------------|----------|"]
    lineas += [f"| {nombre} | {', '.join(archivos)} |" for nombre, archivos in ENTREGABLES]
    lineas += ["", "## Lo que este informe no demuestra", ""]
    lineas += [f"- {limite}" for limite in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    print(textwrap.fill(f"{marca} {nombre} {detalle}", 70, subsequent_indent="      "))


def bajar():
    subprocess.run(["docker", "compose", "down"], capture_output=True, text=True, encoding="utf-8",
                   errors="replace")


def levantar():
    """Vuelve a levantar la solución, en modo simulado; devuelve la causa si no pudo."""
    r = subprocess.run(["docker", "compose", "up", "-d", "--build", "--wait", "--wait-timeout", "120"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=SIMULADO)
    if r.returncode == 0:
        return ""
    lineas = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def correr_todas(con_docker):
    resultados, omitidas, causas = {}, [], {}
    if con_docker:
        bajar()
    try:
        for nombre, (_, docker) in FUENTES.items():
            if docker and not con_docker:
                omitidas.append(nombre)
                imprimir("OMITE", nombre, "-> requiere Docker")
                continue
            cumplidas, total, causa = correr_fuente(nombre)
            resultados[nombre] = (cumplidas, total)
            detalle = f"-> {cumplidas} de {total}" + (f": {causa}" if causa else "")
            if causa:
                causas[nombre] = causa
            imprimir("PASA " if cumplidas == total else "FALLA", nombre, detalle)
            if con_docker and nombre == "stack":
                causa = levantar()
                if causa:
                    imprimir("FALLA", "levantar", "-> " + causa)
    finally:
        if con_docker:
            bajar()
    return resultados, omitidas, causas


def main(argumentos):
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows no escribe todos los caracteres
    con_docker = "--con-docker" in argumentos
    faltan = entregables_que_faltan()
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        print(f"\n{len(faltan)} de {len(ENTREGABLES)} entregables incompletos: no hay nada que evaluar")
        return 1
    resultados, omitidas, causas = correr_todas(con_docker)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<40} {puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})")
    print(f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4.0)")
    fallan = no_compensables_que_fallan(resultados)
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue
        motivo = rotos.get(nc["id"])
        imprimir("FALLA" if motivo else "PASA ", nc["id"], nc["nombre"] + (f" -> {motivo}" if motivo else ""))
    for id_, que in confirma_el_evaluador():
        imprimir("EVALUA", id_, "-> " + que)
    veredicto = decidir(puntaje, fallan, omitidas)
    print()
    imprimir("Resultado:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        modo = "con Docker" if con_docker else "sin Docker"
        INFORME.write_text(informe(modo, resultados, filas, puntaje, fallan, veredicto, causas), encoding="utf-8")
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
