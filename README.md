<p align="center">
  <a href="https://www.youtube.com/watch?v=W8ErRXk7x9M">
    <img src="docs/sel-demo.webp" width="760" alt="Ver la demo de SEL en YouTube. Catálogo web autogestionable con consultas por WhatsApp.">
  </a>
</p>

<p align="center">
  <strong><a href="https://www.youtube.com/watch?v=W8ErRXk7x9M">▶ Ver demo en YouTube · 3:17</a></strong>
  &nbsp; · &nbsp; <a href="#instalación-local">Instalación local</a>
  &nbsp; · &nbsp; <a href="#documentación">Documentación</a>
</p>

# SEL · Catálogo y panel de administración

Desarrollé SEL para un comercio de **piletas y aire acondicionado en Formosa, Argentina**. El equipo puede actualizar precios y publicar ofertas por su cuenta. Quien visita la web elige productos o servicios y continúa la conversación por WhatsApp, sin registrarse.

## Del catálogo a WhatsApp

Si una persona elige dos unidades de cloro y una de alguicida, el sitio prepara un mensaje con el detalle y las cantidades. Si pide un presupuesto para limpiar un aire acondicionado, el mensaje ya identifica el servicio. La persona revisa el texto y decide cuándo enviarlo. El comercio coordina la venta y el pago por fuera de la web.

| Quién usa SEL | Qué puede hacer |
| --- | --- |
| **Visitante** | Consultar productos, comparar precios de lista y en efectivo, y solicitar presupuestos. |
| **Encargada del catálogo** | Editar productos y fotos, ajustar el precio sugerido, ordenar ofertas, recuperar productos de la papelera y exportar el catálogo a PDF. |
| **Administración de accesos** | Gestionar activaciones, reenviar enlaces de recuperación y generar contraseñas temporales. |

## Arquitectura

El sitio público y el panel comparten una interfaz en **React y TypeScript**. La API de **Django REST Framework** aplica los permisos de cada rol y calcula las sugerencias de precio. La encargada decide el importe final antes de publicar.

| Componente | Tecnologías y responsabilidades |
| --- | --- |
| [Interfaz](frontend/src/) | React, TypeScript, Vite y CSS propio. En desarrollo, Vite reenvía las solicitudes de `/api/` a Django. |
| [API y datos](backend/) | Python, Django 5.2 LTS, Django REST Framework y SQLite en modo WAL. |
| [Catálogo](backend/catalog/) | Pillow valida y convierte las fotos a WebP. ReportLab genera el PDF para compartir. |
| [Accesos](backend/accounts/) | Argon2id, permisos denegados por defecto, límites de intentos compartidos entre procesos y enlaces de un solo uso con vencimiento. La auditoría omite datos sensibles. |

## Instalación local

Necesitás **Python 3.12 o superior** y **Node.js 22 o superior**. Abrí dos terminales en la raíz del repositorio. Los pasos suponen una copia nueva del proyecto. Si tu sistema usa `python3`, reemplazá `python` por `python3` al generar la clave y crear el entorno virtual.

### 1. Preparar el entorno

En la primera terminal, copiá los archivos de ejemplo y generá la clave de Django. Si ya tenés archivos de configuración, conservá los tuyos.

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
python backend/deploy/generar_secretos.py backend/.env
```

Para probar el catálogo con datos ficticios, cambiá estas dos variables en `backend/.env` antes de iniciar el servidor.

```dotenv
DJANGO_DEBUG=True
SEL_MODO_DEMO=True
```

### 2. Iniciar la API

<details open>
<summary><strong>Linux y macOS</strong></summary>

```bash
cd backend
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py cargar_demo
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

</details>

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py cargar_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

</details>

<details>
<summary><strong>Empezar con el catálogo vacío y una cuenta propia</strong></summary>

Dejá `SEL_MODO_DEMO=False` desde el primer paso. Después de las migraciones, reemplazá la instrucción de `cargar_demo` por la de creación de cuenta.

```bash
.venv/bin/python manage.py crear_usuario encargada@ejemplo.com --rol encargada
```

En Windows usá `.\.venv\Scripts\python.exe` en lugar de `.venv/bin/python`. Con la configuración local de ejemplo, el enlace para crear la contraseña aparece en la primera terminal.

</details>

### 3. Iniciar la web

En la segunda terminal, desde la raíz del repositorio, ejecutá estos comandos.

```bash
cd frontend
npm ci
npm run dev
```

Abrí el [catálogo público](http://localhost:5173/) o [ingresá al panel](http://localhost:5173/ingresar).

<details>
<summary><strong>Cuentas y productos de demostración</strong></summary>

La demo incluye seis productos, dos en oferta, y [fotos de ejemplo](backend/demo/fotos/). Podés repetir `cargar_demo` sin duplicar productos ni cuentas.

Hay dos perfiles de prueba, uno para gestionar el catálogo y otro para administrar accesos. Podés consultar los datos de ingreso en la sección `usuarios` del [archivo de demostración](backend/demo/datos_demo.json).

Estas cuentas son exclusivas del entorno local. El comando requiere `DJANGO_DEBUG=True` y `SEL_MODO_DEMO=True`. En este modo los correos se imprimen en la consola.

</details>

<details>
<summary><strong>Variables de entorno y contacto del comercio</strong></summary>

Configurá los teléfonos y correos en los archivos locales. Los valores de contacto de ejemplo son ficticios.

| Archivo | Variables | Uso |
| --- | --- | --- |
| [backend/.env](backend/.env.example) | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` | Firma de sesiones y tokens, depuración y dominios permitidos. |
| backend/.env | `SEL_FRONTEND_URL`, `EMAIL_*` | Enlaces de recuperación y envío de correos. |
| backend/.env | `SEL_WHATSAPP_NUMERO`, `SEL_WHATSAPP_MOSTRAR` | Contacto en los PDF. |
| [frontend/.env.local](frontend/.env.example) | `VITE_WHATSAPP_NUMERO`, `VITE_TELEFONO_MOSTRAR`, `VITE_WHATSAPP_ADMIN` | Contacto en la web y enlaces de WhatsApp. |

</details>

<details>
<summary><strong>Pruebas y compilación</strong></summary>

Desde la raíz del repositorio, con las dependencias instaladas, ejecutá las pruebas de Django y las verificaciones del frontend.

```bash
cd backend
.venv/bin/python manage.py test accounts catalog
cd ../frontend
npm run build
npm run lint
```

En Windows usá `.\.venv\Scripts\python.exe` para ejecutar las pruebas de Django.

</details>

## Documentación

| Tema | Guías |
| --- | --- |
| Diseño | [Decisiones del proyecto](docs/DECISIONES.md) · [Arquitectura inicial](docs/ARQUITECTURA.md) |
| Verificación | [Pruebas locales](docs/PRUEBAS-LOCALES.md) · [Validación en el VPS](backend/deploy/VALIDACION-VPS.md) |
| Despliegue | [VPS compartido con Docker Compose](backend/deploy/vps/README.md) · [Instalación directa con systemd](backend/deploy/README.md) |

[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/victoriavmc/SEL-FORMOSA)
[![Diagrama de arquitectura en GitDiagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/victoriavmc/sel-formosa?utm_source=readme&utm_medium=badge)

---

**Victoria Valentina Maidana Corti** · Licenciada en Sistemas de Información<br>
[LinkedIn](https://www.linkedin.com/in/victoriavmc/) · [GitHub](https://github.com/victoriavmc)
