# Revisión del alcance
Revisor: Cris (autorrevisión)
Fecha: 2026-12-06

Releí la ficha completa como si fuera de otra persona, con la pauta de los cinco criterios y `python3 resumen_ficha.py`, varios días después de escribirla. El resumen no mostró problemas de forma, así que los hallazgos son de contenido. Encontré cuatro y dejo los tres que más cambiaron la ficha.

- Hallazgo 1 (criterio 3): la ficha no explicaba qué pasa con un mensaje del chat ni cuándo se llama al modelo, y no recogía la visión del producto: leer el chat sin llamar al modelo, responder con @, medir cada interacción y ver las métricas en un dashboard al terminar.
  Decisión: aceptado. Cambio: la sección 2 tiene un párrafo con la visión del producto; RF-07 incluye un filtro local que deja pasar al modelo solo los mensajes candidatos; RF-09 pasa de panel en vivo a página de métricas al terminar el stream (deseable); se agrega RF-12 (respuesta por privado) fuera de alcance, por las políticas anti-spam; la sección 3 describe el recorrido de un mensaje.

- Hallazgo 2 (criterio 3): la sección 3 no decía qué componente del Módulo 2 respalda cada decisión, y FastAPI y Docker son piezas que nunca he usado.
  Decisión: aceptado. Cambio: cada decisión nombra el archivo que ya existe; FastAPI y Docker quedan marcados como nuevos y van en H1 y H2, al principio del plan.

- Hallazgo 3 (criterio 4): CA-04 decía "si el mismo viewer escribe dos veces que quiere comprar", sin un viewer ni un mensaje concretos, y CA-05 y CA-06 hablaban de "reportes enviados" sin decir dónde mirar.
  Decisión: aceptado. Cambio: CA-04 usa el viewer "ana_k7" y el mensaje "lo quiero comprar"; CA-05 y CA-06 revisan el archivo "reporte_marca.md", que es el que simula el envío.

Hallazgo que no entró en los tres: H5 junta cinco RNF, la documentación y el ensayo de la defensa en 9 h. Lo dejo como está porque CA-12, CA-13 y CA-14 se miden con comandos que ya existen.

Acierto: RF-10, lo nuevo del MVP, tiene un caso feliz y uno negativo (CA-07 y CA-08), y los criterios de los RNF usan los mismos números que la sección 2.
