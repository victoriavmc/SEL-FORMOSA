"""Gunicorn para SEL. Se lee desde el servicio systemd (ver sel-api.service).

SEL_WORKERS controla la cantidad de procesos. Con SQLite y un solo operador,
dos workers alcanzan: más workers no mejoran la escritura, solo suman RAM.
"""

import os

bind = "127.0.0.1:8000"  # Solo escucha localmente: el acceso público pasa por Caddy.
workers = int(os.environ.get("SEL_WORKERS", "2"))
worker_class = "sync"
timeout = 30
graceful_timeout = 20
# Reinicia cada worker tras N peticiones: evita que la memoria crezca con el tiempo.
max_requests = 500
max_requests_jitter = 50
# Confía en X-Forwarded-Proto solo de Caddy en la misma máquina.
forwarded_allow_ips = "127.0.0.1"
accesslog = "-"
errorlog = "-"
loglevel = "info"
