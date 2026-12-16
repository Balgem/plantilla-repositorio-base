"""Sigue el README al pie de la letra sobre un clon limpio (Bloque 44).

Uso, desde la raíz del repositorio, con todo guardado en git (solo lo que está en un commit llega al clon):
    python probar_en_frio.py

Cinco pasos: clona, ejecuta los comandos de "Instalación", las pruebas, el comando de arranque sin Docker
de "Cómo arrancar" y una consulta. Los comandos se leen del README del clon, no de una lista aparte.

Diferencias con el script de la actividad:
- El entorno virtual y el puerto salen del README ("-m venv .venv", "--port 8001"); la actividad fijaba
  .venv y 8000, y este proyecto arranca en 8001 (el puerto de compose.yaml).
- El arranque puede llevar variables delante ("SERVICIO_SIMULADO=1 python -m uvicorn ..."): con
  "exec " + comando, el shell tomaba la variable por el programa y no arrancaba nada.
- Ninguna variable del bot ni ninguna clave llega desde tu terminal al clon: así se prueba lo que el
  README dice, no lo que tu equipo ya tiene configurado.
- La consulta es la de un viewer ("¿cuánto cuesta el K7?") y espera la fuente del precio.
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.request
from pathlib import Path

from verificar_readme import README, cuerpo_de

WINDOWS = os.name == "nt"
PREGUNTA = "¿cuánto cuesta el K7?"
FUENTE = "02_precio_y_compra.md"
DEL_BOT = ("GEMINI_API_KEY", "API_KEY", "CLAVE_HUELLAS", "ENTORNO", "GEMINI_MODEL", "SERVICIO_SIMULADO",
           "API_TIMEOUT", "API_URL", "PRUEBAS_CON_GEMINI", "PYTHONPATH", "VIRTUAL_ENV", "CRM_ARCHIVO",
           "REPORTE_CHECKPOINTS", "REPORTE_ARCHIVO", "REPORTE_LOGS", "ARCHIVO_APROBACIONES")


def lineas_de_codigo(texto, clave, contiene=None):
    """Líneas del primer bloque de la sección `clave` (o del primero que contenga `contiene`)."""
    cuerpo = cuerpo_de(texto, clave)
    for bloque in cuerpo.split("```")[1::2]:
        lineas = [l.strip() for l in bloque.splitlines()[1:]]
        lineas = [l for l in lineas if l and not l.startswith("#")]
        if contiene is None or any(contiene in l for l in lineas):
            return [l for l in lineas if contiene is None or contiene in l]
    return []


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(orden, shell=True, cwd=carpeta, env=entorno, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    salida = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def carpeta_scripts(venv):
    """Donde el entorno virtual deja pip y uvicorn."""
    return venv / ("Scripts" if WINDOWS else "bin")


def nombre_del_venv(pasos):
    for orden in pasos:
        m = re.search(r"-m venv +(\S+)", orden)
        if m:
            return m.group(1)
    return ".venv"


def con_exec(orden):
    """'A=1 python ...' -> 'A=1 exec python ...': el servicio queda como el proceso que se detiene."""
    m = re.match(r"^((?:[A-Z_][A-Z0-9_]*=\S*\s+)*)(.*)$", orden)
    return f"{m.group(1)}exec {m.group(2)}"


def detener(proceso):
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)], capture_output=True)
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre(puerto):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", puerto)) != 0


def pedir(puerto, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    peticion = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=datos,
                                      headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=30) as r:
        return json.load(r)


def esperar_salud(puerto, proceso):
    for _ in range(60):
        if proceso.poll() is not None:
            return None
        try:
            return pedir(puerto, "/salud")
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 90, subsequent_indent="      "))
    return ok


def recorrido(resultados):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(["git", "clone", "--quiet", ".", str(clon)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        archivos = subprocess.run(["git", "ls-files"], cwd=clon, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace").stdout.split()
        if not paso(resultados, "FRIO-1", "clon limpio", r.returncode == 0 and bool(archivos),
                    f"{len(archivos)} archivos llegan desde git"):
            return
        texto = (clon / README).read_text(encoding="utf-8")
        pasos = [l for l in lineas_de_codigo(texto, "instalacion") if not l.startswith(("source", ".venv\\"))]
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False, "el README no trae comandos de instalacion")
            return
        entorno = {k: v for k, v in os.environ.items() if k not in DEL_BOT}
        entorno["PATH"] = f"{carpeta_scripts(clon / nombre_del_venv(pasos))}{os.pathsep}" + entorno["PATH"]
        entorno["PYTHONUTF8"] = "1"
        for orden in pasos:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False, f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True, f"{len(pasos)} comandos del README terminaron bien")
        codigo, ultima = ejecutar("python -m pytest -q -p no:cacheprovider", clon, entorno)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)
        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False, "el README no dice como arrancar sin Docker")
            return
        m = re.search(r"--port +(\d+)", arranque[0])
        puerto = int(m.group(1)) if m else 8000
        if not puerto_libre(puerto):
            paso(resultados, "FRIO-4", "arranque", False,
                 f"el puerto {puerto} esta ocupado; detiene lo que lo usa (docker compose down)")
            return
        orden = arranque[0] if WINDOWS else con_exec(arranque[0])
        servidor = subprocess.Popen(orden, shell=True, cwd=clon, env=entorno, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        try:
            salud = esperar_salud(puerto, servidor)
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else "el servicio no respondio en 30 segundos")
            if salud:
                r = pedir(puerto, "/consultas", {"pregunta": PREGUNTA})
                paso(resultados, "FRIO-5", "consulta", FUENTE in r.get("fuentes", []),
                     f"fuentes: {r.get('fuentes')}")
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    cumplidas = sum(ok for _, _, ok, _ in resultados)
    print(f"\n{cumplidas} de {len(resultados)} pasos cumplidos")
    return 0 if resultados and all(ok for _, _, ok, _ in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
