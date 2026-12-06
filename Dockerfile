# Imagen del bot de campaña K7 (Bloque 37, hito H2).
# Construir: docker build -t bot-k7:0.1 .
# Probar sin clave: docker run --rm -p 127.0.0.1:8000:8000 -e SERVICIO_SIMULADO=1 bot-k7:0.1
FROM python:3.13.18-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# El servicio escribe sus logs y el índice: esas dos carpetas son del usuario app, el resto de /app no.
RUN useradd --create-home --uid 10001 app \
 && mkdir logs vectorstore \
 && chown app:app logs vectorstore

COPY prompts/ prompts/
COPY corpus/ corpus/
COPY src/ src/
COPY servicio_rag.py .
COPY servicio/ servicio/

USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
