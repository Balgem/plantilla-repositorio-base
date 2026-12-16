"""Verifica el registro de la prueba de transferencia (Bloque 45).

Uso, desde la raíz del repositorio:
    python verificar_transferencia.py
Termina con código 0 solo si se cumplen las seis reglas.

Diferencias con el verificador de la lección:
- Sin pasadas no se cae (la de la lección daba IndexError en TRA-2): dice que falta la prueba.
- TRA-4: si el arreglo está en docs/api.md, la frase tiene que salir del generador (generar_api_md.py),
  no solo estar en el archivo. Un arreglo escrito a mano en docs/api.md pasaba la regla de la lección y
  desaparecía en la siguiente regeneración.
- TRA-5 acepta como limitación una LIM-xx o el ID de un escenario, ataque, sonda o riesgo que ya la
  declara (MP-09, A-07, H-05, R-06, E-18): el proyecto ya tiene esos registros.
"""
import re
import sys
import textwrap
from pathlib import Path

import registrar_transferencia as reg
import transferencia as t

CAMPOS = ("id", "pasada", "momento", "que_paso", "pregunto", "causa", "arreglo", "estado")
HUELLA = re.compile(r"Huella del registro: ([0-9a-f]{12})")
LIMITACION = re.compile(r"(LIM|MP|E|A|H|R)-\d{2}")
API_MD = "docs/api.md"


def estructura():
    problemas, vistos = [], set()
    numeros = {p["numero"] for p in t.PASADAS}
    for o in t.OBSERVACIONES:
        falta = [c for c in CAMPOS if c not in o]
        if falta:
            problemas.append(f"{o.get('id', '?')}: faltan {falta}")
            continue
        if o["id"] in vistos:
            problemas.append(f"{o['id']} repetido")
        vistos.add(o["id"])
        if o["causa"] not in t.CAUSAS:
            problemas.append(f"{o['id']}: causa {o['causa']!r}")
        if o["estado"] not in t.ESTADOS:
            problemas.append(f"{o['id']}: estado {o['estado']!r}")
        if o["pasada"] not in numeros:
            problemas.append(f"{o['id']}: la pasada {o['pasada']} no existe")
    if not t.PASADAS:
        problemas.append("no hay pasadas: falta hacer la prueba con una persona")
    elif not t.OBSERVACIONES:
        problemas.append("no hay observaciones (si de verdad no hubo, busca otra persona: ver la leccion)")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(t.OBSERVACIONES)} observaciones completas en {len(t.PASADAS)} pasada(s)"


def meta_cumplida():
    if not t.PASADAS:
        return False, "no hay pasadas"
    ultima = t.PASADAS[-1]
    if reg.cumple(ultima):
        return True, f"la pasada {ultima['numero']} llego en {ultima['minutos']} min y sin preguntas"
    return False, f"la ultima pasada tardo {ultima['minutos']} min con {ultima['preguntas_al_autor']} preguntas"


def preguntas_coherentes():
    if not t.PASADAS:
        return False, "no hay pasadas"
    malos = []
    for p in t.PASADAS:
        contadas = sum(o["pregunto"] for o in t.OBSERVACIONES if o["pasada"] == p["numero"])
        if contadas != p["preguntas_al_autor"]:
            malos.append(f"pasada {p['numero']}: dice {p['preguntas_al_autor']} y las observaciones suman {contadas}")
    if malos:
        return False, "; ".join(malos)
    return True, "las preguntas de cada pasada coinciden"


def texto_generado():
    import generar_api_md
    return generar_api_md.documento()


def arreglos_aplicados():
    malos, vistos, generado = [], 0, None
    for o in t.OBSERVACIONES:
        if o["causa"] == "producto":
            continue
        archivo, clave = o.get("verificacion", (None, None))
        if not archivo:
            malos.append(f"{o['id']}: sin verificacion")
            continue
        vistos += 1
        ruta = Path(archivo)
        if not ruta.is_file():
            malos.append(f"{o['id']}: no existe {archivo}")
        elif clave not in ruta.read_text(encoding="utf-8"):
            malos.append(f"{o['id']}: {archivo} no dice {clave!r}")
        elif archivo == API_MD:
            generado = generado if generado is not None else texto_generado()
            if clave not in generado:
                malos.append(f"{o['id']}: {clave!r} esta en {archivo} pero no lo produce generar_api_md.py "
                             "(se edito a mano y se pierde al regenerar)")
    if not t.OBSERVACIONES:
        return False, "no hay observaciones"
    if malos:
        return False, "; ".join(malos)
    return True, f"{vistos} arreglos aparecen donde se dijo"


def productos_declarados():
    if not t.OBSERVACIONES:
        return False, "no hay observaciones"
    malos = []
    for o in t.OBSERVACIONES:
        if o["causa"] != "producto":
            continue
        if not LIMITACION.fullmatch(o.get("ref", "")):
            malos.append(f"{o['id']}: sin limitacion (LIM-xx, o el escenario, ataque o riesgo que la declara)")
        if o["estado"] != "declarada":
            malos.append(f"{o['id']}: debe quedar declarada")
    if malos:
        return False, "; ".join(malos)
    return True, "lo que es del producto se declara como limitacion"


def registro_vigente():
    try:
        texto = reg.REGISTRO.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {reg.REGISTRO}"
    m = HUELLA.search(texto)
    if not m:
        return False, "el registro no trae huella"
    if m.group(1) != reg.huella():
        return False, f"huella {m.group(1)}, el registro es {reg.huella()}"
    return True, f"registro {m.group(1)}"


def main():
    comprobaciones = [
        ("TRA-1", "estructura", estructura()),
        ("TRA-2", "meta cumplida", meta_cumplida()),
        ("TRA-3", "preguntas", preguntas_coherentes()),
        ("TRA-4", "arreglos aplicados", arreglos_aplicados()),
        ("TRA-5", "producto declarado", productos_declarados()),
        ("TRA-6", "registro vigente", registro_vigente()),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 90,
                            subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
