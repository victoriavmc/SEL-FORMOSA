# SEL — Catálogo web con panel de administración

[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/victoriavmc/SEL-FORMOSA)
[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/victoriavmc/sel-formosa?utm_source=readme&utm_medium=badge)

Aplicación web para un comercio de servicios y productos: catálogo público con consulta por WhatsApp, panel privado para cargar y publicar productos, exportación de catálogo a PDF y gestión de accesos con roles.

Es un proyecto real, desarrollado para un cliente. Los datos de contacto (teléfonos y correos) no están en el código: se configuran con variables de entorno.

## Qué incluye

- **Sitio público:** productos publicados, servicios y consulta por WhatsApp. Sin registro de visitantes, sin carrito ni pagos.
- **Panel de la encargada:** alta y edición de productos, precios con sugerencia, fotos validadas y convertidas a WebP, publicación, papelera, orden de ofertas y exportación a PDF.
- **Panel de administración de accesos:** activación de cuentas, enlaces de recuperación, contraseñas temporales y un código por correo para la propia cuenta.
- **Seguridad:** Argon2id, límites de intentos compartidos entre procesos, tokens de un solo uso con vencimiento, roles con denegación por defecto y auditoría sin datos sensibles.

## Stack

- **Backend:** Python, Django 5.2 LTS, Django REST Framework, SQLite en modo WAL, Pillow, reportlab.
- **Frontend:** React, TypeScript, Vite. Estilos propios sin framework.
- **Producción prevista:** Caddy como proxy, Gunicorn con systemd, sin Docker. Ver `backend/deploy/`.

## Instalación desde cero

Requisitos: Python 3.12 o superior y Node.js 22 o superior.

### 1. Configuración

Copiá los archivos de ejemplo y completá lo necesario. Los valores de ejemplo funcionan para probar.

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

En `backend/.env` definí `DJANGO_SECRET_KEY`. Podés generarla con:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # en Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py crear_usuario encargada@ejemplo.com --rol encargada
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

El comando `crear_usuario` no pide contraseña: imprime en la consola un enlace para que la persona la cree (el correo sale por consola en desarrollo).

### 3. Frontend

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abrí <http://localhost:5173/ingresar>.

## Configuración

| Variable                                                                 | Dónde                 | Para qué                                                   |
| ------------------------------------------------------------------------ | --------------------- | ---------------------------------------------------------- |
| `DJANGO_SECRET_KEY`                                                      | `backend/.env`        | Firma de sesiones y tokens. Obligatoria                    |
| `DJANGO_DEBUG`                                                           | `backend/.env`        | `True` sólo en desarrollo                                  |
| `DJANGO_ALLOWED_HOSTS`                                                   | `backend/.env`        | Dominios permitidos en producción                          |
| `SEL_FRONTEND_URL`                                                       | `backend/.env`        | Dirección pública para los enlaces de correo               |
| `SEL_WHATSAPP_NUMERO` / `SEL_WHATSAPP_MOSTRAR`                           | `backend/.env`        | WhatsApp y teléfono en los PDF                             |
| `EMAIL_*`                                                                | `backend/.env`        | Correo SMTP. Sin configurar, los correos salen por consola |
| `VITE_WHATSAPP_NUMERO` / `VITE_TELEFONO_MOSTRAR` / `VITE_WHATSAPP_ADMIN` | `frontend/.env.local` | Contacto que muestra el sitio                              |

Si una variable de contacto falta, se usa un valor de ejemplo que no corresponde a ningún negocio.

## Imágenes

Las imágenes del sitio están en `frontend/public/img/`. Las fotos de productos que se cargan desde el panel se guardan en `backend/media/` y no se versionan.

## Modo demostración

Para ver el sistema funcionando sin cargar datos a mano, hay un modo demostración con productos de ejemplo y dos cuentas de prueba. Los datos están en `backend/demo/datos_demo.json`.

Cuentas de prueba (sólo para demostración, no existen en producción):

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador (recuperación y accesos) | `admin@slp.com` | `ModeloPrueba2112` |
| Encargado (productos) | `encargado@slp.com` | `ModeloPrueba2112` |

Para cargarlos en tu computadora, con la base de desarrollo:

```bash
cd backend
# En backend/.env: SEL_MODO_DEMO=True y DJANGO_DEBUG=True
.venv/bin/python manage.py cargar_demo
```

El comando se niega a correr si `DJANGO_DEBUG` está apagado o si `SEL_MODO_DEMO` no está activo. En modo demostración no sale ningún correo real: los correos se imprimen en la consola. Es idempotente: si lo ejecutás de nuevo, no duplica cuentas ni productos.

Los seis productos de ejemplo incluyen dos en oferta. Las fotos están en `backend/demo/fotos/`.

## Pruebas

```bash
cd backend
.venv/bin/python manage.py test accounts catalog

cd ../frontend
npm run build
npm run lint
```

## Documentación

- [Decisiones](docs/DECISIONES.md)
- [Arquitectura](docs/ARQUITECTURA.md)
- [Seguridad](docs/SEGURIDAD.md): controles implementados, verificados y pendientes.
- [Pruebas locales](docs/PRUEBAS-LOCALES.md)
- [Validación de despliegue](backend/deploy/VALIDACION-VPS.md)

## Estado

Funcional en desarrollo. No está desplegado en producción: la validación en el servidor está documentada y pendiente. Ver `docs/SEGURIDAD.md`.
