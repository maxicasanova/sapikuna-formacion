"""Permisos granulares que se exponen en /auth/me/ como `puede_<codename>`.

Cada app que define un permiso nuevo lo agrega acá (codename completo
"app_label.codename"). El frontend usa estos flags para OCULTAR (nunca
deshabilitar) las opciones; el resguardo real es el 403 de la API.
"""

PERMISOS_EXPUESTOS = [
    "inscripciones.puede_ver_inscripciones",
    "inscripciones.puede_exportar_inscripciones",
    "inscripciones.puede_gestionar_inscripciones",
    "cursos.puede_gestionar_oferta",
    "cursos.puede_editar_pagina",
    "campus.puede_gestionar_campus",
    "talleres.puede_gestionar_talleres",
]
