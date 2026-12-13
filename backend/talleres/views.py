from django.db.models import Count, Prefetch, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from archivos import services as archivos_services
from archivos.views import datos_de, servir
from core.exceptions import ErrorDeNegocio
from core.http import content_disposition
from core.permissions import permiso_requerido
from escuelas.models import Escuela
from inscripciones.views_panel import PuedeExportar, PuedeGestionar, PuedeVer

from . import services
from .models import Acceso, Leccion, MaterialTaller, Pack, Solicitud, Taller
from .serializers import (
    AccesoEscuelaSerializer,
    DarAccesoSerializer,
    LeccionEscuelaSerializer,
    MaterialTallerEscuelaSerializer,
    MiTallerSerializer,
    PackEscuelaSerializer,
    PackPublicoSerializer,
    SolicitudEscuelaSerializer,
    SolicitudPublicaSerializer,
    TallerEscuelaSerializer,
    TallerPublicoDetalleSerializer,
    TallerPublicoSerializer,
    mi_taller_detalle,
)

PuedeGestionarTalleres = permiso_requerido(
    "talleres.puede_gestionar_talleres", "No tenés permiso para gestionar los talleres."
)


def _escuela():
    """TODO multi-escuela: la escuela del usuario. Hoy hay una sola activa."""
    escuela = Escuela.objects.filter(activa=True).first()
    if escuela is None:
        raise ErrorDeNegocio("No hay una escuela activa.", code="sin_escuela")
    return escuela


def _entero(valor, parametro):
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ErrorDeNegocio("Filtro inválido.", code=f"{parametro}_invalido", status_code=400)


# ── Público ───────────────────────────────────────────────────────────────────


def _talleres_publicados():
    return Taller.objects.filter(publicado=True, escuela__activa=True).prefetch_related("lecciones")


class CatalogoView(APIView):
    """GET /publico/talleres/ — talleres y packs publicados."""

    permission_classes = [AllowAny]

    def get(self, request):
        talleres = _talleres_publicados()
        packs = Pack.objects.filter(publicado=True, escuela__activa=True).prefetch_related("talleres")
        return Response(
            {
                "talleres": TallerPublicoSerializer(talleres, many=True).data,
                "packs": [p for p in PackPublicoSerializer(packs, many=True).data if len(p["talleres"]) >= 2],
            }
        )


