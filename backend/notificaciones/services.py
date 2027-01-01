from datetime import timedelta

from django.contrib.auth.backends import ModelBackend
from django.utils import timezone

from .models import Notificacion

ULTIMAS = 20
DIAS_QUE_SE_GUARDAN = 180


def notificar(usuarios, titulo, url, texto=""):
    """Un aviso a cada cuenta. Llamarla dentro de la transacción del hecho que
    avisa: si se revierte, el aviso también. Devuelve cuántos creó."""
    if not url.startswith("/") or url.startswith("//"):
        raise ValueError("La notificación tiene que llevar a una ruta del sitio.")
    avisos = [
        Notificacion(usuario_id=pk, titulo=titulo[:200], texto=texto[:300], url=url)
        for pk in {getattr(u, "pk", u) for u in usuarios}
    ]
    Notificacion.objects.bulk_create(avisos)
    return len(avisos)


def equipo_con_permiso(permiso):
    """Cuentas activas que tienen el permiso (propio, por grupo o superusuario).
    TODO multi-escuela: solo el equipo de la escuela correspondiente."""
    return ModelBackend().with_perm(permiso)


def ultimas(usuario):
    propias = Notificacion.objects.filter(usuario=usuario)
    return list(propias[:ULTIMAS]), propias.filter(leida_en__isnull=True).count()


def marcar_leidas(usuario, hasta):
    """Marca hasta la última que la persona llegó a ver: una que entró recién,
    con la lista ya abierta, sigue sin leer."""
    return Notificacion.objects.filter(usuario=usuario, pk__lte=hasta, leida_en__isnull=True).update(
        leida_en=timezone.now()
    )


def borrar_viejas(ahora=None):
    limite = (ahora or timezone.now()) - timedelta(days=DIAS_QUE_SE_GUARDAN)
    return Notificacion.objects.filter(created_at__lt=limite).delete()[0]
