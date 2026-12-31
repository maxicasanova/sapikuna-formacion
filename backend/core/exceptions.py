from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class ErrorDeNegocio(APIException):
    """Regla de negocio violada (409 por defecto). Siempre con un `code` estable."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "La operación no es válida en el estado actual."
    default_code = "conflicto"

    def __init__(self, detail=None, code=None, status_code=None):
        if status_code is not None:
            self.status_code = status_code
        super().__init__(detail=detail, code=code)


def handler_con_codigo(exc, context):
    """Asegura que todo error de la API tenga la forma {"code", "detail"}.

    Los errores de validación de serializers mantienen además el detalle por
    campo en "errors".
    """
    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, dict) and "detail" in data and len(data) == 1:
        codigos = exc.get_codes() if hasattr(exc, "get_codes") else None
        code = codigos if isinstance(codigos, str) else "error"
        response.data = {"code": code, "detail": str(data["detail"])}
    else:
        response.data = {"code": "validacion", "detail": "Revisá los datos enviados.", "errors": data}
    return response
