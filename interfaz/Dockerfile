# Chat simulado del stream (Bloque 38): el segundo servicio de la composición.
# Hace de chat de Twitch: un viewer escribe, el mensaje va a la API y la respuesta vuelve con @usuario.
# No tiene secretos: solo necesita la dirección de la API (API_URL), que pone compose.yaml.
FROM python:3.13.18-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 app

COPY main.py .

USER app

EXPOSE 8000

# Sano solo si llega a la API: así "healthy" en docker compose ps significa que la cadena funciona.
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud', timeout=4)"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
