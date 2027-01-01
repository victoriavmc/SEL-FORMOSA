from django.core.management.base import BaseCommand, CommandError

from accounts.correo import enviar_invitacion
from accounts.models import Usuario


class Command(BaseCommand):
    help = (
        "Reenvía la invitación de activación a una cuenta que todavía no creó su contraseña. "
        "No duplica la cuenta ni cambia contraseñas."
    )

    def add_arguments(self, parser):
        parser.add_argument("email", help="Correo de la cuenta pendiente de activar.")

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        usuario = Usuario.objects.filter(email=email).first()
        if usuario is None:
            raise CommandError("No existe una cuenta con ese correo.")
        if usuario.has_usable_password():
            raise CommandError("Esa cuenta ya tiene contraseña. Usá «Enviar enlace de recuperación» desde la gestión de accesos.")
        try:
            enviar_invitacion(usuario)
        except Exception as error:
            raise CommandError(f"No se pudo enviar el correo: {error}")
        self.stdout.write(self.style.SUCCESS(f"Invitación enviada a {email}."))
