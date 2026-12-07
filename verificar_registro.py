"""Verifica el registro de la ejecución completa (Bloque 41). No necesita la composición levantada.

Uso:
    python3 verificar_registro.py

Diferencias con el verificador de la actividad:
- REG-3 exige además que el código de los contenedores haya sido igual al de la carpeta al registrar (el
  registro lo anota): un commit vigente con una imagen vieja describe una ejecución de otro código.
- REG-5 revisa TODAS las piezas en "respaldo" y también las "simulado": la versión de la actividad solo
  miraba la primera en respaldo, y con el modelo simulado decía "no se usó ningún respaldo" aunque
  "Qué no se probó" afirmara que se probó Gemini.
- REG-6 busca también la forma "NOMBRE: valor" y un .env versionado con otro nombre (.env.local, etc.).
"""

import re
import subprocess
import sys
from pathlib import Path

from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from escenarios import ESCENARIOS

REGISTRO = Path("docs/registro_ejecucion.md")
INICIO, FIN = "<!-- AUTO:INICIO -->", "<!-- AUTO:FIN -->"
SECCIONES = ["Qué se observó", "Qué no se probó", "Siguiente paso"]
MINIMO_CARACTERES = 40
COMMIT = re.compile(r"\| Commit del código \| ([0-9a-f]{7,40}) \(([^)]*)\) \|")
CONTENEDORES = re.compile(r"\| Código en los contenedores \| ([^|]+) \|")
CIFRA = re.compile(r"Escenarios: (\d+) de (\d+) cumplidos")
FILA = re.compile(r"^\| (E-\d+) \| [^|]+ \| ([^|]+) \|$", re.M)
PRUEBAS = re.compile(r"Pruebas automáticas: (\d+) pasan, (\d+) fallan")
COMPONENTE = re.compile(r"^\| ([^|]+) \| (real|simulado|respaldo|desconocido) \| [^|]+ \|$", re.M)


def leer():
    return REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else None


def seccion(texto, titulo):
    m = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m.group(1).strip() if m else None


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def estructura(texto):
    if INICIO not in texto or FIN not in texto:
        return False, "faltan las marcas AUTO:INICIO / AUTO:FIN"
    faltan = [s for s in SECCIONES if seccion(texto.partition(FIN)[2], s) is None]
    if faltan:
        return False, f"faltan las secciones {faltan} (debajo de AUTO:FIN)"
    return True, "zona automática y tres secciones manuales"


def manual_completo(texto):
    problemas = []
    for titulo in SECCIONES:
        cuerpo = seccion(texto, titulo) or ""
        if "[COMPLETAR]" in cuerpo:
            problemas.append(f"'{titulo}' sigue sin completar")
        elif len(cuerpo) < MINIMO_CARACTERES:
            problemas.append(f"'{titulo}' es demasiado breve")
    if problemas:
        return False, "; ".join(problemas)
    return True, "las tres secciones están escritas"


def commit_vigente(texto):
    m = COMMIT.search(texto)
    if not m:
        return False, "el registro no trae un commit del código"
    hash_, estado = m.groups()
    if estado != "sin cambios":
        return False, f"se ejecutó {estado}"
    if git("cat-file", "-e", f"{hash_}^{{commit}}")[0] != 0:
        return False, f"el commit {hash_} no existe en este repositorio"
    _, cambios = git("diff", "--name-only", hash_, "HEAD")
    de_codigo = [f for f in cambios.splitlines() if not f.startswith("docs/")]
    if de_codigo:
        return False, f"el código cambió después de {hash_}: {de_codigo[:3]}"
    c = CONTENEDORES.search(texto)
    if not c or not c.group(1).startswith("igual"):
        return False, f"los contenedores no corrían el código de {hash_}: {c.group(1).strip() if c else 'sin dato'}"
    return True, f"{hash_} sigue siendo el código actual, y era el de los contenedores"


def cifras_coherentes(texto):
    m, p = CIFRA.search(texto), PRUEBAS.search(texto)
    if not (m and p):
        return False, "faltan las cifras de escenarios o de pruebas"
    cumplidos, total = int(m.group(1)), int(m.group(2))
    filas = FILA.findall(texto)
    pasan = sum(1 for _, r in filas if r.strip() == "pasa")
    problemas = []
    if total != len(ESCENARIOS):
        problemas.append(f"dice {total} escenarios y escenarios.py tiene {len(ESCENARIOS)}")
    if (len(filas), pasan) != (total, cumplidos):
        problemas.append(f"la tabla suma {pasan} de {len(filas)}, la cifra dice {cumplidos} de {total}")
    if int(p.group(2)) != 0:
        problemas.append(f"hay {p.group(2)} pruebas que fallan")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{cumplidos} de {total}; {p.group(1)} pruebas pasan"


def piezas_declaradas(texto):
    zona = texto.partition(INICIO)[2].partition(FIN)[0]
    limites = (seccion(texto, "Qué no se probó") or "").lower()
    componentes = COMPONENTE.findall(zona)
    if not componentes:
        return False, "el registro no tiene tabla de componentes"
    if any(modo == "desconocido" for _, modo in componentes):
        return False, "hay componentes en modo desconocido: la API no respondió /salud al registrar"
    problemas, declarados = [], []
    for componente, modo in componentes:
        if modo not in ("simulado", "respaldo"):
            continue
        falta = [p for p in (componente.strip().lower(), modo) if p not in limites]
        if falta:
            problemas.append(f"'{componente.strip()}' corrió en {modo} y 'Qué no se probó' no nombra {falta}")
        else:
            declarados.append(f"{componente.strip()} ({modo})")
    if problemas:
        return False, "; ".join(problemas)
    if not declarados:
        return True, "todas las piezas fueron reales"
    return True, f"declarados en el registro: {', '.join(declarados)}"


def sin_secretos(texto):
    if CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto):
        return False, "el registro tiene forma de secreto"
    _, versionados = git("ls-files")
    envs = [f for f in versionados.splitlines() if re.search(r"(^|/)\.env(\.|$)", f) and not f.endswith(".example")]
    if envs:
        return False, f"archivos de entorno en el repositorio: {envs}"
    return True, "ningún valor con forma de secreto"


COMPROBACIONES = [
    ("REG-1", "estructura del registro", estructura),
    ("REG-2", "secciones manuales escritas", manual_completo),
    ("REG-3", "commit vigente", commit_vigente),
    ("REG-4", "cifras coherentes con la tabla", cifras_coherentes),
    ("REG-5", "piezas simuladas y de respaldo declaradas", piezas_declaradas),
    ("REG-6", "sin secretos", sin_secretos),
]


def ejecutar():
    texto = leer()
    if texto is None:
        print(f"FALLA REG-1 no existe {REGISTRO}")
        return False
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba(texto)
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
