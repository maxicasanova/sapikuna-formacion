from rest_framework.permissions import BasePermission


def permiso_requerido(codename, mensaje):
    """Factory de permisos granulares (`request.user.has_perm(codename)`).

    Resguardo real del doble gating: la API responde 403 sin el permiso. El
    frontend además oculta la opción (nunca la deshabilita).
    """

    class _PermisoRequerido(BasePermission):
        message = mensaje

        def has_permission(self, request, view):
            return bool(
                request.user
                and request.user.is_authenticated
                and request.user.has_perm(codename)
            )

    _PermisoRequerido.__name__ = f"PermisoRequerido_{codename.replace('.', '_')}"
    return _PermisoRequerido
