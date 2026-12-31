from django import forms
from django.contrib import admin

from .models import ConfiguracionMercadoPago, Pago


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    """Solo lectura: los pagos los crean y confirman los servicios y el webhook."""

    list_display = ("id", "inscripcion", "concepto", "numero_cuota", "monto", "moneda", "estado", "vencimiento")
    list_filter = ("estado", "concepto", "moneda")
    search_fields = ("external_reference", "mp_payment_id", "inscripcion__alumna__email")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ConfiguracionMercadoPagoForm(forms.ModelForm):
    # Los secretos nunca se muestran de vuelta; dejarlos vacíos conserva el valor guardado.
    access_token = forms.CharField(required=False, widget=forms.PasswordInput(render_value=False))
    webhook_secret = forms.CharField(required=False, widget=forms.PasswordInput(render_value=False))

    class Meta:
        model = ConfiguracionMercadoPago
        fields = ["escuela", "public_key", "access_token", "webhook_secret", "notification_url"]

    def clean(self):
        datos = super().clean()
        if self.instance.pk:
            for campo in ("access_token", "webhook_secret"):
                if not datos.get(campo):
                    datos[campo] = getattr(self.instance, campo)
        return datos


@admin.register(ConfiguracionMercadoPago)
class ConfiguracionMercadoPagoAdmin(admin.ModelAdmin):
    form = ConfiguracionMercadoPagoForm
    list_display = ("escuela", "completa", "actualizado_en")
