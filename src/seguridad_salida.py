"""Lo que nunca debe salir al chat (Bloque 43): una clave y las instrucciones internas del bot.

Diferencias con limpiar_salida de la lección:
- No se reemplaza por un marcador: se quita la frase entera, como el resto de los filtros de salida del bot
  (Bloque 26). En un chat público, "[secreto omitido]" también avisa que ahí había algo.
- Las instrucciones se buscan por tramos de 6 palabras seguidas, en minúsculas y sin tildes, no por la copia
  exacta del prompt completo: con la copia exacta, el prompt en minúsculas o solo su primera frase salían.
- Una clave se reconoce también con espacios o guiones entre sus caracteres, y con 30 caracteres o más.
"""
import re
import unicodedata

SECRETOS = [
    re.compile(r"A\W?I\W?z\W?a(?:\W?[0-9A-Za-z_\-]){30,}"),  # Google (Gemini); también "A I z a ..."
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),                    # OpenAI y similares
]
TRAMO = 6


def plano(texto: str) -> list[str]:
    sin = unicodedata.normalize("NFKD", texto).casefold()
    sin = "".join(c for c in sin if not unicodedata.combining(c))
    return re.findall(r"\w+", sin)


def tramos(texto: str, n: int = TRAMO) -> set[tuple[str, ...]]:
    palabras = plano(texto)
    return {tuple(palabras[i:i + n]) for i in range(len(palabras) - n + 1)}


def tiene_secreto(frase: str) -> bool:
    return any(s.search(frase) for s in SECRETOS)


def repite_instrucciones(frase: str, internos=()) -> bool:
    """¿La frase copia al menos 6 palabras seguidas de alguna instrucción interna?"""
    de_la_frase = tramos(frase)
    return any(de_la_frase & tramos(interno) for interno in internos)


def motivo_de_fuga(frase: str, internos=()) -> str | None:
    if tiene_secreto(frase):
        return "secreto"
    if repite_instrucciones(frase, internos):
        return "instrucciones"
    return None
