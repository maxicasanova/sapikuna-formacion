# Puesta en marcha de una instancia

Después de cada deploy, `entrypoint` aplica las migraciones. Además:

1. `docker compose exec backend python manage.py seed_sapikuna`. Es idempotente: no pisa nada que ya exista. Crea la escuela, la diplomatura, la cohorte 2027, el grupo "Administración" con sus permisos y los textos iniciales de la página. Si todavía no hay ninguna cohorte en la página principal, destaca la de 2027.
2. En el panel, en **Configuración**, la cohorte que corresponda tiene que mostrar "Es la que muestra la página principal". Si no, usar "Mostrar en la página principal". Sin cohorte destacada, la página principal muestra "Pronto anunciamos la próxima formación". El panel de inscriptas no depende de esto: tiene su propio selector de cohorte.
3. Los textos y fotos de la página se editan en **Página principal**, con el permiso `cursos.puede_editar_pagina`.
