# Pruebas locales de SEL

Todo corre en tu computadora. No hay despliegue público en esta etapa.

## Iniciar (dos ventanas de PowerShell)

Ventana 1, backend:

```powershell
cd <ruta-al-proyecto>\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Ventana 2, frontend:

```powershell
cd <ruta-al-proyecto>\frontend
npm run dev
```

## Detener

En cada ventana: `Ctrl + C`.

## Direcciones

- Sitio público: http://localhost:5173/
- Panel (ingreso): http://localhost:5173/ingresar
- Panel de productos (encargada): http://localhost:5173/admin
- Panel de recuperación: http://localhost:5173/recuperacion
- API (solo para diagnóstico): http://127.0.0.1:8000/api/publico/productos/

## Contraseñas iniciales

Las dos cuentas (`encargada@ejemplo.com` como encargada y `administracion@ejemplo.com` como recuperación) se crearon **sin contraseña**. El enlace de alta que imprimió `crear_usuario` vence en 15 minutos.

Para crear la contraseña:

1. Dejá abierta la **ventana 1** (backend).
2. Entrá a http://localhost:5173/ingresar y tocá **¿Olvidaste tu contraseña?**.
3. Escribí el correo de la cuenta y tocá **Recuperar contraseña**.
4. El correo (como no hay envío real, se imprime en la ventana 1) trae un enlace `http://localhost:5173/clave/...`. Copialo y pegalo en el navegador.
5. Completá el correo de la cuenta, tu nombre, tu apellido y la contraseña (mínimo 10 caracteres). El correo tiene que ser el mismo al que llegó el enlace. Ingresá de nuevo.

Si el enlace vence o ya se usó, repetí los pasos 2 y 3: siempre se puede pedir uno nuevo.

## Probar el envío real con Gmail

Hoy `EMAIL_BACKEND` está en consola (`backend\.env`), así que nada sale a internet. Para probar Gmail:

1. Abrí `backend\.env` y en `EMAIL_HOST_PASSWORD=` pegá la contraseña de aplicación **sin espacios**. No la compartas en el chat.
2. Cambiá `EMAIL_BACKEND` a `django.core.mail.backends.smtp.EmailBackend`.
3. Reiniciá la ventana 1 (`Ctrl + C` y volver a ejecutar `runserver`).
4. Prueba: pedí un enlace con "¿Olvidaste tu contraseña?" usando tu correo. Debe llegar a tu bandeja.

Para una prueba directa sin la web (reemplazá `<tu-correo>`):

```powershell
cd <ruta-al-proyecto>\backend
.\.venv\Scripts\python.exe manage.py shell -c "from django.core.mail import send_mail; send_mail('Prueba SEL', 'Correo de prueba.', None, ['<tu-correo>'])"
```

Para volver a consola, revertí el paso 2 y reiniciá.

## Qué probé (satisfactorio)

Automático (97 pruebas, `manage.py test accounts catalog`):
- Argon2id, límites de intentos compartidos, bloqueo que expira por ventana.
- Recuperación: respuesta igual exista o no la cuenta, enlace de un solo uso, vencimiento de 15 minutos, invitación vencida y pedido de un enlace nuevo, cierre de sesiones al cambiar la contraseña.
- Matriz de permisos entre encargada y recuperación, cuenta sin rol denegada, nada de contraseñas ajenas.
- Reenvío asistido: sólo a la encargada, con confirmación, ingreso reciente, límites y auditoría.
- Productos: estados borrador, pausado, publicado y papelera independientes; precios; fotos (validación, WebP, sin metadatos, borrado de la foto reemplazada).
- Exportación PDF: sólo publicados, sin archivos guardados, con límite.
- Catálogo público: sólo publicados, campos exactos, una consulta fija.
- Auditoría: purga a 30 días (29 y 31 días, y el límite exacto).

En el navegador (base temporal descartable):
- Sitio público: muestra sólo productos publicados.
- Ingreso de la encargada: entra a `/admin`; pestañas Todos, Publicados, Borradores, Pausados y Papelera.
- Exportar PDF desde el panel: descarga sin errores.
- Pestaña Borradores: muestra el borrador con la acción Publicar.
- Ingreso de recuperación: entra a `/recuperacion`, con el correo enmascarado.
- Envío del enlace con confirmación: el correo sale a la encargada, con remitente `SEL <administracion@ejemplo.com>`.
- La cuenta de recuperación, al escribir `/admin`, es redirigida a `/recuperacion`.
- Conexión TLS con `smtp.gmail.com:587` (sin credenciales ni envío).

## Pendiente

- **Envío real por Gmail**: falta que cargues la contraseña de aplicación y pruebes el paso de arriba.
- **Subir una foto desde el panel**: la validación está probada por API, pero no hice la prueba con el selector de archivos del navegador.
- **Descarga del PDF**: confirmé que se descarga, pero no abrí el archivo. Su contenido está probado por las pruebas automáticas.
- **Contraseñas iniciales**: las fijás vos, con el enlace de la sección de arriba.

## Flujo nuevo de accesos (activación, gestión y contraseña temporal)

- **Activación:** el enlace de la invitación lleva a `/clave/...`. La persona ve su correo (sólo lectura) y completa nombre, apellido, contraseña y confirmación. El enlace vence en 15 minutos y se usa una vez. Si venció, se pide otro desde "¿Olvidaste tu contraseña?" (o desde la gestión de accesos).
- **Gestión de accesos** (`/recuperacion`, ingresando como `administracion@ejemplo.com`): muestra cada encargada con correo completo, rol, estado, activación y último acceso. Sólo ofrece las acciones de su estado:
  - Cuenta pendiente: reenviar invitación.
  - Cuenta activada: enviar enlace de recuperación, establecer contraseña temporal y solicitar cambio obligatorio.
- **Contraseña temporal:** pide tu contraseña de administrador para confirmar. Vence en 24 horas. La encargada, al ingresar, debe cambiarla antes de usar el panel. Nunca se envía por correo.
- **Cambio de contraseña propio:** `/cambiar-clave`, con la contraseña actual.

Comandos útiles:

```powershell
cd <ruta-al-proyecto>\backend
.\.venv\Scripts\python.exe manage.py reenviar_invitacion encargada-demo@ejemplo.com
```

## Envío real por Gmail (estado)

- `EMAIL_BACKEND` ya está en SMTP en `backend\.env`.
- Falta que cargues `EMAIL_HOST_PASSWORD` (contraseña de aplicación, sin espacios). Sin ella Gmail responde "Authentication Required" y el correo no sale. La conexión con el servidor sí funciona.
- Cuando la cargues, reiniciá el backend y reenviá la invitación con el comando de arriba.
- `administracion@ejemplo.com` ya tiene contraseña: para probar la recepción real, usá "Enviar enlace de recuperación" desde la gestión de accesos.
