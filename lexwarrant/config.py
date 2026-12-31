import json, os
from .core import LexWarrant


def abrir() -> LexWarrant:
    """Configuracion por entorno. La clave nunca debe estar al alcance del agente."""
    clave = os.environ.get("LEXWARRANT_CLAVE", "")
    if not clave:
        raise SystemExit("Defini LEXWARRANT_CLAVE (python -c \"import secrets;print(secrets.token_hex(32))\")")
    with open(os.environ.get("LEXWARRANT_POLITICA", "politicas/hotel.json"), encoding="utf-8") as f:
        politica = json.load(f)
    return LexWarrant(os.environ.get("LEXWARRANT_DB", "lexwarrant.db"), bytes.fromhex(clave), politica)
