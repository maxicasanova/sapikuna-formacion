"""Stage: igual que producción salvo que los docs de la API siguen expuestos (con login)."""
from .prod import *  # noqa: F401,F403

EXPONER_DOCS_API = True
