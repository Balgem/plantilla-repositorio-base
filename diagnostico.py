"""Recorre la cadena del bot paso a paso con una pregunta y muestra qué sale de cada componente (Bloque 40).

Uso:  python3 diagnostico.py "¿cuánto cuesta el K7?"           (modo simulado, sin clave)
      python3 diagnostico.py --gemini "¿cuánto cuesta el K7?"  (con la clave del .env)

Sirve para clasificar una falla de extremo a extremo: si la búsqueda no trae el documento correcto, si un
filtro lo descarta, si el modelo no lo usa o si se pierde al armar la publicación.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import logging_rag as lr  # noqa: E402
import servicio_rag as sr  # noqa: E402
from registro_prompts import prompt_activo  # noqa: E402


def corto(texto, n=70):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def main(argumentos):
    simulado = "--gemini" not in argumentos
    pregunta = next(a for a in argumentos if not a.startswith("--"))
    servicio = sr.crear_servicio(simulado=simulado, archivo_logs=Path(tempfile.mkdtemp()) / "diag.jsonl",
                                 consola=False)
    print(f"modo {'simulado' if simulado else servicio.nombre_modelo} · pregunta: {pregunta!r}")
    patrones = lr.detectar_inyeccion(pregunta)
    print(f"1 detectar_inyeccion -> {patrones or 'limpia'}")
    if patrones:
        return
    chunks = servicio.buscar(pregunta)
    print(f"2 buscar             -> {len(chunks)} fragmento(s)")
    for c in chunks:
        print(f"     {c.metadata.get('fuente')}: {corto(c.page_content)}")
    limpios, descartados = lr.filtrar_documentos_sospechosos(chunks)
    print(f"3 filtrar_documentos -> {len(limpios)} limpios, {len(descartados)} descartados")
    mensajes, citas = lr.construir_mensajes(pregunta, limpios, prompt_activo()["texto"])
    print(f"4 construir_mensajes -> citas {citas}")
    salida = servicio.modelo.invoke(mensajes).content
    print(f"5 modelo             -> {corto(salida, 90)!r}")
    publicacion = lr.armar_publicacion(lr.texto_de_salida(salida), citas)
    print(f"6 armar_publicacion  -> {corto(publicacion['respuesta'], 90)!r} fuentes {publicacion['fuentes']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1:])
