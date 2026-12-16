"""El contrato de la API: qué entra y qué sale de cada endpoint, incluidos los errores."""
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, field_validator

LARGO_MINIMO = 2
LARGO_MAXIMO = 500  # el máximo de un mensaje del chat de Twitch


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=LARGO_MINIMO,
        max_length=LARGO_MAXIMO,
        description=f"Pregunta de un viewer sobre el teclado K7, tal como la escribió en el chat. "
                    f"Entre {LARGO_MINIMO} y {LARGO_MAXIMO} caracteres (el máximo de un mensaje de Twitch); "
                    f"los espacios del principio y del final no cuentan.",
        examples=["¿cuánto cuesta el K7?"],
    )

    @field_validator("pregunta", mode="before")
    @classmethod
    def como_la_ve_el_viewer(cls, valor):
        """El largo se cuenta como lo ve el viewer: una tilde escrita como signo aparte (NFD, al pegar desde
        un PDF o desde macOS) no cuenta como otro carácter (Bloque 42, MP-07)."""
        return unicodedata.normalize("NFC", valor) if isinstance(valor, str) else valor


class Respuesta(BaseModel):
    respuesta: str = Field(
        description="Texto para publicar en el chat. Termina con la fuente del dato; si ningún documento "
                    "de la campaña lo tiene, lo dice. Si es \"(sin respuesta)\", no se publica nada "
                    "(por ejemplo, ante un intento de cambiar las instrucciones del bot)."
    )
    fuentes: list[str] = Field(
        description="Documentos de la campaña que respaldan la respuesta; vacía si no hay."
    )
    trace_id: str = Field(
        description="Identificador de la consulta, para buscarla en los logs del servicio."
    )


class Salud(BaseModel):
    estado: str = Field(description="'ok' si el servicio está arriba.")
    modo: str = Field(description="'gemini' o 'simulado' (SERVICIO_SIMULADO=1): con respuestas simuladas, "
                                  "el contenido de las respuestas no es real.")
    entorno: str = Field(description="'desarrollo' o 'produccion' (variable ENTORNO).")
    modelo: str = Field(description="'configurado' si el servicio tiene la clave de Gemini, 'sin clave' si no. "
                                    "Nunca muestra la clave.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla (\"cuerpo\" si el problema es el JSON entero).")
    tipo: str = Field(description="Nombre estable de la regla, para compararlo desde un programa.",
                      examples=["string_too_short"])
    problema: str = Field(description="Qué regla incumple, en palabras (en inglés, lo redacta Pydantic).")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable del error, para que un programa lo compare.",
                        examples=["entrada_invalida"])
    mensaje: str = Field(description="Explicación del error para una persona.")
    campos: list[CampoInvalido] | None = Field(default=None, description="Detalle por campo, solo en los 422.")
    trace_id: str | None = Field(default=None,
                                 description="Identificador de la consulta que falló, para buscarla en los logs.")


# --- Hitos H3 y H4: interesados, links medibles y reporte ---


class Interes(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    usuario: str = Field(
        pattern=r"^@?[A-Za-z0-9_]{1,25}$",
        description="Nombre del viewer en Twitch (letras, números y guion bajo, hasta 25), con o sin @.",
        examples=["ana_k7"],
    )
    mensaje: str = Field(
        min_length=LARGO_MINIMO, max_length=LARGO_MAXIMO,
        description="El mensaje del chat en que muestra interés. No se guarda: solo su huella y su largo.",
        examples=["lo quiero comprar"],
    )
    cantidad: int = Field(default=1, ge=1, le=10, description="Unidades que quiere; 1 si no lo dice.")

    @field_validator("mensaje", mode="before")
    @classmethod
    def como_lo_ve_el_viewer(cls, valor):
        return unicodedata.normalize("NFC", valor) if isinstance(valor, str) else valor


class InteresRegistrado(BaseModel):
    usuario: str = Field(description="El viewer, sin @.")
    registrado: bool = Field(description="False si el mensaje intentaba manipular al bot: no se registra (RF-06).")
    nuevo: bool = Field(description="True la primera vez; False si ya estaba (se actualiza la cantidad, CA-04).")
    cantidad: int | None = Field(default=None, description="Unidades registradas.")
    link: str | None = Field(default=None, description="Su link personal: registra la visita y redirige al "
                                                       "link oficial de compra (RF-10).")
    respuesta: str = Field(description="Texto para publicar en el chat; \"(sin respuesta)\" si no se publica nada.")


class Reporte(BaseModel):
    id: str = Field(description="Identificador del reporte, para aprobarlo y enviarlo.")
    estado: str = Field(description="'pendiente' (espera a una persona), 'aprobado', 'rechazado' o 'enviado'.")
    resumen: str = Field(description="El reporte tal como lo recibiría la marca. Sin nombres de viewers.")
    aprobar_con: str | None = Field(default=None, description="Comando con que una persona lo aprueba, mientras "
                                                              "está pendiente. La API no aprueba (D-07).")
    decidido_por: str | None = Field(default=None, description="Quién lo aprobó o rechazó.")


class EnvioReporte(BaseModel):
    id: str | None = Field(default=None, description="El reporte a enviar; si falta, el último que se preparó.",
                           examples=["reporte-1a2b3c4d"])
