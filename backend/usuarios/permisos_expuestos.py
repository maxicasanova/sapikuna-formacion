"""Permisos granulares que se exponen en /auth/me/ como `puede_<codename>`.

Cada app que define un permiso nuevo lo agrega acá (codename completo
"app_label.codename"). El frontend usa estos flags para OCULTAR (nunca
deshabilitar) las opciones; el resguardo real es el 403 de la API.
"""

PERMISOS_EXPUESTOS = [
    # Se completan en los bloques siguientes (inscripciones, cursos, pagos).
]
