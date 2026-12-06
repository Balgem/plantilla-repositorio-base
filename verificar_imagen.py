"""Arranca la imagen del bot y comprueba que responde, no corre como root, no lleva claves y pasa la
tabla de casos (Bloque 37). El contenedor se borra siempre al terminar.

Uso, con Docker en marcha y la imagen ya construida:
    python3 verificar_imagen.py [bot-k7:0.2]                 simulado, sin clave (omite V-01 y V-02)
    python3 verificar_imagen.py [bot-k7:0.2] --con-gemini    con la clave de .env, entregada al arrancar
                                                             (--env-file); corre los 14 casos (Bloque 38)
"""
import json
import os
import re
import subprocess
import sys
import time

import httpx2
from dotenv import dotenv_values

from cliente_externo import correr

CON_GEMINI = "--con-gemini" in sys.argv
ARGUMENTOS = [a for a in sys.argv[1:] if not a.startswith("--")]
IMAGEN = ARGUMENTOS[0] if ARGUMENTOS else "bot-k7:0.2"
ARCHIVO_ENV = ".env"
NOMBRE = "verificacion-imagen"
PUERTO = 8099
BASE = f"http://127.0.0.1:{PUERTO}"
NOMBRES_DE_SECRETO = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CLAVE")
# La imagen oficial de Python define GPG_KEY: es la huella pública con que se verificó Python, no un secreto.
DE_LA_IMAGEN_BASE = {"GPG_KEY"}


