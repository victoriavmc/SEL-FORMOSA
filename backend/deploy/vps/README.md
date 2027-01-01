# Despliegue de SEL en el VPS compartido (contenedores)

**Estado: preparado, no ejecutado en el VPS.** Ningún comando de esta guía se corrió todavía en el servidor.
Esta variante reemplaza a la instalación directa de `backend/deploy/README.md` (sin Docker) para el VPS `ChispaBox`.

## Arquitectura

```
Internet ─► proxy-caddy (compartido, proyecto "proxy")
              ├─ chispabox.io        ─► chispabox-web / chispabox-sugerencias   (red edge)
              └─ sel.chispabox.io    ─► socket /run/sel/gunicorn.sock ─► sel-web (red sel-net)
                                       │ fotos (solo lectura)  /var/lib/sel/media
                                       └ frontend (solo lectura) /srv/sel/frontend/dist
```

Cada cliente tiene:

| Elemento | SEL |
|---|---|
| Código | `/srv/sel` (clonado desde GitHub, dueño root) |
| Configuración y secretos | `/etc/sel/sel.env` (`root:sel`, `640`) |
| Base de datos y fotos | `/var/lib/sel/sel.sqlite3`, `/var/lib/sel/media/` (dueño `sel`) |
| Socket de aplicación | `/run/sel/gunicorn.sock` (grupo `sel`, `0660`) |
| Usuario Linux | `sel` con UID y GID **10010**, sin login |
| Red de contenedores | `sel-net` (aislada de `edge` y de otros clientes) |
| Límites | 0.50 CPU y 384 MiB para `sel-web`; 1 worker de Gunicorn |

## Por qué un socket y no un puerto

Gunicorn no escucha en ningún puerto TCP. Caddy lo alcanza por el socket, que solo pueden abrir procesos del grupo `sel`. Para eso, `proxy-caddy` recibe `group_add: ["10010"]`. No se agregan capacidades ni se abren puertos.

Las fotos tienen el mismo criterio: Caddy las lee por pertenencia al grupo `sel`, y no hace falta hacerlas públicas en el sistema de archivos. La base SQLite no se monta en ningún contenedor del proxy.

## Ajustes al proxy compartido (`/opt/proxy`)

Se aplican **una sola vez** y requieren recrear `proxy-caddy`. Eso corta `chispabox.io` unos segundos, lo que fue aceptado.

1. **Respaldo** (sin copiar `.env`):

   ```bash
   R=/opt/proxy/respaldos/$(date +%Y%m%d-%H%M); sudo mkdir -p "$R"; sudo cp -a /opt/proxy/compose.yaml /opt/proxy/Caddyfile "$R"/
   ```

2. **`/opt/proxy/.env`**: agregar `SEL_DOMAIN=sel.chispabox.io`.

3. **`/opt/proxy/compose.yaml`**, en el servicio `caddy`, agregar:

   ```yaml
       group_add:
         - "10010"                        # grupo sel: socket y fotos
       volumes:
         - ./Caddyfile:/etc/caddy/Caddyfile:ro
         - caddy_data:/data
         - caddy_config:/config
         - /run/sel:/run/sel
         - /var/lib/sel/media:/srv/sel-media:ro
         - /srv/sel/frontend/dist:/srv/sel-web:ro
   ```

   Dejar `deploy.resources.limits.memory` en `128M` (se mide antes de cambiarlo).

4. **`/opt/proxy/Caddyfile`**: agregar al final el contenido de `backend/deploy/vps/proxy/sel.caddy`. No tocar los bloques existentes.

5. **Validar antes de recrear** (el `validate` no necesita los volúmenes nuevos):

   ```bash
   sudo docker compose -f /opt/proxy/compose.yaml exec caddy caddy validate --config /etc/caddy/Caddyfile
   ```

## Secuencia de despliegue

Todos los comandos se ejecutan en el VPS como `opsadmin` (con `sudo`), salvo que se indique otra cosa.

