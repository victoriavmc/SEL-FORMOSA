"""Genera DJANGO_SECRET_KEY si falta o está vacía. Nunca sobrescribe un valor existente.

Uso (en el servidor, con el archivo de entorno):
  sudo python3 deploy/generar_secretos.py /etc/sel/sel.env

No imprime el secreto: sólo informa qué variables generó. Escribe el archivo de forma atómica.
"""

import os
import secrets
import sys
from pathlib import Path

CLAVE = "DJANGO_SECRET_KEY"


def main(ruta: str) -> None:
    destino = Path(ruta)
    lineas = destino.read_text(encoding="utf-8").splitlines() if destino.exists() else []

    existe = False
    for indice, linea in enumerate(lineas):
        if linea.startswith(f"{CLAVE}="):
            existe = True
            if linea.split("=", 1)[1].strip():
                print(f"{CLAVE}: ya tiene valor. No se modificó.")
                return
            lineas[indice] = f"{CLAVE}={secrets.token_urlsafe(64)}"
            break
    if not existe:
        lineas.append(f"{CLAVE}={secrets.token_urlsafe(64)}")

    temporal = destino.with_suffix(destino.suffix + ".tmp")
    temporal.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.chmod(temporal, 0o640)
    os.replace(temporal, destino)
    print(f"{CLAVE}: generada y guardada en {destino}.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: generar_secretos.py <ruta-del-archivo-env>")
    main(sys.argv[1])
