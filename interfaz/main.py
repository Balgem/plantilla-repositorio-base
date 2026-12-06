"""Chat simulado del stream (Bloque 38): el segundo servicio de la composición.

Hace de chat de Twitch para probar el bot sin conectarse a la plataforma (en el MVP el mensaje
llega por HTTP, sección 3 de la ficha). Un viewer escribe su nombre y su mensaje; este servicio
lo manda a la API (POST /consultas) y devuelve la respuesta como la publicaría el bot: "@usuario ...".

Diferencias con la interfaz de la lección, a propósito:
- El mensaje viaja en el cuerpo de un POST, no en la dirección: uvicorn registra la dirección de
  cada petición, y un mensaje del chat puede traer datos personales (RNF-02).
- /salud consulta la salud de la API: si la API cae, este servicio deja de estar "healthy".
- La espera por la API es configurable (API_TIMEOUT, 60 s): con Gemini, la primera consulta
  construye el índice y tarda más que los 5 s de la lección.
- Un tiempo de espera agotado responde 504, no 502: "la API no contesta a tiempo" no es lo mismo
  que "no se pudo contactar a la API".
- Los errores de validación usan el mismo formato que la API y no repiten lo que envió el viewer
  (FastAPI, por omisión, devuelve el valor recibido en "input").
"""
import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

API_URL = os.environ.get("API_URL", "http://api:8000").rstrip("/")
API_TIMEOUT = float(os.environ.get("API_TIMEOUT", "60"))
SIN_RESPUESTA = "(sin respuesta)"  # lo que devuelve la API cuando el bot no debe publicar nada

app = FastAPI(title="Chat simulado del bot K7", version="0.1.0")


class MensajeChat(BaseModel):
    usuario: str = Field(min_length=1, max_length=25, pattern=r"^\w+$",
                         description="Nombre del viewer (en Twitch: hasta 25 letras, números o _).",
                         examples=["viewer_1"])
    mensaje: str = Field(description="El mensaje tal como lo escribió en el chat. "
                                     "La API valida el largo.", examples=["¿cuánto cuesta el K7?"])


def llamar_api(metodo, ruta, cuerpo=None, timeout=API_TIMEOUT):
    """Devuelve (estado, datos). Lanza TimeoutError u OSError si la API no contesta."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(API_URL + ruta, data=datos, method=metodo,
                                      headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def error(estado, codigo, mensaje, campos=None):
    cuerpo = {"codigo": codigo, "mensaje": mensaje}
    if campos:
        cuerpo["campos"] = campos
    return JSONResponse(cuerpo, status_code=estado)


@app.exception_handler(RequestValidationError)
def entrada_invalida(_: Request, exc: RequestValidationError):
    campos = [{"campo": ".".join(str(p) for p in e["loc"] if p != "body") or "cuerpo",
               "tipo": e["type"], "problema": e["msg"]} for e in exc.errors()]
    return error(422, "entrada_invalida", "El mensaje del chat no es válido.", campos)


@app.get("/salud")
def salud():
    try:
        estado, datos = llamar_api("GET", "/salud", timeout=3)
    except OSError:
        return JSONResponse({"estado": "degradado", "api": "no responde", "api_url": API_URL},
                            status_code=503)
    if estado != 200:
        return JSONResponse({"estado": "degradado", "api": f"responde {estado}"}, status_code=503)
    return {"estado": "ok", "api": "ok", "modo": datos.get("modo")}


@app.post("/chat")
def chat(entrada: MensajeChat):
    try:
        estado, datos = llamar_api("POST", "/consultas", {"pregunta": entrada.mensaje})
    except TimeoutError:
        return error(504, "api_sin_respuesta",
                     f"La API no respondió en {API_TIMEOUT:.0f} s. Si es la primera consulta con "
                     "Gemini, el índice se está construyendo: vuelve a intentar.")
    except OSError:
        return error(502, "api_no_disponible", f"No se pudo contactar a la API en {API_URL}.")
    if estado != 200:
        return JSONResponse(datos, status_code=estado)  # 422 o 503 de la API, con su formato común
    publica = datos["respuesta"] != SIN_RESPUESTA
    return {
        "usuario": entrada.usuario,
        "publica": publica,
        "mensaje_bot": f"@{entrada.usuario} {datos['respuesta']}" if publica else None,
        "fuentes": datos["fuentes"],
        "trace_id": datos["trace_id"],
    }


PAGINA = """<!doctype html>
<html lang="es"><meta charset="utf-8">
<title>Chat simulado · bot K7</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem;color:#1f2328}
 #chat{border:1px solid #d0d7de;border-radius:8px;height:360px;overflow-y:auto;padding:.75rem;background:#f6f8fa}
 .linea{margin:.35rem 0}.viewer{color:#8250df;font-weight:600}.bot{color:#0969da;font-weight:600}
 .meta{color:#656d76;font-size:.8rem}.error{color:#cf222e}
 form{display:flex;gap:.5rem;margin-top:.75rem}input{padding:.45rem;border:1px solid #d0d7de;border-radius:6px}
 #mensaje{flex:1}button{padding:.45rem .9rem;border:0;border-radius:6px;background:#1f883d;color:#fff}
</style>
<h1>Chat simulado del stream</h1>
<p class="meta">Escribe como un viewer. El bot responde con @ solo si el mensaje es sobre el K7.</p>
<div id="chat"></div>
<form id="f">
 <input id="usuario" value="viewer_1" size="12" aria-label="Usuario">
 <input id="mensaje" placeholder="¿cuánto cuesta el K7?" aria-label="Mensaje" maxlength="500">
 <button>Enviar</button>
</form>
<script>
const chat = document.getElementById("chat");
function linea(partes){
  const p = document.createElement("div"); p.className = "linea";
  for (const [clase, texto] of partes){
    const s = document.createElement("span"); s.className = clase; s.textContent = texto; p.append(s);
  }
  chat.append(p); chat.scrollTop = chat.scrollHeight;
}
document.getElementById("f").addEventListener("submit", async (e) => {
  e.preventDefault();
  const usuario = document.getElementById("usuario").value.trim();
  const caja = document.getElementById("mensaje"); const mensaje = caja.value; caja.value = "";
  linea([["viewer", usuario + ": "], ["", mensaje]]);
  try {
    const r = await fetch("/chat", {method: "POST", headers: {"Content-Type": "application/json"},
                                    body: JSON.stringify({usuario, mensaje})});
    const d = await r.json();
    if (!r.ok) { linea([["error", `error ${r.status}: ${d.mensaje || JSON.stringify(d)}`]]); return; }
    if (d.publica) linea([["bot", "bot_k7: "], ["", d.mensaje_bot],
                          ["meta", "  " + (d.fuentes.join(", ") || "sin fuentes")]]);
    else linea([["meta", "(el bot no publica nada) " + d.trace_id]]);
  } catch (err) { linea([["error", "no se pudo contactar al chat simulado"]]); }
});
</script>
</html>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA
