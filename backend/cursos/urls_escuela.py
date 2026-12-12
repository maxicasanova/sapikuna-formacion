from rest_framework.routers import SimpleRouter

from .views_escuela import CursoEscuelaViewSet, EdicionEscuelaViewSet, PlanEscuelaViewSet

router = SimpleRouter()
router.register("cursos", CursoEscuelaViewSet, basename="escuela-curso")
router.register("ediciones", EdicionEscuelaViewSet, basename="escuela-edicion")
router.register("planes", PlanEscuelaViewSet, basename="escuela-plan")

urlpatterns = router.urls
