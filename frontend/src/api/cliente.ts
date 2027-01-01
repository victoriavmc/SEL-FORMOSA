// Cliente HTTP único para la API. Centraliza CSRF, formato de errores y mensajes para el usuario.

export class ErrorApi extends Error {
  readonly status: number

  constructor(status: number, mensaje: string) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.status = status
  }
}

type Metodo = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

interface Opciones {
  metodo?: Metodo
  cuerpo?: unknown
}

const MENSAJE_GENERICO = 'No pudimos completar la acción. Intentá de nuevo.'

function leerCookie(nombre: string): string | null {
  const coincidencia = document.cookie
    .split('; ')
    .find((fila) => fila.startsWith(`${nombre}=`))
  return coincidencia ? decodeURIComponent(coincidencia.split('=')[1]) : null
}

async function asegurarCsrf(): Promise<string> {
  let token = leerCookie('csrftoken')
  if (!token) {
    await fetch('/api/auth/csrf/', { credentials: 'same-origin' })
    token = leerCookie('csrftoken')
  }
  if (!token) {
    throw new ErrorApi(403, MENSAJE_GENERICO)
  }
  return token
}

function mensajeDeError(status: number, cuerpo: unknown): string {
  if (status === 429) return 'Hubo demasiados intentos. Esperá unos minutos y volvé a probar.'
  if (status === 401 || status === 403 || status === 400) {
    // El backend explica el motivo en `detail` (por ejemplo, enlace vencido o contraseña débil).
    if (cuerpo && typeof cuerpo === 'object' && 'detail' in cuerpo) {
      const detalle = (cuerpo as { detail: unknown }).detail
      if (typeof detalle === 'string' && detalle.length < 300) return detalle
    }
    if (status === 400) return 'Revisá los datos ingresados e intentá otra vez.'
    return 'Tu sesión no está activa. Ingresá de nuevo.'
  }
  return MENSAJE_GENERICO
}

export async function pedir<T>(ruta: string, opciones: Opciones = {}): Promise<T | null> {
  const metodo = opciones.metodo ?? 'GET'
  const cabeceras: Record<string, string> = { Accept: 'application/json' }

  if (metodo !== 'GET') {
    cabeceras['X-CSRFToken'] = await asegurarCsrf()
  }
  // Los formularios (con fotos) viajan tal cual; el resto se envía como JSON.
  const esFormulario = opciones.cuerpo instanceof FormData
  if (opciones.cuerpo !== undefined && !esFormulario) {
    cabeceras['Content-Type'] = 'application/json'
  }

  let respuesta: Response
  try {
    respuesta = await fetch(ruta, {
      method: metodo,
      headers: cabeceras,
      credentials: 'same-origin',
      body: opciones.cuerpo === undefined ? undefined : esFormulario ? (opciones.cuerpo as FormData) : JSON.stringify(opciones.cuerpo),
    })
  } catch {
    throw new ErrorApi(0, 'No hay conexión. Revisá internet y probá de nuevo.')
  }

  if (respuesta.status === 204) return null

  let datos: unknown = null
  try {
    datos = await respuesta.json()
  } catch {
    datos = null
  }

  if (!respuesta.ok) {
    throw new ErrorApi(respuesta.status, mensajeDeError(respuesta.status, datos))
  }
  return datos as T
}

// Descarga un archivo (PDF) por POST con CSRF. El archivo no se guarda en el servidor:
// la respuesta llega en memoria y el navegador lo descarga.
export async function descargarArchivo(ruta: string, cuerpo: unknown, nombreArchivo: string): Promise<void> {
  const token = await asegurarCsrf()
  let respuesta: Response
  try {
    respuesta = await fetch(ruta, {
      method: 'POST',
      headers: { Accept: 'application/pdf, application/json', 'Content-Type': 'application/json', 'X-CSRFToken': token },
      credentials: 'same-origin',
      body: JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi(0, 'No hay conexión. Revisá internet y probá de nuevo.')
  }

  if (!respuesta.ok) {
    let datos: unknown = null
    try {
      datos = await respuesta.json()
    } catch {
      datos = null
    }
    throw new ErrorApi(respuesta.status, mensajeDeError(respuesta.status, datos))
  }

  const archivo = await respuesta.blob()
  const url = URL.createObjectURL(archivo)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombreArchivo
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
