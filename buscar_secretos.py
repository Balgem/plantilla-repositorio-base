"""Busca secretos donde no deben estar (Bloque 38): en los archivos del repositorio, en git y en la imagen.

Uso:
    python3 buscar_secretos.py [bot-k7:0.2]     (sin imagen, se omite SEC-5)

Los hallazgos se muestran con el valor oculto (3 caracteres y ***), para no imprimir la clave.
"""
import re
import subprocess
import sys
from pathlib import Path

CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# Nombre de variable en mayúsculas con KEY, TOKEN, SECRET, PASSWORD o CLAVE (mi CLAVE_HUELLAS también es secreta).
NOMBRE = r"(?<![A-Za-z0-9_])[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|CLAVE)[A-Z0-9_]*"
NOMBRE_SECRETO = re.compile(NOMBRE)
# En archivos de texto: NOMBRE=valor o NOMBRE: valor, con un valor que no sea una referencia ($VAR, <...>, {{...}}).
ASIGNACION = re.compile(rf"{NOMBRE}\s*[=:]\s*[\"']?([^\s\"'$<{{}}#|,)]{{6,}})")
# En Python: NOMBRE = "valor" (entre comillas), para no confundir una variable del programa con un valor.
ASIGNACION_PY = re.compile(rf"{NOMBRE}\s*=\s*[\"']([^\"'\s]{{6,}})[\"']")
CARPETAS_FUERA = {".git", "venv", ".venv", "__pycache__", ".pytest_cache", "logs", "vectorstore",
                  "checkpoints", "node_modules"}
EXTENSIONES = {".py", ".md", ".txt", ".json", ".jsonl", ".toml", ".yml", ".yaml", ".cfg", ".ini", ".sh",
               ".example", ".ipynb", ".drawio", ""}


def ocultar(valor):
    return valor[:3] + "***"


def archivos():
    """Archivos de texto del repositorio, sin las carpetas que no importan y sin el .env (su lugar legítimo)."""
    for ruta in sorted(Path(".").rglob("*")):
        if any(parte in CARPETAS_FUERA for parte in ruta.parts) or not ruta.is_file():
            continue
        if ruta.name == ".env" or ruta.suffix not in EXTENSIONES:
            continue
        yield ruta


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            for m in regla.finditer(linea):
                hallazgos.append(f"{ruta}:{n} valor {ocultar(m.group(1))}")
    return hallazgos


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def docker_salida(*args):
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True)
    except FileNotFoundError:
        return 1, ""
    return r.returncode, r.stdout.strip()


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore" if codigo == 0 else ".env NO esta en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env" if listado == "" else "git SIGUE el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, _, valor = linea.partition("=")
        if not nombre.lstrip().startswith("#") and NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre.strip())
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    codigo, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    if codigo != 0:
        return False, f"no se pudo revisar {imagen} (¿existe? ¿Docker esta abierto?)"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        if "GPG_KEY=" in linea:  # huella publica de la imagen oficial de Python (variable e historial)
            continue
        for m in ASIGNACION.finditer(linea):
            sospechosos.append(ocultar(m.group(1)))
        sospechosos += [ocultar(m.group()) for m in CLAVE_GOOGLE.finditer(linea)]
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