**1. Usuario, grupo y carpetas** (UID/GID fijos, sin login):

```bash
sudo groupadd --system --gid 10010 sel
sudo useradd --system --uid 10010 --gid 10010 --home-dir /srv/sel --shell /usr/sbin/nologin sel
sudo mkdir -p /srv/sel /var/lib/sel/media /etc/sel
sudo chown sel:sel /var/lib/sel /var/lib/sel/media
sudo chmod 750 /var/lib/sel
sudo chmod 2770 /var/lib/sel/media
sudo chown root:sel /etc/sel && sudo chmod 750 /etc/sel
```

`/run` es tmpfs: el directorio del socket se recrea al arrancar con esta regla:

```bash
echo 'd /run/sel 2770 sel sel -' | sudo tee /etc/tmpfiles.d/sel.conf
sudo systemd-tmpfiles --create /etc/tmpfiles.d/sel.conf
```

**2. Código** (rama y commit registrados, nunca `main` sin revisar):

```bash
sudo git clone https://github.com/victoriavmc/SEL-FORMOSA.git /srv/sel
cd /srv/sel && sudo git checkout master && sudo git rev-parse --short HEAD
```

**3. Configuración** (vos escribís los valores, no se pegan en el chat):

```bash
sudo nano /etc/sel/sel.env
sudo chown root:sel /etc/sel/sel.env && sudo chmod 640 /etc/sel/sel.env
```

Claves necesarias (además de las de `backend/.env.example`):

```
DJANGO_DEBUG=False
SEL_MODO_DEMO=False
DJANGO_SECRET_KEY=<python3 -c "import secrets; print(secrets.token_urlsafe(64))">
DJANGO_ALLOWED_HOSTS=sel.chispabox.io
DJANGO_CSRF_TRUSTED_ORIGINS=https://sel.chispabox.io
SEL_FRONTEND_URL=https://sel.chispabox.io
SEL_PROXY_CONFIABLE=True
SEL_WORKERS=1
SEL_GUNICORN_BIND=unix:/run/sel/gunicorn.sock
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

**Migración de dominio (`selformosa.com`)**: cambiar `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` y `SEL_FRONTEND_URL` en `sel.env`, y `SEL_DOMAIN` en `.env` del proxy. Los enlaces de recuperación por correo usan `SEL_FRONTEND_URL`: los correos ya enviados seguirán apuntando al dominio anterior, por eso la redirección permanente desde `sel.chispabox.io` debe quedar activa.

**4. Frontend** (compilado en un contenedor efímero, sin instalar Node en el host). Las variables de contacto van en `/srv/sel/frontend/.env.local`, que no se versiona:

```bash
sudo docker run --rm -v /srv/sel/frontend:/app -w /app node:22-alpine sh -c "npm ci && npm run build"
```

**5. Imagen y base de datos**:

```bash
cd /srv/sel/backend/deploy/vps/sel
echo 'SEL_VERSION=1.0.0' | sudo tee .env
sudo docker compose -f compose.yaml build sel-web
sudo docker compose -f compose.yaml --profile tasks run --rm sel-manage python manage.py migrate
sudo docker compose -f compose.yaml --profile tasks run --rm sel-manage python manage.py check --deploy
```

Las cuentas reales se crean con `crear_usuario`, como en la guía directa.

**6. Gunicorn primero** (antes de tocar el proxy):

```bash
sudo docker compose -f compose.yaml up -d sel-web
ls -l /run/sel
```

El socket debe aparecer como `srw-rw----` con dueño `sel` y grupo `sel`. Si aparece con otros permisos, no continuar.

**7. Proxy**: aplicar los ajustes de la sección anterior y recrear solo el proxy:

```bash
sudo docker compose -f /opt/proxy/compose.yaml up -d
```

**8. Timer de mantenimiento**:

```bash
sudo cp /srv/sel/backend/deploy/vps/sel-mantenimiento.service /srv/sel/backend/deploy/vps/sel-mantenimiento.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sel-mantenimiento.timer
```

## Validaciones

Antes de cada paso se corre el chequeo y se mira el resultado:

| Qué | Comando | Resultado esperado |
|---|---|---|
| Sintaxis de Caddy | `sudo docker compose -f /opt/proxy/compose.yaml exec caddy caddy validate --config /etc/caddy/Caddyfile` | `Valid configuration` |
| Socket visible para Caddy | `sudo docker exec proxy-caddy ls -l /run/sel` | socket con grupo `sel` |
| Fotos legibles | `sudo docker exec proxy-caddy ls /srv/sel-media` | lista de archivos, sin error |
| Frontend legible | `sudo docker exec proxy-caddy ls /srv/sel-web` | `index.html` |
| SQLite no visible para Caddy | `sudo docker exec proxy-caddy ls /var/lib/sel` | debe dar error: la base no está montada |
| Django | `check --deploy` (sección 5) | sin errores críticos |
| Correo (SMTP desde la red aislada) | `sudo docker compose -f compose.yaml --profile tasks run --rm sel-manage python -c "import socket; socket.create_connection(('smtp.gmail.com', 587), 10); print('ok')"` | `ok` |
| HTTPS de SEL | `curl -sI https://sel.chispabox.io` | `200` o redirección, certificado válido |
| ChispaBox | `curl -sI https://chispabox.io` | `200`, sin cambios |
| Mantenimiento | `systemctl list-timers sel-mantenimiento.timer` y `journalctl -u sel-mantenimiento.service -n 20` | última ejecución sin errores |
| Consumo | `sudo docker stats --no-stream` | `sel-web` dentro de 384 MiB |

