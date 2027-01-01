# Registro de cambios

## Sin publicar

### Etapa 0 — Estructura inicial
- Backend Django 5.2 LTS con configuración por entorno.
- Usuario de acceso por correo, login, logout y sesión por cookie.
- Comando `crear_usuario` (contraseña por consola, nunca como argumento).
- Frontend React + Vite + TypeScript con pantalla de ingreso y protección de rutas.
- Encabezados de seguridad y `no-store` en la API.
- Documentación inicial: README, arquitectura, seguridad y registro de decisiones.

### Diseño de acceso y portada
- Ingreso con panel de marca y formulario, según la referencia de diseño.
- Pantalla de recuperación de contraseña (visual; el envío queda pendiente del SMTP).
- Portada provisional con la foto de la pileta.
- Imágenes y logos convertidos a WebP (logo: de 676 KB a 14 KB).

**Verificado en esta PC:**
- `manage.py test accounts`: 9 pruebas, todas OK.
- `npm run build` y `npm run lint` del frontend: sin errores.
- Flujo real a través del proxy de desarrollo: CSRF, login incorrecto (401, mensaje genérico), login correcto (200), sesión (200), cabeceras de seguridad, logout (204), sesión cerrada (403), login sin token CSRF rechazado (403). Cuenta de prueba creada y eliminada.
- Pendiente: revisión visual en navegador real y pruebas de accesibilidad (Etapa 5).

## Etapa de seguridad, roles y despliegue

**Cambios:**
- Roles `encargada` y `recuperacion`, con denegación por defecto en el servidor. Cuentas sin rol no ingresan.
- Reenvío asistido de recuperación, sólo al correo de la encargada, con confirmación y sesión reciente.
- Argon2id explícito (`config/hashers.py`). Enlace de recuperación de 15 minutos (`PASSWORD_RESET_TIMEOUT=900`).
- Límites de intentos en la base, compartidos entre workers (reemplaza la caché local y el throttling de DRF).
- Auditoría de accesos, recuperaciones, cambios y exportaciones. Purga a 30 días cada hora (`mantenimiento_sel`).
- PDF del catálogo en memoria, sólo productos publicados. Sin archivos persistentes.
- Fotos: se borra la reemplazada sólo si nadie la usa; la foto se procesa antes de la transacción.
- Configuración de despliegue: Gunicorn, systemd (servicio y timer), Caddy. Sin Docker.
- Datos específicos de SEL en `config/marca.py`.

**Verificado en esta PC (Windows, no Linux):**
- Pruebas automáticas: 79 OK (`manage.py test accounts catalog`).
- `manage.py check --deploy` con configuración de producción: sin errores (sólo aviso de HSTS preload, decisión pendiente).
- `npm run build` y `npm run lint`: sin errores.
- Argon2id en esta PC: hash 72 ms, verificación 66 ms, 64 MiB por operación.
- Arnés de rendimiento ejecutado una vez con `runserver` (no Gunicorn) y 30 productos ficticios: `tools/rendimiento/resultados/windows-preliminar.json`. No es una medición de producción.

**Pendiente:**
- Mediciones reales en Linux con Gunicorn (1 y 2 workers): requieren un entorno Linux.
- Verificación visual en navegador de la pantalla de recuperación y del enrutado por rol.
- Despliegue en el VPS: no realizado.

### Desarrollo funcional y pruebas (arquitectura sin cambios)
- Exportación del catálogo en PDF desde el panel: elegir publicados o todos, con o sin portada. Sólo productos publicados.
- Pruebas de campos públicos exactos y de cantidad fija de consultas (`catalog/tests_consultas.py`). Total: 84 pruebas OK.
- Arnés de rendimiento con escenario mixto (catálogo público y administración a la vez). Resultados preliminares en Windows con `runserver`, no Gunicorn: `tools/rendimiento/resultados/windows-preliminar-2-mixto.json`.
- Documentación de reutilización para otros clientes y evaluación multi-tenant (`docs/ARQUITECTURA.md`).
- Pendiente: mediciones en Linux con Gunicorn de 1 y 2 workers; verificación en navegador del PDF y de la pantalla de recuperación.

### Flujo de accesos con correo real (local)
- Activación de cuentas con enlace de 15 minutos: correo de solo lectura, nombre, apellido, contraseña y confirmación.
- Gestión de accesos: datos completos, estado, activación, último acceso y sólo las acciones que corresponden.
- Contraseña temporal con confirmación por contraseña de administrador, vencimiento de 24 horas y cambio obligatorio al ingresar.
- Correos HTML con la identidad de SEL (logo embebido, azul marino, blanco y turquesa), sin contraseñas.
- Encargada definitiva (`encargada@ejemplo.com`) dejada inactiva. Encargada demo `encargada-demo@ejemplo.com` creada.
- Pendiente: cargar `EMAIL_HOST_PASSWORD` y probar la recepción real en Gmail.
