"""Verifica que el README sea completo y que no mienta (Bloque 44).

Uso, desde la raíz del repositorio:
    python verificar_readme.py
Termina con código 0 solo si se cumplen las ocho reglas.

Diferencias con el verificador de la actividad, cada una por algo que en este proyecto pasaba en falso:
- README-2 lee las variables en servicio/, src/, interfaz/ y servicio_rag.py, con getenv, environ.get y
  environ[...], y suma las que se leen en un bucle (NOMBRES_CLAVE: GEMINI_API_KEY o API_KEY). La de la
  actividad solo miraba servicio/*.py con environ.get y no veía ninguna de las de este proyecto. Una
  variable que define compose.yaml (API_URL) puede no estar en .env.example si el README la documenta.
- README-3 reconoce un comando con variables delante ("SERVICIO_SIMULADO=1 python -m uvicorn ..."):
  con la regla original, ese comando no se revisaba.
- README-4 exige que cada ruta citada esté en git, no solo en la carpeta: lo que existe solo en tu equipo
  lo ve aquí, antes de la prueba en frío. No toma por ruta una imagen de Docker (bot-k7/api:0.3).
- README-5 lee puertos publicados en una IP ("127.0.0.1:8001:8000"): la expresión de la actividad solo
  leía "8001:8000" y no encontraba ningún puerto en este compose.yaml.
- README-7 falla también si un comando usa otra versión (python3.12 con la imagen en 3.13).
"""
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import buscar_secretos
from contar_friccion import normal, secciones

sys.path.insert(0, str(Path(__file__).parent / "src"))
from configuracion import NOMBRES_CLAVE  # noqa: E402

README = Path("README.md")
SECCIONES = {
    "requisitos": "Requisitos",
    "instalacion": "Instalación",
    "configuracion": "Configuración",
    "arrancar": "Cómo arrancar",
    "comprobar": "Cómo comprobar",
    "pruebas": "Pruebas",
    "decisiones": "Decisiones",
    "limitaciones": "Limitaciones",
    "estructura": "Estructura",
    "problemas": "Problemas frecuentes",
}
MODULOS = {"pytest", "venv", "uvicorn"}
PERMITIDAS = {".env", ".venv", "venv", "logs/", "vectorstore/", "checkpoints/"}  # se crean al usarlo: no están en git
# Carpetas que el servicio llena al usarse: un archivo dentro (logs/crm_simulado.json) se acepta si git lo ignora.
DE_EJECUCION = ("logs/", "checkpoints/", "vectorstore/")
EXTENSIONES = (".py", ".md", ".yaml", ".txt", ".png", ".json", ".example")
CODIGO = [Path("servicio"), Path("src"), Path("interfaz"), Path("servicio_rag.py")]
LECTURA = re.compile(r"""(?:getenv|environ\.get)\(\s*["']([A-Z][A-Z0-9_]+)["']|environ\[\s*["']([A-Z][A-Z0-9_]+)["']""")
ASIGNACIONES = re.compile(r"^(?:[A-Z_][A-Z0-9_]*=\S*\s+)+")


def cuerpo_de(texto, clave):
    for titulo, cuerpo in secciones(texto).items():
        if clave in titulo:
            return cuerpo
    return ""


def candidatos(texto):
    """Comandos del README: líneas de bloques y código en línea, sin las variables de delante."""
    comandos = []
    for bloque in re.findall(r"```[^\n]*\n(.*?)```", texto, re.S):
        comandos += [l.strip() for l in bloque.splitlines()]
    sin_bloques = re.sub(r"```.*?```", "", texto, flags=re.S)
    comandos += re.findall(r"`([^`\n]+)`", sin_bloques)
    return [ASIGNACIONES.sub("", c) for c in comandos if c and not c.startswith("#")]


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [nombre for clave, nombre in SECCIONES.items() if not any(clave in t for t in titulos)]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    return True, f"{len(SECCIONES)} secciones presentes"


def leidas_en_el_codigo():
    leidas = set(NOMBRES_CLAVE)
    for base in CODIGO:
        for ruta in ([base] if base.is_file() else base.rglob("*.py")):
            for a, b in LECTURA.findall(ruta.read_text(encoding="utf-8")):
                leidas.add(a or b)
    return leidas


def variables(texto):
    declaradas = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", Path(".env.example").read_text(encoding="utf-8"), re.M))
    leidas = leidas_en_el_codigo()
    cuerpo = cuerpo_de(texto, "configuracion")
    lineas = {}
    for n in re.findall(r"`([A-Z][A-Z0-9_]{2,})`", cuerpo):
        lineas.setdefault(n, next(l for l in cuerpo.splitlines() if f"`{n}`" in l))
    problemas = []
    for n in sorted(leidas - declaradas - set(lineas)):
        problemas.append(f"{n} se lee en el codigo y no esta ni en .env.example ni en el README")
    for n in sorted(declaradas - set(lineas)):
        problemas.append(f"{n} no esta documentada en el README")
    for n in sorted(set(lineas) - declaradas - leidas):
        problemas.append(f"{n} esta en el README y no existe")
    etiqueta = re.compile(r"\((secreto|configuracion)\)")
    for n, linea in sorted(lineas.items()):
        if not etiqueta.search(normal(linea)):
            problemas.append(f"{n} no dice si es secreto o dato")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(declaradas | (leidas & set(lineas)))} variables, todas documentadas"


