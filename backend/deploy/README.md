# Despliegue de SEL (Ubuntu en VPS)

Probado sólo en la PC de desarrollo. Las mediciones en Linux están pendientes. Los comandos de esta guía **no se ejecutaron todavía en el VPS**.

Todo corre sin Docker: Caddy (HTTPS y archivos), Gunicorn como servicio de systemd y SQLite en WAL.

## 1. Usuario y carpetas

```bash
sudo useradd --system --home /srv/sel --shell /usr/sbin/nologin sel
sudo mkdir -p /srv/sel /var/lib/sel/media /etc/sel
sudo chown -R sel:sel /var/lib/sel
```

La base (`/var/lib/sel/sel.sqlite3`) y las fotos (`/var/lib/sel/media`) viven fuera del código: una actualización no las toca.

## 2. Código y dependencias

```bash
sudo git clone <repositorio> /srv/sel
cd /srv/sel/backend
sudo -u sel python3 -m venv .venv
sudo -u sel .venv/bin/pip install -r requirements.txt
```

Frontend: compilar (`npm ci && npm run build` dentro de `frontend/`) y copiar `frontend/dist` a `/srv/sel/frontend/dist`.

## 3. Variables (solo en el servidor)

Crear `/etc/sel/sel.env`. Nunca se versiona ni se pega en el chat.

```bash
sudo nano /etc/sel/sel.env
sudo chown root:sel /etc/sel/sel.env && sudo chmod 640 /etc/sel/sel.env
```

Contenido (completar los valores marcados, ver `backend/.env.example`):

```
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<generar con: python3 -c "import secrets; print(secrets.token_urlsafe(64))">
DJANGO_ALLOWED_HOSTS=<dominio>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<dominio>
SEL_FRONTEND_URL=https://<dominio>
SEL_PROXY_CONFIABLE=True
SQLITE_PATH=/var/lib/sel/sel.sqlite3
MEDIA_ROOT=/var/lib/sel/media
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<cuenta que envía>
EMAIL_HOST_PASSWORD=<contraseña de aplicación>
EMAIL_REMITENTE=SEL <cuenta que envía>
```

Para comprobar que el servidor arranca sin mostrar valores: `manage.py check --deploy` con el entorno cargado (comando de la sección 4).

Para ejecutar comandos de Django con ese entorno:

```bash
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py <comando>'
```

## 4. Base, cuentas y comprobación

```bash
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py migrate'
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py check --deploy'
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py crear_usuario <correo-encargada> --rol encargada'
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py crear_usuario <correo-recuperacion> --rol recuperacion'
```

Cada cuenta recibe un correo para crear su propia contraseña. El comando no pide ni muestra contraseñas. Si una cuenta ya existe, el comando no cambia su rol: hay que hacerlo a mano con el equipo técnico.

## 5. Servicios

```bash
sudo cp /srv/sel/backend/deploy/sel-api.service /srv/sel/backend/deploy/sel-mantenimiento.service /srv/sel/backend/deploy/sel-mantenimiento.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sel-api.service sel-mantenimiento.timer
```

Caddy (ver `deploy/Caddyfile`, reemplazar el dominio):

```bash
sudo cp /srv/sel/backend/deploy/Caddyfile /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

Cantidad de procesos de Gunicorn: variable `SEL_WORKERS` en `sel.env` (por defecto 2).

## 6. Comprobaciones

```bash
systemctl status sel-api.service
systemctl list-timers sel-mantenimiento.timer        # próxima y última ejecución
journalctl -u sel-mantenimiento.service -n 5         # salida de la última purga
```

## 7. Actualizar

```bash
cd /srv/sel && sudo -u sel git pull
sudo -u sel backend/.venv/bin/pip install -r backend/requirements.txt
sudo -u sel bash -c 'set -a; . /etc/sel/sel.env; set +a; cd /srv/sel/backend && .venv/bin/python manage.py migrate'
sudo systemctl restart sel-api.service
```

## Lo que no hace esta configuración

- No hay copias de seguridad automáticas (decisión D-06). Un disco dañado o un borrado accidental pueden perder datos.
- Los snapshots del proveedor no los controla esta aplicación.

## Permisos en el servidor (Linux)

| Ruta | Dueño | Permisos | Motivo |
|---|---|---|---|
| `/etc/sel/sel.env` | `root:sel` | `640` | Secretos: sólo root escribe y sólo el servicio lee |
| `/var/lib/sel/` | `sel:sel` | `750` | Base y fotos: sólo el servicio |
| `/srv/sel/backend/` | `root:root` | `755` (código), `.venv` sin escritura para `sel` | El servicio ejecuta código que no puede modificar |
| `/srv/sel/frontend/dist/` | `root:root` | `755` | Archivos públicos, de sólo lectura |

Comprobación: `stat -c '%U:%G %a %n' /etc/sel/sel.env /var/lib/sel`.

El archivo `.env` nunca va en el repositorio, en archivos comprimidos ni en carpetas servidas por Caddy.
