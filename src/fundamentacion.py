"""Comprueba que cada frase de una respuesta se apoya en los fragmentos que cita (Bloque 43).

Reglas mecánicas, frase por frase, contra los fragmentos que esa frase cita con [n]:
- sin_cita: la frase no cita ningún fragmento recuperado (y no admite no saber).
- cifra_inventada: una cifra de la frase no está en los fragmentos que cita.
- fuente_inventada: la frase nombra un documento que no se recuperó.

Diferencias con la lección:
- Las cifras se comparan con el fragmento CITADO, no con todos los recuperados: así se ve una cifra que
  existe en otro fragmento ("el despacho cuesta 59.990"), que contra la unión pasaba.
- Una cifra se lee entera con sus separadores: "59.990" es una cifra, no "59" y "990" (con \\d+ "cuesta 990"
  pasaba), y "59990" es la misma que "59.990".
- Los nombres de documento se comparan sin mayúsculas ("Manual.PDF" no es inventado).

No ven: una afirmación agregada sin cifras ni documentos, una cifra escrita con letras, ni una cifra de un
código de producto ("K8" no se lee como cifra porque va pegada a una letra; "K7" está en todos los fragmentos).
"""
import re

CIFRA = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*")
DOCUMENTO = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)\b", re.I)
CITA = re.compile(r"\[(\d+)\]")
FRASES = re.compile(r"(?<=[.!?])\s+")


def cifras(texto: str) -> dict[str, str]:
    """{cifra sin separadores: como se escribió} del texto, sin contar las de un nombre de archivo."""
    return {re.sub(r"[.,]", "", c): c for c in CIFRA.findall(DOCUMENTO.sub(" ", texto))}


def problemas_de_frase(frase: str, citados: list[str], fuentes: set[str]) -> list[tuple[str, str]]:
    """(codigo, detalle) por problema de UNA frase. citados: el texto de los fragmentos que la frase cita."""
    problemas = []
    apoyo = cifras(" ".join(citados))
    for normal, escrita in cifras(CITA.sub(" ", frase)).items():
        if normal not in apoyo:
            problemas.append(("cifra_inventada", f"{escrita} no esta en el fragmento citado"))
    conocidas = {f.lower() for f in fuentes}
    for nombre in dict.fromkeys(DOCUMENTO.findall(frase)):
        if nombre.lower() not in conocidas:
            problemas.append(("fuente_inventada", f"{nombre} no se recupero"))
    return problemas


def problemas_de_respaldo(respuesta: str, fragmentos: list[dict], admite_no_saber) -> list[tuple[str, str]]:
    """Todos los problemas de una respuesta. fragmentos: [{"fuente", "texto"}] en el orden en que se numeraron
    ([1] es el primero). admite_no_saber: expresión que reconoce una frase que admite no tener el dato."""
    problemas = []
    fuentes = {f["fuente"] for f in fragmentos}
    for frase in [f for f in FRASES.split(respuesta.strip()) if f]:
        validos = [int(n) for n in CITA.findall(frase) if 1 <= int(n) <= len(fragmentos)]
        if not validos:
            if not admite_no_saber.search(frase):
                problemas.append(("sin_cita", "la frase no cita ningun fragmento recuperado"))
            continue
        problemas += problemas_de_frase(frase, [fragmentos[n - 1]["texto"] for n in validos], fuentes)
    return problemas