class TallerPublicoView(APIView):
    """GET /publico/talleres/{slug}/ — nunca devuelve los videos de las clases."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        # TODO multi-escuela: filtrar por la escuela del sitio (el slug es único por escuela).
        taller = _talleres_publicados().prefetch_related("packs__talleres").filter(slug=slug).first()
        if taller is None:
            raise Http404
        return Response(TallerPublicoDetalleSerializer(taller).data)


class PackPublicoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        pack = get_object_or_404(
            Pack.objects.filter(publicado=True, escuela__activa=True).prefetch_related("talleres"), slug=slug
        )
        datos = PackPublicoSerializer(pack).data
        if len(datos["talleres"]) < 2:
            raise Http404
        return Response(datos)


class LimiteSolicitudes(SimpleRateThrottle):
    """Límite propio por IP (formulario público, sin cuenta)."""

    scope = "solicitudes_talleres"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


@method_decorator(csrf_protect, name="dispatch")
class SolicitarView(APIView):
    """POST /publico/escuelas/{slug}/solicitudes-talleres/ — pedir un taller o pack.
    La escuela responde por email con el precio y la forma de pago."""

    permission_classes = [AllowAny]
    throttle_classes = [LimiteSolicitudes]

    def post(self, request, slug):
        escuela = get_object_or_404(Escuela, slug=slug, activa=True)
        entrada = SolicitudPublicaSerializer(data=request.data, context={"escuela": escuela})
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        if not datos.pop("sitio_web", ""):
            services.crear_solicitud(escuela, datos, alumna=request.user)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


# ── Alumna ────────────────────────────────────────────────────────────────────


class MisTalleresView(APIView):
    """GET /talleres/mios/ — talleres con acceso vigente."""

    def get(self, request):
        return Response(MiTallerSerializer(services.mis_talleres(request.user), many=True).data)


class MiTallerView(APIView):
    """GET /talleres/mios/{slug}/ — clases con video y material. Sin acceso: 404."""

    def get(self, request, slug):
        taller = services.taller_para_alumna(request.user, slug)
        return Response(mi_taller_detalle(taller))


class MaterialAlumnaView(APIView):
    """GET /talleres/materiales/{id}/archivo/ — descarga solo con acceso vigente."""

    def get(self, request, material_id):
        return servir(services.material_para_alumna(request.user, material_id).archivo, publico=False)


# ── Escuela: contenido (puede_gestionar_talleres) ─────────────────────────────


class _BaseContenido(viewsets.ModelViewSet):
    permission_classes = [PuedeGestionarTalleres]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "escuela": _escuela()}


class TallerEscuelaViewSet(_BaseContenido):
    """Un taller no se borra (puede tener alumnas): se despublica."""

    serializer_class = TallerEscuelaSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        return Taller.objects.filter(escuela=_escuela()).annotate(
            n_clases=Count("lecciones", distinct=True),
            n_accesos=Count("accesos", filter=Q(accesos__revocado_en__isnull=True), distinct=True),
        )

    def perform_create(self, serializer):
        serializer.save(escuela=_escuela())


class LeccionEscuelaViewSet(_BaseContenido):
    serializer_class = LeccionEscuelaSerializer

    @action(detail=False, methods=["post"])
    def reordenar(self, request):
        """POST {taller, ids: [...]}: deja las clases en ese orden (0, 1, 2…), todo junto."""
        taller = get_object_or_404(Taller, pk=_entero(request.data.get("taller"), "taller"), escuela=_escuela())
        ids = request.data.get("ids")
        if not isinstance(ids, list):
            raise ErrorDeNegocio("Mandá la lista de clases.", code="ids_invalidos", status_code=400)
        services.reordenar_lecciones(taller, [_entero(i, "ids") for i in ids])
        return Response(LeccionEscuelaSerializer(taller.lecciones.all(), many=True).data)

    def get_queryset(self):
        qs = Leccion.objects.filter(taller__escuela=_escuela())
        taller = self.request.query_params.get("taller")
        if self.action == "list" and taller:
            qs = qs.filter(taller_id=_entero(taller, "taller"))
        return qs

    def perform_create(self, serializer):
        taller = serializer.validated_data["taller"]
        if taller.escuela_id != _escuela().pk:
            raise ErrorDeNegocio("Ese taller es de otra escuela.", code="otra_escuela", status_code=400)
        if "orden" in serializer.validated_data:
            serializer.save()
        else:  # al final, aunque se hayan borrado clases del medio
            serializer.save(orden=services.siguiente_orden(taller))


class MaterialEscuelaViewSet(_BaseContenido):
    """Un archivo que deja de usarse lo borra la limpieza diaria
    (archivos.services.limpiar_huerfanos)."""

    serializer_class = MaterialTallerEscuelaSerializer

    def get_queryset(self):
        qs = MaterialTaller.objects.filter(taller__escuela=_escuela()).select_related("archivo")
        taller = self.request.query_params.get("taller")
        if self.action == "list" and taller:
            qs = qs.filter(taller_id=_entero(taller, "taller"))
        return qs

    def perform_create(self, serializer):
        if serializer.validated_data["taller"].escuela_id != _escuela().pk:
            raise ErrorDeNegocio("Ese taller es de otra escuela.", code="otra_escuela", status_code=400)
        serializer.save()

    @action(detail=True, methods=["get"])
    def archivo(self, request, pk=None):
        material = self.get_object()
        if not material.archivo_id:
            raise Http404
        return servir(material.archivo, publico=False)


class PackEscuelaViewSet(_BaseContenido):
    serializer_class = PackEscuelaSerializer

    def get_queryset(self):
        return Pack.objects.filter(escuela=_escuela()).prefetch_related("talleres")

    def perform_create(self, serializer):
        serializer.save(escuela=_escuela())

    def perform_destroy(self, instance):
        # Un pedido pendiente sin su pack quedaría sin saber qué pidió.
        if instance.solicitudes.filter(atendida_en__isnull=True).exists():
            raise ErrorDeNegocio(
                "Hay pedidos pendientes de este pack. Atendelos primero, o despublicalo en lugar de borrarlo.",
                code="pack_con_pedidos",
            )
        instance.delete()


class SubirMaterialTallerView(APIView):
    """POST /escuela/talleres-archivos/ (multipart, campo `archivo`): PDF o imagen."""

    permission_classes = [PuedeGestionarTalleres]
    parser_classes = [MultiPartParser]

    def post(self, request):
        archivo = archivos_services.subir_material(request.FILES.get("archivo"), request.user)
        return Response(datos_de(archivo), status=status.HTTP_201_CREATED)


# ── Escuela: alumnas (permisos de inscripciones) ──────────────────────────────


class AccesoEscuelaViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Quién tiene acceso a qué. Ver: puede_ver_inscripciones; dar y quitar:
    puede_gestionar_inscripciones; exportar: puede_exportar_inscripciones."""

    serializer_class = AccesoEscuelaSerializer
    pagination_class = None

    def get_permissions(self):
        clases = [PuedeVer]
        if self.action == "exportar":
            clases.append(PuedeExportar)
        elif self.action in ("create", "quitar"):
            clases.append(PuedeGestionar)
        return [c() for c in clases]

    def get_queryset(self):
        qs = Acceso.objects.filter(taller__escuela=_escuela()).select_related(
            "taller", "alumna", "otorgado_por", "revocado_por"
        )
        if self.action in ("list", "exportar"):
            params = self.request.query_params
            if params.get("taller"):
                qs = qs.filter(taller_id=_entero(params["taller"], "taller"))
            if params.get("vigentes") == "1":
                qs = qs.filter(revocado_en__isnull=True)
            if params.get("search"):
                qs = qs.filter(alumna__email__icontains=params["search"].strip())
        return qs

    def create(self, request):
        escuela = _escuela()
        entrada = DarAccesoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        if any(t.escuela_id != escuela.pk for t in datos["talleres"]):
            raise ErrorDeNegocio("Hay talleres de otra escuela.", code="otra_escuela", status_code=400)
        solicitud = datos.get("solicitud")
        if solicitud is not None and solicitud.escuela_id != escuela.pk:
            raise ErrorDeNegocio("Esa solicitud es de otra escuela.", code="otra_escuela", status_code=400)
        usuario, nuevos, cuenta_nueva = services.dar_acceso(
            email=datos["email"],
            nombre=datos.get("nombre", ""),
            apellido=datos.get("apellido", ""),
            talleres=datos["talleres"],
            nota=datos.get("nota", ""),
            solicitud=solicitud,
            otorgado_por=request.user,
        )
        return Response(
            {
                "email": usuario.email,
                "cuenta_nueva": cuenta_nueva,
                "accesos_nuevos": AccesoEscuelaSerializer(nuevos, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"])
    def talleres(self, request):
        """Talleres para elegir al dar acceso (también los no publicados)."""
        return Response(
            [{"id": t.id, "nombre": t.nombre, "publicado": t.publicado}
             for t in Taller.objects.filter(escuela=_escuela()).order_by("orden", "nombre")]
        )

    @action(detail=True, methods=["post"])
    def quitar(self, request, pk=None):
        acceso = services.quitar_acceso(self.get_object(), request.user)
        return Response(AccesoEscuelaSerializer(acceso).data)

    @action(detail=False, methods=["get"])
    def exportar(self, request):
        contenido = services.exportar_accesos_csv(self.get_queryset())
        respuesta = HttpResponse(contenido, content_type="text/csv; charset=utf-8")
        respuesta["Content-Disposition"] = content_disposition(
            "attachment", f"accesos-talleres-{timezone.localdate():%Y-%m-%d}.csv"
        )
        return respuesta


class SolicitudEscuelaViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Pedidos desde la página. Ver: puede_ver_inscripciones; marcar atendida:
    puede_gestionar_inscripciones ("Dar acceso" con la solicitud la marca sola)."""

    serializer_class = SolicitudEscuelaSerializer
    pagination_class = None

    def get_permissions(self):
        clases = [PuedeVer]
        if self.action == "atender":
            clases.append(PuedeGestionar)
        return [c() for c in clases]

    def get_queryset(self):
        qs = Solicitud.objects.filter(escuela=_escuela()).select_related("taller", "atendida_por").prefetch_related(
            Prefetch("pack__talleres")
        )
        if self.action == "list" and self.request.query_params.get("pendientes") == "1":
            qs = qs.filter(atendida_en__isnull=True)
        return qs

    @action(detail=True, methods=["post"])
    def atender(self, request, pk=None):
        solicitud = services.atender_solicitud(self.get_object(), request.user)
        return Response(SolicitudEscuelaSerializer(solicitud).data)
