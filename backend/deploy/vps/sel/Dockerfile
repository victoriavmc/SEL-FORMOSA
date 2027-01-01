# Imagen de la API de SEL. Contexto de construcción: carpeta backend/.
# Versión de Python: la de desarrollo (3.14). Fijar el digest tras la primera construcción.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# UID y GID fijos: deben coincidir con el usuario "sel" del host (10010), para que los permisos
# de /var/lib/sel y /run/sel funcionen igual dentro y fuera del contenedor.
RUN groupadd --system --gid 10010 sel \
 && useradd --system --uid 10010 --gid sel --home-dir /nonexistent --shell /usr/sbin/nologin sel

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . ./

USER 10010:10010

CMD ["gunicorn", "-c", "deploy/gunicorn.conf.py", "config.wsgi:application"]
