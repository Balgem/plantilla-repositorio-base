"""Muestra la respuesta del servicio a una petición, sin red (Bloque 42).

Uso:
    python3 mirar.py GET /salud
    python3 mirar.py POST /consultas '{"pregunta": "\\u00bfcu\\u00e1nto cuesta el K7?"}'

Usa la aplicación en memoria, en modo simulado si SERVICIO_SIMULADO no está definida. El cuerpo es JSON y
admite escapes \\uXXXX. No sigue redirecciones: muestra el 307 y su dirección.
"""
import json
import os
import sys


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    os.environ.setdefault("SERVICIO_SIMULADO", "1")
    from fastapi.testclient import TestClient

    from servicio.main import app

    metodo, ruta = argumentos[0].upper(), argumentos[1]
    cuerpo = json.loads(argumentos[2]) if len(argumentos) > 2 else None
    r = TestClient(app, follow_redirects=False).request(metodo, ruta, json=cuerpo)
    print(f"estado {r.status_code}")
    if "location" in r.headers:
        print(f"location {r.headers['location']}")
    try:
        print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(r.text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
