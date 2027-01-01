from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from accounts import auditoria, limites


class Command(BaseCommand):
    help = (
        "Tareas periódicas: purga de auditoría (más de 30 días), contadores de límites vencidos, "
        "sesiones vencidas y checkpoint del archivo WAL de SQLite. Lo ejecuta un timer de systemd cada hora."
    )

    def handle(self, *args, **options):
        audit = auditoria.purgar()
        limites_borrados = limites.purgar_vencidos()
        call_command("clearsessions", verbosity=0)
        if connection.in_atomic_block:
            # El checkpoint no puede correr dentro de una transacción. En el timer nunca ocurre.
            self.stderr.write("Checkpoint del WAL omitido: el comando corre dentro de una transacción.")
        else:
            with connection.cursor() as cursor:
                # Vuelca el WAL a la base y lo trunca. journal_size_limit ya acota su tamaño.
                cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        self.stdout.write(
            f"{timezone.now().isoformat(timespec='seconds')} UTC: auditoría purgada={audit}, "
            f"límites vencidos={limites_borrados}, sesiones vencidas y WAL procesados."
        )
