"""Links de YouTube: lo único que se acepta y se guarda es el id del video."""

import re
from urllib.parse import parse_qs, urlparse

ID_YOUTUBE = re.compile(r"^[A-Za-z0-9_-]{11}$")
HOSTS_YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}


def id_de_youtube(valor):
    """Id del video a partir de un link de YouTube (o del id solo). None si no es
    un link de YouTube válido: no se guarda ningún otro dominio."""
    valor = (valor or "").strip()
    if ID_YOUTUBE.match(valor):
        return valor
    try:
        url = urlparse(valor)
    except ValueError:
        return None
    if url.scheme not in ("http", "https"):
        return None
    host = (url.hostname or "").lower()
    candidato = None
    if host == "youtu.be":
        candidato = url.path.lstrip("/").split("/")[0]
    elif host in HOSTS_YOUTUBE:
        if url.path == "/watch":
            candidato = (parse_qs(url.query).get("v") or [""])[0]
        else:
            partes = url.path.strip("/").split("/")
            if len(partes) == 2 and partes[0] in ("embed", "shorts", "live", "v"):
                candidato = partes[1]
    return candidato if candidato and ID_YOUTUBE.match(candidato) else None
