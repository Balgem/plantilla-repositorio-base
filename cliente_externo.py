"""Corre la tabla de casos (casos.py) contra la API en marcha, con un cliente HTTP real (Bloque 36).

Uso, con la API corriendo en otra terminal (python3 main.py api):
    python3 cliente_externo.py                         http://127.0.0.1:8000
    python3 cliente_externo.py http://127.0.0.1:8001

Si la API corre simulada (/salud dice "modo": "simulado"), omite los casos que necesitan Gemini.
"""
import sys

import httpx2

from casos import CASOS, ejecutar_caso

TIEMPO_MAXIMO = 30  # segundos: con Gemini, la primera consulta además carga el índice


def modo_del_servicio(cliente):
    """'gemini' o 'simulado' según /salud; None si lo que responde no es este servicio."""
    r = cliente.get("/salud")
    if r.status_code != 200:
        print(f"El servicio respondió con estado {r.status_code} en /salud.")
        return None
    return r.json().get("modo", "gemini")


def correr(base_url):
    """Devuelve el modo y una fila (caso, veredicto, estado) por caso; veredicto: PASA, FALLA u OMITE."""
    filas = []
    with httpx2.Client(base_url=base_url, timeout=TIEMPO_MAXIMO) as cliente:
        modo = modo_del_servicio(cliente)
        if modo is None:
            return None, []
        for caso in CASOS:
            if caso.get("necesita_gemini") and modo == "simulado":
                filas.append((caso, "OMITE", None))
                continue
            ok, estado, _ = ejecutar_caso(cliente, caso)
            filas.append((caso, "PASA" if ok else "FALLA", estado))
    return modo, filas


def correr_o_salir(base_url):
    """correr() con mensajes claros, sin traceback, si el servicio no está o no responde a tiempo."""
    try:
        return correr(base_url)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base_url}. Arranca el servicio: python3 main.py api")
    except httpx2.TimeoutException:
        sys.exit(f"{base_url} no respondió en {TIEMPO_MAXIMO} s.")
    except httpx2.UnsupportedProtocol:
        sys.exit(f"La dirección debe empezar con http:// (por ejemplo, http://{base_url}).")


def main(base_url):
    modo, filas = correr_o_salir(base_url)
    if modo is None:
        return False
    for caso, veredicto, estado in filas:
        obtenido = "solo con Gemini" if veredicto == "OMITE" else f"obtenido {estado}"
        print(f"{veredicto:<5} {caso['id']} {caso['metodo']} {caso['ruta']} -> esperado {caso['estado']}, {obtenido}")
    aplicados = [f for f in filas if f[1] != "OMITE"]
    cumplidos = sum(1 for f in aplicados if f[1] == "PASA")
    print(f"\n{cumplidos} de {len(aplicados)} casos cumplidos (servicio en modo {modo})")
    return cumplidos == len(aplicados)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    sys.exit(0 if main(base) else 1)
