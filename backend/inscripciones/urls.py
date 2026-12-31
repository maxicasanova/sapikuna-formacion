from rest_framework.routers import SimpleRouter

from .views import InscripcionViewSet
from .views_panel import InscripcionPanelViewSet

router = SimpleRouter()
router.register("inscripciones", InscripcionViewSet, basename="inscripcion")
router.register("escuela/inscripciones", InscripcionPanelViewSet, basename="panel-inscripcion")

urlpatterns = router.urls