`sel.chispabox.io` requiere antes el registro DNS **A** en HPanel apuntando a `187.53.116.244`. Sin ese registro Caddy no obtiene el certificado y el bloque de SEL no responde, pero los de ChispaBox siguen funcionando.

## Actualizar una versión (sin reiniciar otros clientes)

```bash
cd /srv/sel && sudo git fetch && sudo git checkout <tag-o-commit>
cd backend/deploy/vps/sel
sudo docker compose -f compose.yaml build sel-web
sudo docker compose -f compose.yaml --profile tasks run --rm sel-manage python manage.py migrate
sudo docker compose -f compose.yaml up -d sel-web
```

Para volver atrás: cambiar `SEL_VERSION` en `.env` a la versión anterior (las imágenes se guardan con su etiqueta) y ejecutar `up -d sel-web`. Las migraciones deben ser compatibles hacia atrás; si no lo son, restaurar `/var/lib/sel/sel.sqlite3` desde un respaldo previo a la migración.

Antes de migraciones destructivas hay que hacer una copia manual de `/var/lib/sel/sel.sqlite3` (decisión D-06: la aplicación no incluye respaldos).

## Agregar un cliente nuevo

Se repite el patrón de SEL, con nombres propios:

- Usuario Linux nuevo con UID/GID consecutivos (10011, 10012, …).
- `/srv/<cliente>`, `/var/lib/<cliente>`, `/etc/<cliente>/<cliente>.env`, `/run/<cliente>`.
- Proyecto Compose propio con red `<cliente>-net`, sin unirse a `edge` ni a `sel-net`.
- Bloque nuevo en el Caddyfile, con su dominio en una variable.
- Al sumar el grupo del cliente a `proxy-caddy` (`group_add`) hay que recrear el proxy una vez. Eso corta los sitios unos segundos: se avisa antes.

Cada cliente se actualiza, reinicia y respalda por separado, con su propio `docker compose`.

## Pendientes antes de producción

- Medir consumo real de `sel-web` con 1 y 2 workers (Etapa 5).
- Confirmar que el socket con grupo `sel` funciona con `caddy` en el contenedor; si no, cambiar el modo del socket, no abrirlo a todos.
- Fijar el digest de `python:3.14-slim` y `caddy:2.11.9-alpine` tras la primera construcción.
- Actualizar `backend/deploy/README.md` (instalación directa) para que no contradiga esta guía.
