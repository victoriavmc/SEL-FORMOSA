from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from accounts.correo import enviar_enlace_clave
from accounts.models import Usuario


class Command(BaseCommand):
    help = (
        "Crea una cuenta de acceso al panel con su rol y envía un correo para que la persona "
        "cree su contraseña. No se pide contraseña por consola."
    )

    def add_arguments(self, parser):
        parser.add_argument("email", help="Correo de la cuenta.")
        parser.add_argument(
            "--rol",
            required=True,
            choices=[Usuario.Rol.ENCARGADA, Usuario.Rol.RECUPERACION],
            help="encargada (productos) o recuperacion (reenvío de enlaces).",
        )

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        try:
            validate_email(email)
        except ValidationError as error:
            raise CommandError("El correo no tiene un formato válido.") from error

        if Usuario.objects.filter(email=email).exists():
            raise CommandError("Ya existe una cuenta con ese correo. No se cambian roles desde acá.")

        usuario = Usuario.objects.create_user(email=email, password=None, rol=options["rol"])

        try:
            enviar_enlace_clave(usuario, alta=True)
        except Exception as error:  # el correo puede fallar sin que la cuenta quede rota
            self.stderr.write(
                f"La cuenta se creó, pero no se pudo enviar el correo: {error}. "
                "Usá «Olvidé mi contraseña» en el sitio para reenviarlo."
            )
            return

        self.stdout.write(self.style.SUCCESS(f"Cuenta creada. Se envió a {email} el enlace para crear la contraseña."))
