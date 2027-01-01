# Arquitectura

Estado real del proyecto a esta etapa (Etapa 0 y acceso inicial).

## Estructura

```
SEL/
├── backend/        API Django (datos, reglas, seguridad, PDF y WhatsApp en etapas siguientes)
│   ├── config/     configuración por entorno, URLs, middleware de seguridad
│   ├── accounts/   usuario por correo, login, logout, sesión
│   └── data/       base SQLite local (no versionada)
├── frontend/       React + Vite + TypeScript (sitio público y panel)
│   ├── src/api/        cliente HTTP único (CSRF, errores)
│   ├── src/auth/       sesión y protección de rutas (solo interfaz)
│   ├── src/componentes/
│   └── src/paginas/
├── docs/           decisiones, arquitectura, seguridad
```

## Separación frontend y backend

- El backend expone solo JSON bajo `/api/`. No renderiza HTML del sitio.
- El frontend es una aplicación independiente que consume la API.
- En desarrollo, Vite reenvía `/api` al backend: ambos quedan en el mismo origen y no hace falta CORS.
- En producción, un único proxy (Caddy, Etapa 6) servirá el frontend compilado y reenviará `/api` al backend.

## Compromisos de la separación

- **SEO del sitio público:** una SPA no entrega HTML con contenido a los buscadores. Para cumplir el objetivo de SEO y LCP hay que generar HTML estático o prerenderizar las páginas públicas. Se evaluará en la Etapa 3 antes de construir el catálogo público.
- **Reglas de precios duplicadas:** la regla vive en el backend. El frontend mostrará la sugerencia pidiéndola a la API (no recalculándola), para evitar dos implementaciones.

## Decisiones técnicas

| Tema | Elección | Motivo |
|---|---|---|
| Backend | Django 5.2 LTS + Django REST Framework | Autenticación, CSRF, migraciones y hashing consolidados. Soporte LTS hasta 2028. |
| Hash de contraseñas | Argon2 | Recomendado por OWASP. PBKDF2 solo como respaldo para validar hashes antiguos. |
| Base de datos | SQLite en modo WAL | Simple de operar para un comercio pequeño. Migrable a PostgreSQL si hace falta. |
| Frontend | React 19, Vite, TypeScript | Ecosistema maduro, compilación rápida, tipado. |
| Sesión | Cookie HttpOnly del servidor | Sin tokens en localStorage. |
| Estilos | CSS propio con variables | Sin framework: menos peso y control de accesibilidad. |

## Módulos del backend

| Módulo | Responsabilidad |
|---|---|
| `accounts/views.py` | Ingreso, salida, datos de la sesión y bloqueo de cuentas con temporal vencida |
| `accounts/clave.py` | Activación, recuperación y confirmación de contraseña por enlace |
| `accounts/codigos.py` | Código de 6 dígitos para la administración |
| `accounts/recuperacion.py` | Gestión de accesos: invitaciones, recuperación, contraseña temporal y cambio obligatorio |
| `accounts/cuenta.py` | Cambio de la propia contraseña y contacto a la administración |
| `accounts/permisos.py` | Permisos por rol y bloqueo por contraseña temporal |
| `accounts/limites.py` | Límites de intentos compartidos entre workers (en la base) |
| `accounts/correo.py` y `accounts/templates/correo/` | Correos HTML de SEL, sin contraseñas |
| `accounts/auditoria.py` | Registro sin datos sensibles y purga a 30 días |
| `catalog/servicios.py` | Operaciones del catálogo (alta, edición, estados, orden, papelera) |
| `catalog/pdf.py` | PDF en memoria, con cabecera y pie de SEL |
| `config/marca.py` | Datos de marca de SEL, separados del resto de la configuración |

## Flujos de acceso

- **Activación:** `crear_usuario` envía la invitación; la persona completa nombre, apellido y contraseña en `/clave/...`.
- **Recuperación de la encargada:** enlace de 15 minutos desde `/recuperar`.
- **Recuperación de la administración:** código de 6 dígitos desde `/codigo-acceso` o desde el cambio de contraseña.
- **Contraseña temporal:** la administración la establece con su propia contraseña; la persona debe cambiarla al ingresar.

## Entorno local y producción

- **Local (Windows, sin Docker):** backend con `runserver` en `127.0.0.1:8000` y frontend con `npm run dev` en `localhost:5173`. Ver `docs/PRUEBAS-LOCALES.md`.
- **Producción (Ubuntu, sin Docker):** Caddy sirve el frontend y reenvía `/api` a Gunicorn; systemd administra el servicio y el timer de mantenimiento. Ver `backend/deploy/README.md`.

## Próximas etapas

- Mediciones de Gunicorn en Linux con 1 y 2 workers.
- Verificación de la recepción real de los correos de Gmail.
- Despliegue en un VPS, cuando el responsable del proyecto lo indique.

## Reutilización del código para otros clientes

El código es uno solo. Cada cliente se diferencia por configuración, datos y permisos, no por ramas del código.

| Qué es propio del cliente | Dónde vive | Aislamiento |
|---|---|---|
| Datos de marca, servicios, WhatsApp | `backend/config/marca.py`, `frontend/src/config/contacto.ts` | Archivo por cliente o variante del repo |
| Secretos, dominios, rutas | `/etc/sel/<cliente>.env` (fuera del repo) | Un archivo por cliente, legible sólo por su usuario |
| Base de datos | `SQLITE_PATH` (un archivo por cliente) | Una base por cliente, sin tablas compartidas |
| Fotos | `MEDIA_ROOT` (una carpeta por cliente) | Carpeta propia; Caddy sirve sólo la del cliente |
| Proceso | Unidad de systemd y usuario de sistema por cliente | Un fallo o un límite de memoria no afecta a otro |
| Acceso público | Bloque de Caddy por dominio | Cada dominio tiene su propio certificado |

Para un cliente nuevo: copiar el repo, cambiar `marca.py` y el frontend, crear el `.env`, el usuario de sistema, la base y las unidades de systemd con el nombre del cliente. Ningún dato se comparte entre clientes.

## Instancias independientes (vigente) frente a multi-tenant (evaluación)

**Vigente: una instancia por cliente.**
- Aislamiento fuerte: un error de código o de permisos en un cliente no expone datos de otro.
- Costo: un proceso Python por cliente. La RAM base se repite, y ese es el costo que más pesa con 10 a 15 clientes. Las cifras reales dependen de las mediciones en Linux, todavía pendientes.
- Mantenimiento: cada cliente se actualiza por separado. Es más trabajo, pero cada actualización afecta a un solo cliente.

**Multi-tenant (un proceso y una base para varios clientes).**
- Ventajas: menos RAM base y un solo proceso que mantener.
- Riesgos: una consulta sin filtro por cliente mezcla datos. Los límites de intentos, las sesiones y la purga de auditoría se vuelven compartidos. Una migración afecta a todos a la vez. SQLite tiene un solo escritor, así que los clientes compiten por la misma escritura.
- Costo de desarrollo: filtro por cliente forzado en todas las consultas, pruebas de aislamiento entre clientes y una estrategia de migraciones.

**Recomendación:** mantener instancias independientes. Evaluar multi-tenant sólo si hay más de 5 clientes con tráfico real y si las mediciones en Linux muestran que la RAM base es el límite. Si se hace, empezar por un filtro forzado en el manager y pruebas de aislamiento que fallen si una consulta olvida el cliente.
