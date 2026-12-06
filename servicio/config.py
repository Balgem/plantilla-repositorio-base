"""Configuración de la API, leída del entorno cuando se necesita, nunca al importar (Bloque 38).

Así el servicio arranca sin clave (/docs y /salud funcionan) y solo falla la llamada que la necesita.
La clave se acepta como GEMINI_API_KEY o API_KEY (src/configuracion.py).
"""
import os
from pathlib import Path

from dotenv import dotenv_values

from configuracion import NOMBRES_CLAVE

ARCHIVO_ENV = Path(__file__).resolve().parent.parent / ".env"


class ConfiguracionIncompleta(Exception):
    """Falta una variable de entorno obligatoria."""


def _variable(nombre):
    """Del entorno (en el contenedor, --env-file) o, si no está, del .env de mi equipo.

    Lee el .env sin cargarlo en os.environ, para que consultar /salud no cambie el entorno del proceso.
    """
    valor = os.environ.get(nombre)
    if valor is None and ARCHIVO_ENV.exists():
        valor = dotenv_values(ARCHIVO_ENV).get(nombre)
    return valor or None


def entorno():
    """Configuración, no secreto: tiene valor por omisión."""
    return _variable("ENTORNO") or "desarrollo"


def _clave():
    return next((v for v in map(_variable, NOMBRES_CLAVE) if v), None)


def modelo_configurado():
    """Dice si hay clave, nunca cuál es."""
    return _clave() is not None


def clave_modelo():
    """La clave, solo cuando se necesita. Un secreto no tiene valor por omisión: si falta, es un error."""
    clave = _clave()
    if not clave:
        raise ConfiguracionIncompleta(f"Falta la variable de entorno {' o '.join(NOMBRES_CLAVE)}.")
    return clave