def comandos_validos(texto):
    problemas, vistos = [], 0
    for c in candidatos(texto):
        m = re.match(r"python3? +(-m +(\w+)|(\S+\.py))", c)
        if m:
            vistos += 1
            if m.group(2) and m.group(2) not in MODULOS:
                problemas.append(f"modulo desconocido: {c}")
            if m.group(3) and not Path(m.group(3)).is_file():
                problemas.append(f"no existe {m.group(3)}")
        m = re.match(r"cp +(\S+) +\S+$", c)
        if m:
            vistos += 1
            if not Path(m.group(1)).is_file():
                problemas.append(f"no existe {m.group(1)}")
        m = re.match(r"pip install -r +(\S+)", c)
        if m:
            vistos += 1
            if not Path(m.group(1)).is_file():
                problemas.append(f"no existe {m.group(1)}")
    if vistos == 0:
        return False, "el README no trae ningun comando que ejecutar"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{vistos} comandos apuntan a archivos que existen"


def en_git():
    r = subprocess.run(["git", "ls-files"], capture_output=True, text=True)
    archivos = set(r.stdout.split())
    carpetas = {str(p) + "/" for a in archivos for p in Path(a).parents if str(p) != "."}
    return archivos | carpetas


def ignorada_por_git(ruta):
    return subprocess.run(["git", "check-ignore", "-q", "--no-index", ruta], capture_output=True).returncode == 0


def de_ejecucion(ruta):
    """Un archivo que el servicio crea al usarse, en una carpeta que git ignora: no tiene que existir ni estar en git."""
    return ruta.startswith(DE_EJECUCION) and ignorada_por_git(ruta)


def rutas_validas(texto):
    problemas, vistas, versionado = [], set(), en_git()
    for c in re.findall(r"`([^`\s]+)`", texto):
        if c.startswith(("/", "http")) or c in PERMITIDAS or de_ejecucion(c):
            continue
        if re.search(r"[{}*<>=:]", c):  # plantillas, ejemplos e imágenes de Docker (bot-k7/api:0.3)
            continue
        if "/" in c or c.endswith(EXTENSIONES):
            vistas.add(c)
            if not Path(c.rstrip("/")).exists():
                problemas.append(f"no existe {c}")
            elif c not in versionado and c.rstrip("/") + "/" not in versionado:
                problemas.append(f"{c} existe aqui pero no esta en git")
    if not vistas:
        return False, "el README no cita ningun archivo del proyecto"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{len(vistas)} rutas citadas, todas en git"


def puertos(texto):
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    reales = set(re.findall(r'"(?:[\d.]+:)?(\d+):\d+"', compose))
    citados = set(re.findall(r"127\.0\.0\.1:(\d+)", texto))
    problemas = []
    for p in sorted(reales - citados):
        problemas.append(f"el puerto {p} de compose.yaml no esta")
    for p in sorted(citados - reales):
        problemas.append(f"el README usa {p} y compose.yaml no")
    if not reales:
        problemas.append("no se encontro ningun puerto publicado en compose.yaml")
    if problemas:
        return False, "; ".join(problemas)
    return True, "puertos del README: " + ", ".join(sorted(reales))


def sin_secretos(texto):
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), start=1):
        if buscar_secretos.CLAVE_GOOGLE.search(linea):
            hallazgos.append(f"linea {n}: clave")
        if buscar_secretos.ASIGNACION.search(linea):
            hallazgos.append(f"linea {n}: valor de secreto")
    if hallazgos:
        return False, "; ".join(hallazgos)
    return True, "ninguna clave ni valor de secreto"


def version_de_python(texto):
    docker = Path("Dockerfile").read_text(encoding="utf-8")
    imagen = re.search(r"FROM python:(\d+\.\d+)", docker).group(1)
    citada = re.findall(r"Python (\d+\.\d+)", texto)
    otras = sorted(set(re.findall(r"\bpython(\d+\.\d+)\b", texto)) - {imagen})
    if imagen not in citada:
        return False, f"la imagen usa {imagen}; el README dice {', '.join(citada) or 'ninguna'}"
    if otras:
        return False, f"la imagen usa {imagen}; un comando usa python{', python'.join(otras)}"
    return True, f"el README y la imagen coinciden: Python {imagen}"


def pruebas_ejecutan(texto):
    if "python -m pytest -q" not in texto:
        return False, "el README no dice como ejecutar las pruebas"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"],
                       capture_output=True, text=True)
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    if r.returncode != 0:
        return False, f"pytest termina con {r.returncode}: {ultima}"
    return True, "el comando de pruebas del README termina bien"


def main():
    texto = README.read_text(encoding="utf-8")
    comprobaciones = [
        ("README-1", "secciones", secciones_presentes(texto)),
        ("README-2", "variables", variables(texto)),
        ("README-3", "comandos", comandos_validos(texto)),
        ("README-4", "rutas", rutas_validas(texto)),
        ("README-5", "puertos", puertos(texto)),
        ("README-6", "secretos", sin_secretos(texto)),
        ("README-7", "version de Python", version_de_python(texto)),
        ("README-8", "pruebas", pruebas_ejecutan(texto)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 90, subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
