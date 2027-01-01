"""Hasher de contraseñas: Argon2id explícito.

Django ya usa Argon2 por defecto, pero el tipo y los costos quedan implícitos.
Acá se fijan: Argon2id (tipo ID), tiempo 3, 64 MiB de memoria y 2 hilos.
Los costos se eligen para un VPS chico: cada login consume la memoria de un solo hash.
"""

from argon2 import Type
from django.contrib.auth.hashers import Argon2PasswordHasher


class Argon2idHasher(Argon2PasswordHasher):
    algorithm = "argon2"
    time_cost = 3
    memory_cost = 65536  # KiB, 64 MiB
    parallelism = 2

    def encode(self, password, salt):
        argon2 = self._load_library()
        data = argon2.low_level.hash_secret(
            password.encode(),
            salt.encode(),
            time_cost=self.time_cost,
            memory_cost=self.memory_cost,
            parallelism=self.parallelism,
            hash_len=32,
            type=Type.ID,
        )
        return self.algorithm + data.decode("ascii")
