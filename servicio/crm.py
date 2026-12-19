"""CRM simulado: los viewers interesados, su link y sus visitas, guardados en un archivo JSON.

Va en un archivo y no en memoria para que lo compartan todas las peticiones, sobreviva a un reinicio y el
reporte lo pueda leer al final. Queda en logs/ (fuera de git) porque tiene nombres de viewers. Del mensaje se
guarda solo la huella y el largo.

Se lee y se escribe con un candado: si el mismo viewer escribe dos veces al mismo tiempo, igual queda un solo
registro (CA-04).
"""
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO_POR_OMISION = RAIZ / "logs" / "crm_simulado.json"
LINK_OFICIAL = "https://ejemplo.cl/r/k7"
# Nombre de usuario de Twitch: letras, números y guion bajo, hasta 25. El código del link es el mismo
# nombre en minúsculas (decisión D-11; su costo es LIM-07).
USUARIO = re.compile(r"^[A-Za-z0-9_]{1,25}$")

_candado = threading.Lock()


def archivo() -> Path:
    """Se lee del entorno en cada uso: las pruebas y los ejecutores en memoria lo cambian por uno temporal."""
    return Path(os.getenv("CRM_ARCHIVO") or ARCHIVO_POR_OMISION)


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _vacio() -> dict:
    return {"interesados": {}, "intentos": []}


def _leer() -> dict:
    ruta = archivo()
    if not ruta.exists():
        return _vacio()
    datos = json.loads(ruta.read_text(encoding="utf-8") or "{}")
    return {**_vacio(), **datos}


def _escribir(datos: dict) -> None:
    """Escribe en un temporal y lo reemplaza: si el proceso muere a la mitad, el archivo anterior queda entero."""
    ruta = archivo()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=ruta.parent, delete=False, suffix=".tmp") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.replace(f.name, ruta)


def codigo_de(usuario: str) -> str:
    return usuario.lower()


def registrar_interes(usuario: str, huella_mensaje: str, largo_mensaje: int, cantidad: int = 1) -> tuple[dict, bool]:
    """Registra a un viewer interesado una sola vez (CA-04). Devuelve (registro, es_nuevo).

    Si ya estaba, actualiza la cantidad, como registrar_interes_compra del agente (Módulo 2)."""
    codigo = codigo_de(usuario)
    with _candado:
        datos = _leer()
        registro = datos["interesados"].get(codigo)
        nuevo = registro is None
        if nuevo:
            registro = {"usuario": usuario, "codigo": codigo, "cantidad": cantidad, "visitas": 0,
                        "registrado": _ahora()}
        registro.update({"cantidad": cantidad, "actualizado": _ahora(),
                         "mensaje_huella": huella_mensaje, "mensaje_largo": largo_mensaje})
        datos["interesados"][codigo] = registro
        _escribir(datos)
    return dict(registro), nuevo


def registrar_intento(huella_usuario: str, patrones: list[str]) -> None:
    """Un mensaje de interés que intentaba manipular al bot (RF-06): no se registra al viewer, sí el intento."""
    with _candado:
        datos = _leer()
        datos["intentos"].append({"viewer": huella_usuario, "patrones": patrones, "momento": _ahora()})
        _escribir(datos)


def registrar_visita(codigo: str) -> dict | None:
    """Suma una visita al link de ese código (CA-07). None si el código no existe: no se registra nada (CA-08)."""
    codigo = codigo.lower()
    with _candado:
        datos = _leer()
        registro = datos["interesados"].get(codigo)
        if registro is None:
            return None
        registro["visitas"] += 1
        registro["ultima_visita"] = _ahora()
        _escribir(datos)
    return dict(registro)


def interesado(codigo: str) -> dict | None:
    with _candado:
        return _leer()["interesados"].get(codigo.lower())


def contenido() -> dict:
    """Todo el CRM (para el reporte y las pruebas)."""
    with _candado:
        return _leer()
