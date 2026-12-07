"""Las piezas simuladas del bot: embeddings y modelo sin red ni clave (Bloque 40).

Las usa servicio_rag.crear_servicio(simulado=True) para ejecutar la solución de extremo a extremo con datos
simulados: el corpus es el real, el índice (Chroma) es real, y lo simulado son los embeddings y el modelo.
Tienen que ser repetibles (el mismo texto, el mismo resultado) y tener sentido: con embeddings al azar,
"¿cuánto cuesta el K7?" traía la pregunta frecuente de la ñ (Bloque 40, línea de base 3 de 15).
"""
import hashlib
import math
import re
import unicodedata

from langchain_core.embeddings import Embeddings

SIN_DATO = "No tengo ese dato del K7."  # la forma que pide la v3 del prompt (Bloque 32)
DIMENSION = 65536  # con 768, 13 de las 156 raíces del corpus chocaban (Bloque 40, iteración 3)
LARGO_RAIZ = 5  # "despacho" y "despachos" -> "despa"; "garantía" -> "garan"
# Palabras que no dicen de qué trata una pregunta. "k7" y "teclado" están en casi todos los fragmentos.
VACIAS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "a", "en", "y", "o", "que",
    "se", "su", "sus", "lo", "le", "les", "por", "para", "con", "sin", "es", "son", "como", "mas", "muy",
    "cual", "cuales", "cuanto", "cuanta", "cuantos", "cuantas", "como", "donde", "cuando", "que", "hay",
    "tiene", "tienen", "puedo", "puede", "pueden", "me", "mi", "mis", "tu", "tus", "yo", "si", "no", "ya",
    "k7", "teclado", "esta", "este", "eso", "esto",
}


# Raíces que dicen lo mismo, llevadas a una sola. Unos embeddings reales lo aprenden; los simulados, no.
SINONIMOS = {"cuest": "preci", "vale": "preci", "valor": "preci", "cobra": "preci"}


def normalizar(texto):
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", texto or "") if not unicodedata.combining(c))
    return sin_tildes.lower()


def raices(texto):
    """Las raíces de las palabras con significado, en orden y sin repetir."""
    vistas = []
    for palabra in re.findall(r"[a-z0-9]+", normalizar(texto)):
        if len(palabra) < 3 and not palabra.isdigit() or palabra in VACIAS:
            continue
        raiz = SINONIMOS.get(palabra[:LARGO_RAIZ], palabra[:LARGO_RAIZ])
        if raiz not in vistas:
            vistas.append(raiz)
    return vistas


class EmbeddingsPorPalabras(Embeddings):
    """Cada raíz suma 1 en una posición fija del vector (por su hash): dos textos se parecen si comparten
    raíces. Sin red, sin clave y sin azar: el mismo texto da siempre el mismo vector."""

    def _vector(self, texto):
        v = [0.0] * DIMENSION
        for raiz in raices(texto):
            v[int(hashlib.md5(raiz.encode()).hexdigest(), 16) % DIMENSION] += 1.0
        norma = math.sqrt(sum(x * x for x in v))
        return [x / norma for x in v] if norma else v

    def embed_documents(self, textos):
        return [self._vector(t) for t in textos]

    def embed_query(self, texto):
        return self._vector(texto)


def embeddings_simulados():
    """Embeddings sin red: el mismo texto da siempre el mismo vector, y textos con las mismas palabras se parecen."""
    return EmbeddingsPorPalabras()


def _pregunta_de(humano):
    encontrada = re.search(r"Pregunta del viewer: (.+)", humano)
    return encontrada.group(1) if encontrada else ""


def _frases(fragmento):
    """Las frases afirmativas del fragmento: sin el título ("# ... del K7") ni las preguntas de la FAQ."""
    cuerpo = re.sub(r"^#+ .*?\bK7\s+", "", fragmento)
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", cuerpo) if f.strip()]
    return [f for f in frases if not f.endswith("?")] or frases


def en_comun(buscadas, encontradas):
    """Las raíces buscadas que aparecen entre las encontradas. Una raíz corta coincide con una más larga que
    empieza igual: "mac" con "macos" (las raíces se cortan en 5 letras, pero las palabras de 3 o 4 no)."""
    return {b for b in buscadas if any(e.startswith(b) or b.startswith(e) for e in encontradas)}


def _mejor_frase(frases, pregunta):
    """La frase que más raíces comparte con la pregunta; ante un empate, la primera."""
    buscadas = raices(pregunta)
    return max(frases, key=lambda f: len(en_comun(buscadas, raices(f))))


def _responder(humano, vocabulario=None):
    """Responde con la frase del fragmento [1] que mejor contesta la pregunta, y la cita como [1].

    Si la pregunta nombra algo que ningún documento del corpus nombra ("mouse", "gift cards"), admite no
    saber: compartir "precio" no basta para responder el precio de otro producto (Bloque 40, iteración 9).
    """
    fragmento = re.search(r"\[1\] (.+)", humano)
    if not fragmento:
        return SIN_DATO
    pregunta = _pregunta_de(humano)
    if vocabulario is not None and len(en_comun(raices(pregunta), vocabulario)) < len(raices(pregunta)):
        return SIN_DATO
    frase = _mejor_frase(_frases(fragmento.group(1)), pregunta)
    if not en_comun(raices(pregunta), raices(frase)):  # el contexto no alcanza: lo dice, en vez de inventar
        return SIN_DATO
    return f"{frase.rstrip('.')} [1]."


def modelo_simulado(corpus=None):
    """Un chat model sin red: lee el contexto del mensaje y responde con él, citando [1]. La cita la convierte
    el CÓDIGO en la fuente real (metadata del chunk), no viene escrita en el texto del modelo.

    corpus: el texto de todos los documentos; de él sale el vocabulario que el bot puede conocer."""
    vocabulario = set(raices(corpus)) if corpus is not None else None
    from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
    from langchain_core.messages import AIMessage
    from langchain_core.outputs import ChatGeneration, ChatResult

    class ModeloSimulado(FakeMessagesListChatModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            humano = messages[-1].content
            texto = _responder(humano, vocabulario)
            mensaje = AIMessage(content=texto, usage_metadata={"input_tokens": len(humano) // 4,
                                                               "output_tokens": len(texto) // 4,
                                                               "total_tokens": (len(humano) + len(texto)) // 4})
            return ChatResult(generations=[ChatGeneration(message=mensaje)])

    return ModeloSimulado(responses=[AIMessage(content="")])
