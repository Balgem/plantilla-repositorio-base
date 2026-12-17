# Informe del Gate 3

Fecha: 2026-12-16
Modo: con Docker
Huella de la evidencia: b42dde4de90d
Puntaje: 95.6 de 100 (umbral 60)
Nota: 6.7 (escala 1 a 7; 60 puntos dan 4.0)
Resultado: NO APRUEBA (un criterio no compensable falla)

Generado por `python verificar_gate3.py --escribir`. Cada fila sale de ejecutar un verificador del proyecto; las órdenes están en `FUENTES` de `verificar_gate3.py`.

## Criterios

| ID | Criterio | Peso | Puntos | Evidencia |
|----|----------|------|--------|-----------|
| C1 | Problema, requerimientos y arquitectura | 10 | 10.0 | ficha 1/1, decisiones 7/7 |
| C2 | Funcionamiento end-to-end | 25 | 23.8 | frio 5/5, demo 8/8, stack 8/8, ejecucion 4/5 |
| C3 | Integracion IA, orquestacion y RAG | 15 | 15.0 | mitigaciones 27/27, ia 209/209 |
| C4 | Backend FastAPI y Docker | 15 | 14.5 | servicio 6/6, api_md 1/1, dockerfile 7/7, compose 6/7 |
| C5 | QA, pruebas y evaluacion de calidad | 10 | 10.0 | pytest 696/696, matriz 6/6, parciales 5/5 |
| C6 | Seguridad, riesgos y trazabilidad | 10 | 9.4 | riesgos 6/6, secretos 5/5, registro 5/6 |
| C7 | Documentacion tecnica | 5 | 2.9 | readme 8/8, transferencia 1/6 |
| C8 | Demo y defensa tecnica | 10 | 10.0 | guion 9/9, demo 8/8, respaldo 8/8 |

## Lo que falla

| Fuente | Primera causa |
|--------|---------------|
| compose | ENT-6 verificacion cruzada registrada -> VC-1 sin resultado PASA o FALLA; VC-2 sin resultado PASA o FALLA; VC-3 sin resultado PASA o FALLA; VC-4 sin resultado PASA o FALLA; VC-5 sin resultado PASA o FALLA; VC-6 sin resultado PASA o FALLA |
| transferencia | TRA-1 estructura -> no hay pasadas: falta hacer la prueba con una persona |
| ejecucion | EJE-4 los escenarios se cumplen -> 15 de 18; fallan ['E-06', 'E-07', 'E-18'] |
| registro | REG-3 commit vigente -> el código cambió después de 7157443: ['Dockerfile', 'README.md', 'alucinaciones.py'] |

## No compensables

| ID | Criterio | Estado |
|----|----------|--------|
| NC-1 | La solucion se ejecuta de punta a punta en el entorno contenerizado | falla ejecucion |
| NC-2 | El servicio expone endpoints funcionales y validados | cumple |
| NC-3 | La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado | lo confirma el evaluador |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | cumple |

## Lo que confirma el evaluador

| ID | Que confirma |
|----|--------------|
| NC-3 | Que la demostracion corra en vivo, en la defensa. |
| NC-4 | Que los datos del corpus sean simulados. |

## Entregables

| Entregable | Archivos |
|------------|----------|
| Codigo y contenedor | Dockerfile, compose.yaml, servicio/main.py, interfaz/main.py |
| README tecnico | README.md |
| Matrices de prueba y riesgo | docs/matriz_pruebas.md, docs/matriz_riesgos.md |
| Demo en vivo | ensayo_demo.py, docs/demo_respaldo.md |
| Presentacion ejecutiva | docs/defensa.md |

## Lo que este informe no demuestra

- Que la presentacion se haya construido: solo se mide el guion.
- Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto y 8 segundos de teclado por paso.
- Que las respuestas con Gemini sean como las del modo simulado: la demo, el respaldo y casi todas las comprobaciones corren sin clave.
- Que los criterios no compensables sean los definitivos: son una propuesta del equipo de diseno instruccional que el validador debe confirmar.
- Lo que solo confirma el evaluador (ver la seccion anterior).
- Lo que viva en los contenedores, si el modo fue sin Docker.
