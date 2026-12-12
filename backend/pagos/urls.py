from django.urls import path

from .views import WebhookMercadoPagoView

urlpatterns = [
    path("webhook/mercadopago/<slug:escuela>/", WebhookMercadoPagoView.as_view(), name="webhook-mercadopago"),
]
