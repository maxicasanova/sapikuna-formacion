import re
import unicodedata
from urllib.parse import quote

# Comillas dobles y backslash permiten cortar el valor de un parámetro de
# header (ej. filename="x"; algo=inyectado) — se sacan, no se escapan: como
# nunca aparecen en un nombre de archivo legítimo, sacarlos es invisible para
# el caso normal y más simple/robusto que escaparlos correctamente en las dos
# variantes del header (quoted-string vs percent-encoding). \r/\n habilitan
# la inyección de otro header completo (CRLF injection / response splitting)
# y Django además los rechaza de lleno con un BadHeaderError si llegan a
# HttpResponse.__setitem__ — mejor sacarlos acá que romper la descarga entera
# con un 500 por un nombre de archivo con un salto de línea.
_CARACTERES_PELIGROSOS = re.compile(r'[\r\n"\\]')


def content_disposition(disposicion, nombre_original):
    """
    Arma un header Content-Disposition sanitizado (RFC 6266, formato de dos
    partes) a partir de un nombre de archivo provisto por el usuario.
    `disposicion` es "inline" o "attachment".

    Devuelve ambas variantes juntas:
    - `filename="..."`: versión simplificada a ASCII (acentos/ñ removidos vía
      normalización NFKD), de respaldo para clientes viejos que no entienden
      la variante siguiente.
    - `filename*=UTF-8''...`: el nombre real, percent-encoded (RFC 5987) —
      preserva acentos/ñ tal cual, y es lo que efectivamente usan los
      navegadores modernos cuando ambas variantes están presentes (toman la
      última que entienden, que es esta).

    Centralizado acá para no reimplementar el sanitizado en cada lugar del
    proyecto que sirve un archivo (o genera un export) con un nombre que no
    es un literal fijo del código — ver contable/views.py.
    """
    nombre = _CARACTERES_PELIGROSOS.sub("", nombre_original or "")

    ascii_fallback = (
        unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    ) or "archivo"
    utf8_percent_encoded = quote(nombre, safe="") or "archivo"

    return f'{disposicion}; filename="{ascii_fallback}"; ' f"filename*=UTF-8''{utf8_percent_encoded}"
