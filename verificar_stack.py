"""Verifica la composición completa (Bloque 38): la levanta, la prueba y la apaga.

Uso, desde la raíz del repositorio y con Docker abierto:
    python3 verificar_stack.py

Levanta con docker compose up --build, espera a que todo esté sano, corre la tabla de casos (casos.py)
contra la API publicada, prueba que el chat simulado llega a la API y que avisa cuando la API cae,
y termina con docker compose down (los volúmenes del índice y de los logs se conservan).
Si la API corre simulada (SERVICIO_SIMULADO=1 en .env), omite los casos que necesitan Gemini.
Si cambias los puertos de compose.yaml, cambia también API y CHAT aquí abajo.
"""
import json
import subprocess
import sys

import httpx2

from cliente_externo import correr

API = "http://127.0.0.1:8001"
CHAT = "http://127.0.0.1:8081"
MENSAJE = {"usuario": "viewer_1", "mensaje": "¿cuánto cuesta el K7?"}


def compose(*args):
    r = subprocess.run(["docker", "compose", *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def configuracion_valida():
    codigo, texto = compose("config", "--quiet")
    return (True, "compose.yaml es valido") if codigo == 0 else (False, ultima_linea(texto))


def arranca():
    codigo, texto = compose("up", "-d", "--build", "--wait", "--wait-timeout", "180")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


def servicios_sanos():
    _, texto = compose("ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln.startswith("{")]
    estados = {f["Service"]: f["Health"] or f["State"] for f in filas}
    ok = len(estados) >= 2 and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


def api_responde():
    r = httpx2.get(API + "/salud", timeout=5)
    return r.status_code == 200, f"GET {API}/salud -> {r.json()}"


def chat_llega_a_api():
    r = httpx2.post(CHAT + "/chat", json=MENSAJE, timeout=90)
    ok = r.status_code == 200 and r.json().get("trace_id", "").startswith("trace-")
    return ok, f"POST {CHAT}/chat -> {r.status_code}: {r.text[:70]}"


def casos_pasan():
    modo, filas = correr(API)
    if modo is None:
        return False, "la API no respondio en /salud"
    aplicados = [f for f in filas if f[1] != "OMITE"]
    bien = sum(1 for f in aplicados if f[1] == "PASA")
    malos = [f[0]["id"] for f in aplicados if f[1] == "FALLA"]
    detalle = f" (fallan {malos})" if malos else ""
    return bien == len(aplicados), f"{bien} de {len(aplicados)} casos en modo {modo}{detalle}"


def chat_detecta_api_caida():
    # La interfaz de la lección seguía "healthy" con la API apagada; esta no.
    compose("stop", "api")
    r = httpx2.get(CHAT + "/salud", timeout=10)
    return r.status_code == 503, f"con la API detenida, GET {CHAT}/salud -> {r.status_code}"


def baja_limpia():
    compose("down")
    _, restantes = compose("ps", "-a", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


COMPROBACIONES = [
    ("STK-1", "compose.yaml valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "el chat llega a la API", chat_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "el chat avisa si la API cae", chat_detecta_api_caida),
    ("STK-8", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}", flush=True)
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:  # sin composición válida o sin arranque, lo demás no tiene sentido
                break
    finally:
        compose("down")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
