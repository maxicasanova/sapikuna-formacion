import factory

from usuarios.models import Usuario


class UsuarioFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Usuario
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"alumna{n}@ejemplo.com")
    first_name = factory.Faker("first_name", locale="es_AR")
    last_name = factory.Faker("last_name", locale="es_AR")
    password = factory.PostGenerationMethodCall("set_password", "clave-de-prueba-123")

    @factory.post_generation
    def _guardar(obj, create, extracted, **kwargs):
        if create:
            obj.save()
