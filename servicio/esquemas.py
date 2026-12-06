"""El contrato de la API: qué entra y qué sale de cada endpoint."""
from pydantic import BaseModel, Field


class Consulta(BaseModel):
    pregunta: str = Field(
        description="Pregunta de un viewer sobre el teclado K7, tal como la escribió en el chat.",
        examples=["¿cuánto cuesta el K7?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(
        description="Texto para publicar en el chat. Termina con la fuente del dato; si ningún documento "
                    "de la campaña lo tiene, lo dice."
    )
    fuentes: list[str] = Field(
        description="Documentos de la campaña que respaldan la respuesta; vacía si no hay."
    )
    trace_id: str = Field(
        description="Identificador de la consulta, para buscarla en los logs del servicio."
    )


class Salud(BaseModel):
    estado: str = Field(description="'ok' si el servicio está arriba.")
