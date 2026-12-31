from django.urls import path

from .views import WebhookMercadoPagoView
from .views_alumna import PagarCuotaView

urlpatterns = [
    path("webhook/mercadopago/<slug:escuela>/", WebhookMercadoPagoView.as_view(), name="webhook-mercadopago"),
    path("<int:pk>/pagar/", PagarCuotaView.as_view(), name="pagar-cuota"),
]
