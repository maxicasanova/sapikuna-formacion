from django.urls import path
from rest_framework.routers import SimpleRouter

from .views_escuela import CursoEscuelaViewSet, CursosParaPaginaView, PaginaCursoView, EdicionEscuelaViewSet, PlanEscuelaViewSet

router = SimpleRouter()
router.register("cursos", CursoEscuelaViewSet, basename="escuela-curso")
router.register("ediciones", EdicionEscuelaViewSet, basename="escuela-edicion")
router.register("planes", PlanEscuelaViewSet, basename="escuela-plan")

urlpatterns = [
    path("paginas/", CursosParaPaginaView.as_view(), name="escuela-paginas"),
    path("cursos/<int:curso_id>/pagina/", PaginaCursoView.as_view(), name="escuela-curso-pagina"),
    *router.urls,
]
