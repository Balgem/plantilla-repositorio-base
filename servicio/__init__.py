"""API HTTP del bot (Bloque 35): esquemas.py (contrato), logica.py (funcionalidad), config.py (entorno) y main.py (endpoints)."""
import sys
from pathlib import Path

# Los módulos del Módulo 2 viven en src/ (configuracion, logging_rag...): que se puedan importar desde la API.
_SRC = str(Path(__file__).resolve().parent.parent / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
