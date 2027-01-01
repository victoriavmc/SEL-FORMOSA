"""Gunicorn para SEL. Se lee desde el servicio systemd o desde el contenedor.

SEL_GUNICORN_BIND: "127.0.0.1:8000" (instalación directa) o "unix:/run/sel/gunicorn.sock"
(contenedores: solo Caddy llega al socket, por permisos de grupo).
SEL_WORKERS controla la cantidad de procesos. Con SQLite y un solo operador,
un worker alcanza; más workers no mejoran la escritura, solo suman RAM.
"""

import os

_bind = os.environ.get("SEL_GUNICORN_BIND", "127.0.0.1:8000")
bind = _bind
workers = int(os.environ.get("SEL_WORKERS", "1"))
worker_class = "sync"
timeout = 30
graceful_timeout = 20
# Reinicia cada worker tras N peticiones: evita que la memoria crezca con el tiempo.
max_requests = 500
max_requests_jitter = 50
if _bind.startswith("unix:"):
    # Socket 0660 (dueño sel, grupo sel): solo procesos del grupo sel pueden conectarse.
    # Sin IP de origen, confiar en X-Forwarded-Proto es aceptable porque el acceso ya está restringido.
    umask = 0o007
    forwarded_allow_ips = "*"
else:
    # Confía en X-Forwarded-Proto solo de Caddy en la misma máquina.
    forwarded_allow_ips = "127.0.0.1"
accesslog = "-"
errorlog = "-"
loglevel = "info"
