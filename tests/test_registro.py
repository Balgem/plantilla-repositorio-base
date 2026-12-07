"""Pruebas de verificar_registro.py sobre textos escritos a mano (no necesitan git ni la composición)."""
import verificar_registro as vr

ZONA = """<!-- AUTO:INICIO -->
## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| API | real | contenedor |
| Chat de Twitch | respaldo | lo reemplaza el chat simulado |
| Modelo | simulado | modelo simulado |

## Resultados

- Escenarios: 2 de 3 cumplidos (por el chat simulado).
- Pruebas automáticas: 10 pasan, 0 fallan (0 omitidas).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | control | falta 'x' |
<!-- AUTO:FIN -->
"""
MANUAL = """
## Qué se observó

Los tres escenarios llegaron por el chat; uno falló por un límite conocido.

## Qué no se probó

{limites}

## Siguiente paso

Correr el escenario que falla con el modelo real, cinco veces, y anotar la proporción.
"""
BIEN = "El modelo real: el Modelo corrió simulado. El Chat de Twitch no está conectado: corrió con su respaldo."


def test_declarar_todas_las_piezas_simuladas_y_de_respaldo():
    ok, evidencia = vr.piezas_declaradas(ZONA + MANUAL.format(limites=BIEN))
    assert ok and "Chat de Twitch (respaldo)" in evidencia and "Modelo (simulado)" in evidencia


def test_no_basta_con_nombrar_el_respaldo_si_falta_lo_simulado():
    # La versión de la actividad solo miraba la primera pieza en respaldo: esto pasaba.
    ok, evidencia = vr.piezas_declaradas(ZONA + MANUAL.format(limites="Twitch no se probó: chat de twitch con respaldo."))
    assert not ok and "'Modelo' corrió en simulado" in evidencia


def test_un_modo_desconocido_no_se_acepta():
    texto = ZONA.replace("| Modelo | simulado |", "| Modelo | desconocido |") + MANUAL.format(limites=BIEN)
    assert not vr.piezas_declaradas(texto)[0]


def test_la_tabla_debe_sumar_lo_que_dice_la_cifra(monkeypatch):
    monkeypatch.setattr(vr, "ESCENARIOS", [{}, {}, {}])
    assert vr.cifras_coherentes(ZONA)[0]
    ok, evidencia = vr.cifras_coherentes(ZONA.replace("| E-03 | control | falta 'x' |", "| E-03 | control | pasa |"))
    assert not ok and "la tabla suma 3 de 3, la cifra dice 2 de 3" in evidencia


def test_secciones_con_completar_o_breves():
    texto = ZONA + MANUAL.format(limites="[COMPLETAR] algo").replace(
        "Correr el escenario que falla con el modelo real, cinco veces, y anotar la proporción.", "Nada.")
    ok, evidencia = vr.manual_completo(texto)
    assert not ok and "'Qué no se probó' sigue sin completar" in evidencia and "'Siguiente paso' es demasiado breve" in evidencia


def test_las_secciones_deben_estar_debajo_de_la_zona_automatica():
    texto = "## Qué se observó\nx\n## Qué no se probó\ny\n## Siguiente paso\nz\n" + ZONA
    assert not vr.estructura(texto)[0]


def test_un_valor_con_forma_de_secreto_se_rechaza():
    texto = ZONA + MANUAL.format(limites=BIEN) + "\nMI_API_KEY=abc123xyz789\n"
    assert vr.sin_secretos(texto) == (False, "el registro tiene forma de secreto")
