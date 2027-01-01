# Registro de decisiones

Estado de cada decisión del proyecto.

## Aprobadas por SEL

| # | Tema | Decisión |
|---|---|---|
| D-01 | Porcentaje en portada | Sin porcentaje general. Se muestra "Descuento en efectivo" y el ahorro en pesos por producto. El 25 % queda interno del panel. |
| D-02 | Envíos, despacho y presupuesto | Se incluyen "Envíos con descuento", "Despacho en 24 h" y "Pedir presupuesto" en el sitio público. *Pendiente de textos definitivos.* |
| D-03 | Plataforma | VPS con Ubuntu LTS. Primero se desarrolla y prueba en esta PC; el despliegue es posterior. |
| D-04 | Correo de SEL | `administracion@ejemplo.com` como correo de SEL para recuperación de contraseña. La configuración SMTP queda en variables de entorno, nunca en el repositorio. |
| D-05 | Cuentas | *Reemplazada por D-13.* Antes: una cuenta de superusuario y una operadora. |
| D-06 | Copias de seguridad | **No se implementan** por decisión de SEL. Riesgo aceptado: sin copias, una falla del servidor puede perder datos. Revisar antes de producción. |
| D-07 | Eliminación | Borrado lógico con papelera de 30 días. *Pendiente de confirmar en la Etapa 2.* |
| D-08 | Sesión | Vence tras 8 horas de inactividad. "Recordarme" fuera del alcance inicial. |
| D-09 | Precios | Se guardan pesos enteros. La sugerencia se calcula con centavos y se muestra redondeada. |
| D-10 | Imágenes | JPG, PNG o WebP de hasta 5 MB, convertidas a WebP. *Pendiente de confirmar.* |
| D-11 | Arquitectura | Backend y frontend separados. Ver [ARQUITECTURA.md](ARQUITECTURA.md). |
| D-12 | Servidor | Caddy (HTTPS y archivos), Django + DRF, SQLite en WAL, Gunicorn con systemd. Sin Docker, Redis ni Celery. Aprobado por SEL. |
| D-13 | Roles | Dos cuentas privadas con permisos mínimos: `encargada` (productos) y `recuperacion` (gestión de accesos: invitaciones, enlaces, contraseña temporal y su propio código). Sin rol, denegado. Se crean con `crear_usuario --rol`. Reemplazada en parte por D-22. |
| D-14 | Contraseñas | Argon2id explícito (`config/hashers.py`). Enlaces de recuperación de un solo uso que vencen a los 15 minutos. |
| D-15 | Límites de intentos | Contadores en la base (`accounts/limites.py`), compartidos entre workers. Ventanas de tiempo, sin bloqueos permanentes. |
| D-16 | Auditoría | 30 días en UTC, purga cada hora con timer de systemd (`mantenimiento_sel`). Registra accesos, recuperaciones, cambios y exportaciones, sin datos sensibles. |
| D-17 | PDF | Generado en memoria bajo demanda con reportlab. Sólo productos publicados. Nada se guarda en el servidor. |
| D-18 | Fotos | Se borra la foto reemplazada sólo si ningún producto la usa. La foto se procesa antes de abrir la transacción. |
| D-19 | Estados | Borrador y Pausado son independientes. Sólo lo publicado se ve en el sitio y en el PDF. El botón de borradores se quitó del panel; el estado sigue en la base. |
| D-20 | Alta y papelera | Un producto nuevo se publica al guardar. Eliminar lo manda a la papelera; Restaurar lo devuelve en pausa; Borrar para siempre lo quita de la base. |
| D-21 | Orden del carrusel | Primero las ofertas; dentro de cada grupo, el número de orden y luego el nombre. El control de orden en el panel se quitó; el número queda en la base. |
| D-22 | Roles en el panel | `encargada` administra productos, precios, fotos, ofertas, publicación, PDF y pide ayuda a la administración. `recuperacion` administra accesos y no ve productos. |
| D-23 | Activación de cuentas | Cuenta nueva: correo de bienvenida con enlace de 15 minutos. La persona ve su correo (sólo lectura) y completa nombre, apellido y contraseña. Si restablece, sólo contraseña. |
| D-24 | Contraseña temporal | Vence en 24 horas. Para confirmarla, el administrador vuelve a ingresar su contraseña. La persona debe cambiarla antes de usar el panel. Nunca viaja por correo. |
| D-25 | Código para la administración | Si la administradora olvida su contraseña, recibe un código de 6 dígitos en su correo (15 minutos, 3 intentos) en lugar de un enlace. La encargada sigue con enlace. |
| D-26 | Contacto a la administración | Sólo la encargada puede enviar un correo a la administración (3 por hora) o avisar por WhatsApp, con confirmación previa. |
| D-27 | PDF | Cabecera y pie de SEL en cada hoja, con eslogan y número de WhatsApp. Las fotos con transparencia se componen sobre fondo blanco. |
| D-28 | Correo real | Gmail SMTP con `administracion@ejemplo.com`. La contraseña de aplicación va sólo en `EMAIL_HOST_PASSWORD` (`.env` local o servidor). Correos HTML con logo blanco sobre encabezado azul marino. |
| D-29 | Cuentas de prueba | Administración: `administracion@ejemplo.com`. Encargada demo: `encargada-demo@ejemplo.com`. Encargada definitiva `encargada@ejemplo.com`: inactiva y sin envíos por ahora. |
| D-30 | HSTS | Sin `includeSubDomains`, para no bloquear otros servicios del dominio. |

## Abiertas (requieren decisión de SEL)

| # | Tema | Situación |
|---|---|---|
| A-01 | Estado "Borrador" | **Resuelto (D-19).** Borrador y Pausado son estados independientes. El botón de borradores se quitó de la interfaz; el estado sigue en la base. |
| A-02 | Dominio | No se indicó dominio. Necesario para HTTPS y SEO antes del despliegue. |
| A-03 | Servicios de aire acondicionado | El tema general y el PDF los incluyen; ninguna imagen los muestra. Confirmar lista de servicios. |
| A-04 | Teléfono de WhatsApp | **Resuelto:** SEL confirmó 0000 000000. Se usa en formato `5490000000000` (ver `frontend/src/config/contacto.ts`). |
| A-05 | Edición de precios | El docx tiene dos comportamientos distintos. Recomendación aprobada: solo cambia el campo editado. Confirmar. |
| A-06 | Fuente de envío de correo | **Resuelto (D-28).** Remitente `administracion@ejemplo.com` por Gmail SMTP. Falta confirmar la recepción en la bandeja real (ver `docs/PRUEBAS-LOCALES.md`). |