def docker(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def problemas_del_env(ruta=ARCHIVO_ENV):
    """Lo que Docker lee distinto que python-dotenv: comillas, comentarios al final y espacios. Sin mostrar valores."""
    problemas = []
    with open(ruta, encoding="utf-8") as archivo:
        for n, linea in enumerate(archivo, start=1):
            linea = linea.rstrip("\n")
            if not linea.strip() or linea.lstrip().startswith("#"):
                continue
            nombre, igual, valor = linea.partition("=")
            if not igual:
                problemas.append(f"línea {n}: sin '='")
            elif nombre != nombre.strip() or nombre.startswith("export "):
                problemas.append(f"línea {n} ({nombre.strip()}): espacios o 'export' en el nombre")
            elif valor[:1] in ("'", '"'):
                problemas.append(f"{nombre}: el valor va entre comillas y Docker las deja como parte del valor")
            elif " #" in valor:
                problemas.append(f"{nombre}: tiene un comentario al final y Docker lo deja como parte del valor")
    return problemas


def arrancar():
    # 127.0.0.1: el puerto queda solo para este equipo, no para toda la red.
    # Los secretos se entregan al crear el contenedor, nunca al construir la imagen.
    variables = ["--env-file", ARCHIVO_ENV] if CON_GEMINI else ["-e", "SERVICIO_SIMULADO=1"]
    codigo, salida = docker("run", "-d", "--name", NOMBRE, "-p", f"127.0.0.1:{PUERTO}:8000", *variables, IMAGEN)
    if codigo != 0:
        print(f"No se pudo arrancar el contenedor: {salida.splitlines()[-1]}")


def esperar(url, segundos=30):
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            if httpx2.get(url, timeout=2).status_code == 200:
                return True
        except httpx2.HTTPError:
            pass
        time.sleep(0.5)
    return False


def existe_imagen():
    codigo, _ = docker("image", "inspect", IMAGEN)
    if codigo != 0:
        return False, f"no existe la imagen {IMAGEN} (construye con: docker build -t {IMAGEN} .)"
    return True, f"imagen {IMAGEN}"


def responde_salud():
    if not esperar(BASE + "/salud"):
        _, registro = docker("logs", "--tail", "5", NOMBRE)
        return False, f"GET /salud no respondió; últimas líneas del contenedor: {registro!r}"
    datos = httpx2.get(BASE + "/salud", timeout=5).json()
    if CON_GEMINI and datos.get("modelo") != "configurado":
        return False, f"/salud dice {datos}: la clave no llegó al contenedor (revisa el .env)"
    return True, f"GET /salud en el puerto {PUERTO}: {datos}"


def usuario_comun():
    _, uid = docker("exec", NOMBRE, "id", "-u")
    return uid not in ("0", ""), f"uid del proceso: {uid}"


def sin_claves():
    _, listado = docker("exec", NOMBRE, "ls", "-a", "/app")
    archivos = listado.split()
    _, entorno = docker("image", "inspect", "-f", "{{json .Config.Env}}", IMAGEN)
    variables = [v.split("=")[0] for v in json.loads(entorno or "[]")]
    sospechosas = [v for v in variables if v not in DE_LA_IMAGEN_BASE
                   and any(s in v.upper() for s in NOMBRES_DE_SECRETO)]
    problemas = [a for a in (".env", ".git") if a in archivos] + sospechosas
    if problemas:
        return False, f"encontrado en la imagen: {problemas}"
    return True, f"contenido de /app: {archivos}; sin variables con nombre de clave"


def casos_pasan():
    modo, filas = correr(BASE)
    aplicados = [f for f in filas if f[1] != "OMITE"]
    bien = sum(1 for f in aplicados if f[1] == "PASA")
    fallados = [f[0]["id"] for f in aplicados if f[1] == "FALLA"]
    detalle = f"{bien} de {len(aplicados)} casos (modo {modo}; {len(filas) - len(aplicados)} omitidos: necesitan Gemini)"
    return bien == len(aplicados) > 0, detalle + (f"; fallan {fallados}" if fallados else "")


def logs_sin_clave():
    _, registro = docker("logs", NOMBRE)
    filtrada = bool(re.search(r"AIza[0-9A-Za-z_\-]{35}", registro))
    if CON_GEMINI:
        valores = [v for k, v in dotenv_values(ARCHIVO_ENV).items() if v and k in ("GEMINI_API_KEY", "API_KEY")]
        filtrada = filtrada or any(v in registro for v in valores)
    return not filtrada, "la clave no aparece en docker logs" if not filtrada else "¡la clave aparece en docker logs!"


def con_salud():
    plantilla = "{{if .State.Health}}{{.State.Health.Status}}{{else}}sin healthcheck{{end}}"
    estado = ""
    for _ in range(30):
        _, estado = docker("inspect", "-f", plantilla, NOMBRE)
        if estado in ("healthy", "sin healthcheck"):
            break
        time.sleep(1)
    return estado == "healthy", f"estado de salud: {estado}"


COMPROBACIONES = [
    ("IMG-1", "la imagen existe", existe_imagen),
    ("IMG-2", "el contenedor responde en /salud", responde_salud),
    ("IMG-3", "no corre como administrador", usuario_comun),
    ("IMG-4", "sin claves ni git dentro", sin_claves),
    ("IMG-5", "la tabla de casos pasa", casos_pasan),
    ("IMG-6", "el contenedor se declara sano", con_salud),
    ("IMG-7", "los logs no muestran la clave", logs_sin_clave),
]


def ejecutar():
    codigo, salida = docker("ps")  # "docker info" puede terminar con código 0 aunque el motor esté apagado
    if codigo != 0 or "Cannot connect" in salida:
        print("Docker no responde: abre Docker Desktop y espera a que diga que está en ejecución.")
        return False
    if CON_GEMINI:
        if not os.path.exists(ARCHIVO_ENV):
            print("No existe .env: cópialo desde .env.example y pon tu clave (o corre sin --con-gemini).")
            return False
        for problema in problemas_del_env():
            print("AVISO:", problema)
    cumplidas = 0
    try:
        docker("rm", "-f", NOMBRE)
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            if i == 1:
                arrancar()
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i == 0 and not ok:
                break
    finally:
        docker("rm", "-f", NOMBRE)
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
