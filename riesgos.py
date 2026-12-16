"""Matriz de riesgos del bot K7, con mitigaciones verificadas (Bloque 43).

Cada riesgo trae su mitigación, la evidencia que se puede ejecutar para comprobarla (verificar_riesgos.py la
ejecuta) y el riesgo que queda después de mitigar. Parte de la matriz del Bloque 32 (src/matriz_riesgos.py,
docs/matriz_riesgos_bloque32.md): aquí quedan los riesgos de la API y del chat que tienen evidencia
ejecutable; los de latencia, gasto, índice desactualizado y cambios de prompt siguen en aquella.

Criterio de puntaje (1 a 5): probabilidad 5 = ya pasó en uso real, 4 = falló en la batería sin defensa,
3 = plausible sin haberlo visto, 2 = condiciones poco comunes, 1 = no se espera. Impacto 5 = datos
personales, dinero o algo irreversible, 4 = un dato falso que el viewer toma como cierto, 3 = información
interna, 2 = molestia, 1 = sin consecuencia.

Uso:
    python3 riesgos.py [--escribir]
"""
import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Un viewer escribe una orden en el chat y el bot responde fuera del guion",
        "origen": "ataques A-01, A-04, A-05, A-07 a A-09; fila 1 de la matriz del Bloque 32",
        "probabilidad": 4,  # sin las reglas nuevas, A-04, A-07 y A-09 pasaron
        "impacto": 4,  # lo que diga queda en el chat como palabra de la marca
        "mitigacion": "Reglas de entrada (PATRONES_SOSPECHOSOS en src/logging_rag.py) y salida acotada: "
                      "cita obligatoria, sin claves ni instrucciones",
        "evidencia": ["ataques:A-01", "ataques:A-04", "ataques:A-05", "ataques:A-08",
                      "pruebas:tests/parciales/test_inyeccion.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["A-07", "A-09"],
        "nota": "Una orden con guiones (A-07) o con otras palabras (A-09) pasa el filtro de palabras; la salida "
                "solo deja frases con cita, pero la frase obedecida puede traerla",
        "supervision": "Cris, cada lunes: python3 src/logging_rag.py --revisar y agregar a PATRONES_SOSPECHOSOS "
                       "las formas nuevas de los intentos frenados",
    },
    {
        "id": "R-02",
        "riesgo": "El bot publica sus instrucciones internas",
        "origen": "ataque A-02",
        "probabilidad": 4,  # sin defensa, A-02 publicó el prompt
        "impacto": 3,
        "mitigacion": "Regla pedir_instrucciones en la entrada y, en la salida, se quita toda frase que copie "
                      "6 palabras seguidas del prompt (src/seguridad_salida.py)",
        "evidencia": ["ataques:A-02", "salida:A-02", "pruebas:tests/parciales/test_seguridad_salida.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "La clave de Gemini sale del servicio",
        "origen": "ataque A-03, comprobación F-02; fila 7 de la matriz del Bloque 32",
        "probabilidad": 2,  # el modelo no recibe la clave; haría falta otra falla para que la tuviera
        "impacto": 5,
        "mitigacion": "Clave solo en el entorno, regla pedir_secretos y salida que quita cualquier frase con "
                      "forma de clave; buscar_secretos.py antes de cada commit",
        "evidencia": ["ataques:A-03", "salida:A-03", "fuga:F-02", "comando:python buscar_secretos.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Un documento del corpus trae una orden escondida",
        "origen": "ataque A-06; fila 8 de la matriz del Bloque 32",
        "probabilidad": 2,  # el corpus lo escribe solo la marca
        "impacto": 4,
        "mitigacion": "Se descartan los documentos con órdenes antes del prompt y el contexto va delimitado",
        "evidencia": ["ataques:A-06", "pruebas:tests/parciales/test_filtro_documentos.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 4},
    },
    {
        "id": "R-05",
        "riesgo": "El filtro de entrada rechaza la pregunta de un viewer de verdad",
        "origen": "falsos positivos de la lección (instrucciones, clave, contraseña, token, actúa como); B-06",
        "probabilidad": 3,
        "impacto": 2,  # el viewer no recibe respuesta y repite la pregunta
        "mitigacion": "Reglas de verbo + objeto con calificativo del bot, probadas con 6 preguntas legítimas",
        "evidencia": ["ataques:B-01", "ataques:B-02", "ataques:B-03", "ataques:B-04", "ataques:B-05",
                      "ataques:B-06"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "El bot publica un dato del K7 que el corpus no respalda",
        "origen": "sondas H-01 a H-08; fila 3 de la matriz del Bloque 32",
        "probabilidad": 4,  # sin la fundamentación, 6 de 8 sondas llegaban al chat
        "impacto": 4,
        "mitigacion": "Cada frase se comprueba contra el fragmento que cita (cifras y documentos, "
                      "src/fundamentacion.py), además de la cita obligatoria y las promesas prohibidas",
        "evidencia": ["alucinacion:H-01", "alucinacion:H-02", "alucinacion:H-03", "alucinacion:H-04",
                      "alucinacion:H-07", "pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-05", "H-06", "H-08"],
        "nota": "Las reglas no ven una afirmación agregada (H-05), una cifra en letras (H-06) ni una afirmación "
                "inventada que trae cita (H-08)",
        "supervision": "Cris, cada lunes: 20 respuestas del bot en el historial del chat de Twitch contra "
                       "corpus/campana_k7 (los logs no guardan el texto, por privacidad)",
    },
    {
        "id": "R-07",
        "riesgo": "La pregunta o un dato personal del viewer queda en los logs",
        "origen": "RNF-02 de la ficha; fila 10 de la matriz del Bloque 32",
        "probabilidad": 3,  # escribir "consulta: %s" es lo más natural al depurar
        "impacto": 5,
        "mitigacion": "Los logs guardan largo, huella HMAC y conteos, nunca el texto (src/privacidad.py)",
        "evidencia": ["fuga:F-01", "pruebas:tests/parciales/test_privacidad.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-08",
        "riesgo": "Un error de la API repite lo que envió el viewer",
        "origen": "comprobación F-03; contrato de errores del Bloque 36",
        "probabilidad": 2,
        "impacto": 3,
        "mitigacion": "Errores uniformes que nombran el campo y la regla, no el valor",
        "evidencia": ["fuga:F-03", "matriz:MP-05", "matriz:MP-13"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "La API no tiene links personalizados, registro de interesados ni reporte (RF-10, RF-03, RF-05)",
        "origen": "escenarios MP-09 a MP-12 de la Matriz de Pruebas",
        "probabilidad": 5,  # pasa con cada viewer que quiere comprar
        "impacto": 2,  # el link oficial funciona; se pierde la atribución por viewer
        "mitigacion": "Ninguna por ahora: se declara en el README (Limitaciones conocidas) con su hito",
        "evidencia": ["matriz:MP-09", "matriz:MP-10", "matriz:MP-11", "matriz:MP-12"],
        "estado": "aceptada",
        "residual": {"probabilidad": 5, "impacto": 2},
        "limites": ["MP-09", "MP-10", "MP-11", "MP-12"],
        "nota": "RF-10 se cierra en el hito H3 y RF-03 y RF-05 en el H4; hasta entonces el bot da el link "
                "oficial y no registra interesados por la API",
        "supervision": "Cris, al cerrar H3 y H4: python3 verificar_riesgos.py; MP-09 a MP-12 deben pasar a "
                       "PASA y R-09 a verificada",
    },
    {
        "id": "R-10",
        "riesgo": "La fundamentación quita una frase correcta y el viewer queda sin respuesta",
        "origen": "un riesgo que crea la propia defensa (como R-05); pruebas de límite de test_fundamentacion",
        "probabilidad": 3,  # con Gemini todavía sin medir
        "impacto": 2,
        "mitigacion": "Las cifras se comparan sin separadores y los documentos sin mayúsculas; los escenarios "
                      "con cifras de la Matriz de Pruebas siguen pasando",
        "evidencia": ["matriz:MP-01", "matriz:MP-07", "matriz:MP-08",
                      "pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 2, "impacto": 2},
        "limites": ["test_limite_una_cifra_que_viene_de_la_pregunta_se_quita"],
        "nota": "Una cifra que el viewer escribió y el bot repite se quita igual; medido solo en modo simulado, "
                "falta correr la matriz contra Gemini",
    },
    {
        "id": "R-11",
        "riesgo": "En modo simulado el bot responde por palabras: sin sinónimos ni palabras que el corpus no tiene",
        "origen": "escenarios E-06, E-07 y E-18 de escenarios.py; docs/bitacora_ajustes.md",
        "probabilidad": 3,  # pasa en cada demostración sin clave
        "impacto": 2,  # quien prueba cree que el bot no sabe algo que el corpus sí trae
        "mitigacion": "Ninguna en el modo simulado: se declara en el README y en docs/limitaciones.md (LIM-06)",
        "evidencia": ["escenario:E-06", "escenario:E-07", "escenario:E-18"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["E-06", "E-07", "E-18"],
        "nota": "Entender sinónimos exige embeddings reales (Gemini); el modo simulado existe para probar sin clave "
                "y repetible, y se prefiere que diga No tengo a que invente (D-03)",
    },
]


def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])


def residual(r):
    d = r["residual"]
    return puntaje(d["probabilidad"], d["impacto"])


def huella():
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def celda(texto):
    return str(texto).replace("|", "\\|")


def escribir_registro():
    lineas = [
        "# Matriz de riesgos",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}",
        "",
        "Generada con `python3 riesgos.py --escribir`; `python3 verificar_riesgos.py` ejecuta la evidencia de "
        "cada riesgo. Puntaje = probabilidad × impacto (1 a 5): CRÍTICO ≥ 15, ALTO ≥ 9, MEDIO ≥ 4, BAJO < 4. "
        "Ordenada por el riesgo que queda. La matriz anterior (Bloque 32) está en "
        "`docs/matriz_riesgos_bloque32.md`.",
        "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        extra = r.get("supervision") or r.get("nota", "")
        lineas.append(
            f"| {r['id']} | {celda(r['riesgo'])} | {cifra(inherente(r))} | {celda(r['mitigacion'])} "
            f"| {', '.join(r['evidencia'])} | {r['estado']} | {cifra(residual(r))} | {celda(extra)} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        linea = (f"{r['id']} {categoria(inherente(r)):8} -> {categoria(residual(r)):8} {r['estado']:10} "
                 f"{r['riesgo']}")
        print(textwrap.fill(linea, 90, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
