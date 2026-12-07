"""Pruebas parciales de partir_en_chunks (src/indexar_corpus.py): prepara el corpus para el índice.

Doble: documentos escritos a mano (no se leen los archivos de corpus/ ni se calculan embeddings).
"""
from langchain_core.documents import Document

from indexar_corpus import partir_en_chunks

CORTO = Document(page_content="El K7 cuesta 59.990 CLP.", metadata={"fuente": "02_precio.md"})
LARGO = Document(page_content=" ".join(f"Frase {n} del despacho a regiones." for n in range(40)),
                 metadata={"fuente": "03_despacho.md"})


def test_un_documento_corto_queda_en_un_chunk():
    chunks = partir_en_chunks([CORTO])
    assert [c.page_content for c in chunks] == ["El K7 cuesta 59.990 CLP."]


def test_un_documento_largo_se_parte_y_numera_sus_chunks():
    chunks = partir_en_chunks([LARGO], chunk_size=250, chunk_overlap=40)
    assert len(chunks) > 1
    assert [c.metadata["chunk"] for c in chunks] == list(range(len(chunks)))
    assert all(len(c.page_content) <= 250 for c in chunks)


def test_sin_documentos_no_hay_chunks():
    assert partir_en_chunks([]) == []


def test_cada_chunk_conserva_la_fuente_de_su_documento():
    chunks = partir_en_chunks([CORTO, LARGO])
    assert {c.metadata["fuente"] for c in chunks} == {"02_precio.md", "03_despacho.md"}


def test_contrato_cada_chunk_es_document_con_fuente_y_numero():
    # construir_mensajes lee metadata["fuente"]: si falta, la cita dice "desconocida".
    for documentos in ([CORTO], [LARGO], [CORTO, LARGO]):
        chunks = partir_en_chunks(documentos)
        assert chunks, "un contrato sobre una lista vacía no comprueba nada"
        for c in chunks:
            assert isinstance(c, Document) and isinstance(c.page_content, str) and c.page_content
            assert isinstance(c.metadata.get("fuente"), str)
            assert isinstance(c.metadata.get("chunk"), int)
