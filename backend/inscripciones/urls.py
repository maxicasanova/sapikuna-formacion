from rest_framework.routers import SimpleRouter

from .views import InscripcionViewSet

router = SimpleRouter()
router.register("inscripciones", InscripcionViewSet, basename="inscripcion")

urlpatterns = router.urls
