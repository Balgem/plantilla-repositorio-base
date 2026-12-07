"""Genera docs/registro_ejecucion.md con la evidencia de una corrida completa (Bloque 41).

Uso, con el código confirmado en git y la composición levantada:
    SERVICIO_SIMULADO=1 docker compose up -d --build --wait     (o sin la variable, con Gemini)
    python3 registrar_ejecucion.py

Escribe solo la zona automática (entre AUTO:INICIO y AUTO:FIN); lo que esté fuera se conserva.
Diferencias con el generador de la lección:
- El modo de los embeddings y del modelo no se declara a mano: se lee de /salud ("simulado" o "gemini").
- Compara una huella de los archivos de mi carpeta con la de los mismos archivos DENTRO de cada contenedor:
  un commit nuevo sin "--build" deja corriendo el código anterior y el registro lo dice.
- Se niega a registrar si no responden el chat Y la API (la lección solo miraba la interfaz).
- "Python" distingue el de la terminal (corre pytest y los escenarios) del de los contenedores.
- Avisa si alguna sección manual sigue con [COMPLETAR].
"""

import datetime
import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import ASIGNACION, CLAVE_GOOGLE

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

# Lo que va dentro de cada imagen (los COPY de cada Dockerfile), para comparar la carpeta con el contenedor.
CODIGO_EN_IMAGEN = {
    "api": ["prompts", "corpus", "src", "servicio_rag.py", "servicio"],
    "chat": ["main.py"],  # relativo a interfaz/ en la carpeta, y a /app en el contenedor
}
CARPETA_DE = {"api": Path("."), "chat": Path("interfaz")}

# Piezas cuyo modo no cambia entre corridas. Lo declaro yo.
COMPONENTES_FIJOS = [
    ("Chat simulado", "real", "contenedor bot-k7/chat: POST /chat, como un viewer"),
    ("API", "real", "contenedor bot-k7/api: POST /consultas"),
    ("Corpus", "real", "6 documentos de corpus/campana_k7/"),
    ("Índice", "real", "Chroma, construido al arrancar con los embeddings activos"),
    ("Chat de Twitch", "respaldo", "no conectado: lo reemplaza el chat simulado (ver docs/respaldos.md)"),
]
# Piezas cuyo modo depende de cómo se levantó la composición: se leen de /salud.
SEGUN_MODO = {
    "simulado": [
        ("Embeddings", "simulado", "EmbeddingsPorPalabras (src/simulacion.py), sin red ni clave"),
        ("Modelo", "simulado", "modelo simulado de src/simulacion.py, sin red ni clave"),
    ],
    "gemini": [
        ("Embeddings", "real", "embeddings de Gemini"),
        ("Modelo", "real", "Gemini (GEMINI_MODEL del .env)"),
    ],
}

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra. Nombra las piezas simuladas y de respaldo.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""

HUELLA = """
import hashlib, sys
from pathlib import Path
h = hashlib.sha256()
for raiz in sys.argv[1:]:
    p = Path(raiz)
    archivos = [p] if p.is_file() else sorted(x for x in p.rglob('*') if x.is_file())
    for a in archivos:
        if '__pycache__' in a.parts or a.suffix == '.pyc':
            continue
        h.update(a.as_posix().encode()); h.update(a.read_bytes())
print(h.hexdigest()[:12])
"""


def comando(*args, entrada=None):
    r = subprocess.run(args, capture_output=True, text=True, input=entrada)
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    _, cambios = comando("git", "status", "--porcelain", "--", ".", f":!{REGISTRO}")
    return f"{hash_corto} ({'con cambios sin confirmar' if cambios else 'sin cambios'})"


def huella_local(servicio):
    r = subprocess.run([sys.executable, "-c", HUELLA, *CODIGO_EN_IMAGEN[servicio]],
                       capture_output=True, text=True, cwd=CARPETA_DE[servicio])
    return r.stdout.strip()


def huella_contenedor(servicio):
    """Devuelve (huella, None) o (None, motivo): la última línea del error, si el comando falla dentro."""
    codigo, salida = comando("docker", "compose", "exec", "-T", servicio, "python", "-c", HUELLA,
                             *CODIGO_EN_IMAGEN[servicio])
    lineas = salida.splitlines()
    if codigo == 0 and lineas:
        return lineas[-1], None
    return None, (lineas[-1] if lineas else f"codigo {codigo}").replace("|", "/")[:120]


def codigo_en_contenedores():
    distintos = []
    for servicio in CODIGO_EN_IMAGEN:
        en_contenedor, motivo = huella_contenedor(servicio)
        if en_contenedor is None:
            distintos.append(f"{servicio} no se pudo leer ({motivo})")
        elif en_contenedor != huella_local(servicio):
            distintos.append(servicio)
    if distintos:
        return f"DISTINTO en {', '.join(distintos)}: reconstruir con --build"
    return "igual al de la carpeta (api y chat)"


def python_contenedor():
    codigo, salida = comando("docker", "compose", "exec", "-T", "api", "python", "--version")
    return salida.replace("Python ", "") if codigo == 0 else "desconocido"


def imagenes():
    _, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln.startswith("{")]
    return ", ".join(f"{f['Image']} ({f['Health'] or f['State']})" for f in filas)


def salud_api():
    try:
        return httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5).json()
    except (httpx2.HTTPError, ValueError):
        return {}


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    omitidas = re.search(r"(\d+) skipped", texto)
    return tuple(int(m.group(1)) if m else 0 for m in (pasan, fallan, omitidas))


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [ln for ln in BITACORA.read_text(encoding="utf-8").splitlines()
             if ln.startswith("| ") and ln[2].isdigit()]
    return len(filas), sum(1 for ln in filas if "| conservar |" in ln)


def zona_automatica():
    salud = salud_api()
    modo = salud.get("modo", "desconocido")
    resultados = ee.correr("chat")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    pasan, fallan, omitidas = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    componentes = COMPONENTES_FIJOS + SEGUN_MODO.get(
        modo, [("Embeddings y modelo", "desconocido", "la API no dijo su modo en /salud")])
    lineas = [
        "## Ejecución",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Código en los contenedores | {codigo_en_contenedores()} |",
        f"| Modo de la API (/salud) | modo {modo} · entorno {salud.get('entorno', '?')} · modelo {salud.get('modelo', '?')} |",
        f"| Python | terminal {platform.python_version()}; contenedor {python_contenedor()} |",
        f"| Imágenes | {imagenes()} |",
        "| Comando | `SERVICIO_SIMULADO=1 docker compose up -d --build --wait` y `python3 registrar_ejecucion.py` |"
        if modo == "simulado" else
        "| Comando | `docker compose up -d --build --wait` y `python3 registrar_ejecucion.py` |",
        "",
        "## Componentes",
        "",
        "| Componente | Modo | Detalle |",
        "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in componentes]
    lineas += [
        "",
        "## Resultados",
        "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por el chat simulado).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan ({omitidas} omitidas).",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |",
        "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"]).replace("|", "/")
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))


def armar(zona, previo):
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    caidos = []
    for nombre, base in ee.DESTINOS.items():
        try:
            if httpx2.get(base + "/salud", timeout=5).status_code != 200:
                caidos.append(nombre)
        except httpx2.HTTPError:
            caidos.append(nombre)
    if caidos:
        print(f"La solución no responde ({', '.join(caidos)}): ejecuta docker compose up -d --wait")
        return 1
    zona = zona_automatica()
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribió.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    if "[COMPLETAR]" in texto.partition(FIN)[2]:
        print("Aviso: quedan secciones manuales con [COMPLETAR]; escríbelas debajo de AUTO:FIN.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
