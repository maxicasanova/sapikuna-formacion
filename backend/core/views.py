from django.http import JsonResponse


def csrf_rechazado(request, reason=""):
    """CSRF_FAILURE_VIEW: misma forma de error que el resto de la API."""
    return JsonResponse(
        {"code": "csrf_invalido", "detail": "La sesión expiró o el formulario es inválido. Recargá la página."},
        status=403,
    )
