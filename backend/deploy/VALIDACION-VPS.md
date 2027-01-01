# Validación en el VPS (antes de abrir el sitio)

Cada paso indica dónde se hace: **[PC]** desde una computadora local, o **[VPS]** requiere acceso al servidor. No dar el sitio por listo hasta completar la sección final.

## 1. Antes de subir [PC]

- [ ] `manage.py test accounts catalog` sin fallas.
- [ ] `npm run build` y `npm run lint` sin errores en `frontend/`.
- [ ] `git status` no muestra `.env`, base SQLite, `media/`, `.venv` ni archivos comprimidos.
- [ ] `check --deploy` con valores de producción de prueba (sin guardarlos): sólo los avisos aceptados, W005 (HSTS sin subdominios) y W021 (preload no activado).

## 2. Servidor [VPS]

- [ ] Usuario `sel` sin shell de login; carpetas y permisos según `deploy/README.md`.
- [ ] `/etc/sel/sel.env` con dueño `root:sel` y permisos `640`.
- [ ] `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY` generada en el servidor (`deploy/generar_secretos.py`), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` y `SEL_FRONTEND_URL` con el dominio real en `https://`, `SEL_PROXY_CONFIABLE=True`, `SEL_HSTS_SEGUNDOS=300`.
- [ ] `manage.py check --deploy` con el entorno real: sin errores.
- [ ] `caddy validate --config /etc/caddy/Caddyfile` sin errores.
- [ ] Certificado HTTPS emitido por Caddy.

## 3. Cabeceras y caché [VPS]

- [ ] `curl -sI https://<dominio>/` muestra `Strict-Transport-Security`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` y `X-Content-Type-Options: nosniff`.
- [ ] `curl -sI https://<dominio>/api/auth/me/` muestra `Cache-Control: no-store`.
- [ ] `curl -sI https://<dominio>/clave/x/y` muestra `Cache-Control: no-store`.
- [ ] HTTP redirige a HTTPS.

## 4. Cookies y sesión [VPS]

- [ ] La cookie `sel_sesion` llega con `HttpOnly`, `Secure` y `SameSite=Lax`.
- [ ] La cookie `csrftoken` llega con `Secure` y `SameSite=Lax`.
- [ ] Cerrar sesión invalida la cookie: `GET /api/auth/me/` responde 401 o 403 después.

## 5. Tokens y logs [VPS, con una cuenta de prueba]

- [ ] El enlace de activación funciona una vez; la segunda vez responde "no es válido o ya venció".
- [ ] Después de validar el enlace, el token desaparece de la barra de direcciones.
- [ ] `GET` y `HEAD` sobre `/api/auth/clave/confirmar/` no consumen el enlace.
- [ ] Después de un flujo completo, el token no aparece en los registros: `journalctl -u sel-api.service --since "10 min ago" | grep -c <token>` debe dar 0, y lo mismo para el log de Caddy.

## 6. Correo real [VPS]

- [ ] `EMAIL_HOST_PASSWORD` cargada en `/etc/sel/sel.env`, sin mostrarla.
- [ ] Un correo de prueba llega a la bandeja.
- [ ] Si el proveedor falla, el visitante recibe la respuesta genérica y el error queda sólo en `journalctl`.

## 7. Enumeración y límites [VPS]

- [ ] Login con correo inexistente y con correo real pero clave mala responden igual.
- [ ] Recuperar con correo inexistente y con correo real responden igual.
- [ ] Tras 5 intentos fallidos con un correo, el sexto responde 429, también con la clave correcta.

## 8. Operación y HSTS

- [ ] La purga de auditoría corre cada hora (`systemctl list-timers sel-mantenimiento.timer`).
- [ ] No hay copias de seguridad (decisión D-06). Riesgo aceptado.
- [ ] HSTS: dejar 300 segundos al menos 2 semanas; luego subir a `SEL_HSTS_SEGUNDOS=31536000`. Preload no se activa.
