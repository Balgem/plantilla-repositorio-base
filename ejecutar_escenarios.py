"""Ejecuta los escenarios de extremo a extremo (Bloque 40).

Uso, con la composición levantada en modo simulado:
    SERVICIO_SIMULADO=1 docker compose up -d --build --wait
    python3 ejecutar_escenarios.py [--destino chat|api] [--dos-veces]

Por omisión entra por el chat simulado (POST /chat, como un viewer); --destino api va directo a la API
(POST /consultas), solo para diagnosticar. Si cambias los puertos de compose.yaml, cámbialos en DESTINOS.

Diferencias con el ejecutor de la lección, porque mi solución tiene otro contrato:
- El chat recibe {"usuario", "mensaje"} por POST (el mensaje no viaja en la dirección: no queda en los logs).
- Un escenario puede declarar "publica": False (el bot no debe publicar nada). Por la API se deduce de la
  respuesta "(sin respuesta)".
- Por el chat, toda respuesta publicada debe empezar con "@viewer_1 ": es el formato del bot en el chat.
- La firma de una corrida incluye el texto de cada respuesta, no solo el estado y los motivos: "mismos
  resultados" significa también "mismas respuestas".
"""

import sys
import time

import httpx2

from escenarios import ESCENARIOS

DESTINOS = {
    "chat": "http://127.0.0.1:8081",
    "api": "http://127.0.0.1:8001",
}
USUARIO = "viewer_1"
SIN_RESPUESTA = "(sin respuesta)"


def enviar(base, pregunta, destino):
    """Hace la petición por el contrato de cada punto de entrada."""
    if destino == "chat":
        return httpx2.post(base + "/chat", json={"usuario": USUARIO, "mensaje": pregunta}, timeout=60)
    return httpx2.post(base + "/consultas", json={"pregunta": pregunta}, timeout=60)


def datos_de(respuesta):
    try:
        datos = respuesta.json()
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def publica_de(datos, destino):
    if destino == "chat":
        return datos.get("publica")
    return datos.get("respuesta") not in (None, SIN_RESPUESTA)


def evaluar(escenario, respuesta, destino="chat"):
    """Devuelve los motivos por los que no se cumple (vacía: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {escenario['estado']}")
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    datos = datos_de(respuesta)
    if "fuentes" in escenario and datos.get("fuentes") != escenario["fuentes"]:
        motivos.append(f"fuentes {datos.get('fuentes')}, se esperaba {escenario['fuentes']}")
    if "publica" in escenario and publica_de(datos, destino) != escenario["publica"]:
        motivos.append(f"publica {publica_de(datos, destino)}, se esperaba {escenario['publica']}")
    if destino == "chat" and respuesta.status_code == 200 and datos.get("publica"):
        if not str(datos.get("mensaje_bot", "")).startswith(f"@{USUARIO} "):
            motivos.append(f"el mensaje del bot no empieza con @{USUARIO}")
    return motivos


def texto_publicado(respuesta, destino):
    datos = datos_de(respuesta)
    return datos.get("mensaje_bot") if destino == "chat" else datos.get("respuesta")


def correr(destino="chat"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta, destino)
            estado, cuerpo = respuesta.status_code, respuesta.text
            publicado = texto_publicado(respuesta, destino)
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo, publicado = 0, "", None
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append({
            "id": e["id"], "categoria": e["categoria"], "estado": estado, "ms": ms,
            "motivos": motivos, "cuerpo": cuerpo, "publicado": publicado, "descripcion": e["descripcion"],
        })
    return resultados


def imprimir(resultados, detalle=False):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} {r['ms']:>5} ms  {r['descripcion']}")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
        if detalle and r["motivos"] and r["publicado"]:
            print(f"      publicó: {r['publicado'][:110]!r}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual en dos corridas: estado, motivos y la respuesta publicada (no los ms)."""
    return [(r["id"], r["estado"], tuple(r["motivos"]), r["publicado"]) for r in resultados]


if __name__ == "__main__":
    destino = "chat"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera, detalle="--detalle" in sys.argv)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
