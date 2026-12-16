# Imagen del bot de campaña K7 (Bloque 37, hito H2).
# Se construye sin secretos y se arranca con ellos (Bloque 38): la clave entra con --env-file, nunca aquí.
# Construir: docker build -t bot-k7:0.2 .
# Con Gemini: docker run --rm -p 127.0.0.1:8000:8000 --env-file .env bot-k7:0.2
# Sin clave:  docker run --rm -p 127.0.0.1:8000:8000 -e SERVICIO_SIMULADO=1 bot-k7:0.2
FROM python:3.13.18-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# El servicio escribe sus logs (con el CRM simulado), el índice y los reportes pendientes de aprobación
# (hito H4): esas tres carpetas son del usuario app, el resto de /app no.
RUN useradd --create-home --uid 10001 app \
 && mkdir logs vectorstore checkpoints \
 && chown app:app logs vectorstore checkpoints

COPY prompts/ prompts/
COPY corpus/ corpus/
COPY src/ src/
COPY servicio_rag.py .
COPY servicio/ servicio/
# COPY conserva los permisos de la carpeta de origen: un archivo -rw------- en mi equipo quedaba ilegible
# para el usuario app (Bloque 41: prompts/banco.py daba PermissionError dentro del contenedor).
RUN chmod -R a+rX prompts corpus src servicio servicio_rag.py

USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
