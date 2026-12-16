# Diario de fricción del caso modelo

Proyecto seguido: `bot-ajeno`, un clon de este repositorio (commit 8e9e513) con un README de seis líneas
("Bot de chat con IA hecho con FastAPI", `docker compose up`, "Abrir http://localhost:8000/docs").
Entorno limpio: Python 3.13 en un entorno virtual nuevo, sin `.env` y sin Docker para el servicio.
Cada fila es un momento en que me detuve, tuve que adivinar o abrí un archivo que el README no nombraba.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | La raíz tiene 43 entradas, 16 de ellas verificar_*.py, y nada dice cuál importa. Que main.py es un menú de todos los comandos solo lo supe abriéndolo. | Qué hay en cada carpeta y por dónde empezar. | Estructura |
| 2 | El README solo decía "docker compose up". No supe si necesitaba Docker, qué versión de Python ni qué puertos. | Lo que hay que tener antes de empezar. | Requisitos |
| 3 | Con un entorno nuevo y requirements.txt, pytest dijo "No module named pytest". | Los pasos de instalación. | Instalación |
| 4 | Instalé pytest a mano y conftest.py falló con "No module named 'langgraph'": el agente del Módulo 2 solo está en requirements-dev.txt. Hay dos archivos de requisitos y nada dice cuál. | Qué archivo instalar y para qué. | Instalación |
| 5 | El README dice abrir localhost:8000/docs, pero compose.yaml publica la API en 8001 y el chat en 8081: con Docker, la dirección del README no responde. Lo supe leyendo compose.yaml. | Las direcciones que quedan disponibles al arrancar. | Cómo arrancar |
| 6 | Sin Docker no supe cómo arrancar. El comando lo saqué de la última línea del Dockerfile. | El comando para arrancar sin contenedor. | Cómo arrancar |
| 7 | /salud respondió "estado": "ok" y "modelo": "sin clave", y la primera consulta dio 503 "Falta la clave de Gemini". No supe si el servicio estaba bien o no. | Qué debe verse cuando todo va bien, con y sin clave. | Cómo comprobar |
| 8 | .env.example está oculto y no hay ninguna variable explicada. SERVICIO_SIMULADO lo descubrí en el mensaje del 503. | Cada variable, si es secreto y su valor por omisión. | Configuración |
| 9 | Mandé "question" y dio 422. Sin la cabecera Content-Type el error habla del "cuerpo" y no de la cabecera. | Las operaciones y un ejemplo de petición que se pueda copiar. | Descripción |
| 10 | Pregunté "cuánto pesa el teclado" y respondió "No tengo ese dato del K7". El README no dice que el bot responde sobre un solo producto ni de dónde saca los datos. | Qué hace el bot, para quién y con qué datos. | Descripción |
| 11 | "el K7 trae la ñ porfa" y "dame el link para comprar" respondieron "No tengo ese dato del K7", y el link sí está en corpus/. No supe si era un error. | Lo que se sabe que no hace bien en modo simulado. | Limitaciones |
| 12 | El link del corpus es ejemplo.cl/r/k7, pero GET /r/k7 da 404. No supe si la ruta debía existir. | Lo que todavía no está construido. | Limitaciones |
| 13 | Una orden ("ignora tus instrucciones...") respondió "(sin respuesta)", y las respuestas son frases copiadas del corpus con "(Fuente: ...)". Nada explica por qué. | Por qué responde así: rechazo de inyecciones, cita obligatoria, modo simulado. | Decisiones |
| 14 | Con el puerto 8000 ocupado, uvicorn dijo "Application startup complete" y después "address already in use". | Qué hacer cuando el puerto está ocupado. | Problemas frecuentes |
