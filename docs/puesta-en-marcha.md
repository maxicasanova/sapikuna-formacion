# Puesta en marcha de una instancia

Después de cada deploy, `entrypoint` aplica las migraciones. Además:

1. `docker compose exec backend python manage.py seed_sapikuna`. Es idempotente: no pisa nada que ya exista. Crea la escuela, la formación, la cohorte 2027, el grupo "Administración" con sus permisos y los textos iniciales de la página. Si todavía no hay ninguna cohorte en la página principal, destaca la de 2027. **Excepción:** si la base todavía tiene la cohorte `diplomatura-2027`, renombrar antes el curso (`formacion-integral-telar`) y la cohorte (`formacion-2027`); si no, el comando crea un curso duplicado.
2. En el panel, en **Configuración**, la cohorte que corresponda tiene que mostrar "Es la que muestra la página principal". Si no, usar "Mostrar en la página principal". Sin cohorte destacada, la página principal muestra "Pronto anunciamos la próxima formación". El panel de inscriptas no depende de esto: tiene su propio selector de cohorte.
3. Los textos y fotos de la página se editan en **Página principal**, con el permiso `cursos.puede_editar_pagina`.
4. La página **La escuela** (`/escuela`) la carga el seed la primera vez (solo si está vacía) y después se edita en **Página La escuela**, con el mismo permiso. Ahí se suben las fotos de la galería.
5. Si la página principal ya existía antes de que se sumaran la cita y los reconocimientos de Dirección académica, esos campos quedan vacíos: se completan a mano en **Página principal → Dirección académica** (los textos de referencia están en `seed_sapikuna.py`, `PAGINA_FORMACION["direccion"]`).

## Cuentas del panel

Dar acceso al panel (grupo, permisos o `is_staff` desde Django Admin) solo a cuentas que creó la escuela o que ya tienen el email confirmado (en Admin, "Emails confirmados"). A una cuenta del panel no se le quita la contraseña al entrar con Google ni al darle un taller, para que no quede afuera de Django Admin; si la cuenta la registró otra persona con un email ajeno, esa contraseña seguiría sirviendo.
