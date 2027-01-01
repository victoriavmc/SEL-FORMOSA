// Fuente única de contacto y de mensajes de WhatsApp.
// Ningún componente escribe números: todo sale de este archivo.
// Los datos reales se cargan en frontend/.env.local (no se versiona). Ver frontend/.env.example.
// Si faltan, se usan valores de ejemplo que no corresponden a ningún negocio real.

export const TELEFONO_MOSTRAR: string = import.meta.env.VITE_TELEFONO_MOSTRAR || '0000 000000'

// Formato internacional para WhatsApp (sin + ni espacios).
const WHATSAPP_NUMERO: string = import.meta.env.VITE_WHATSAPP_NUMERO || '5490000000000'

export function enlaceWhatsApp(mensaje: string): string {
  return `https://wa.me/${WHATSAPP_NUMERO}?text=${encodeURIComponent(mensaje)}`
}

// Servicios para presupuesto. Cada uno tiene su propio mensaje.
export type IdServicio = 'piletas' | 'limpieza' | 'mantenimiento' | 'pintura' | 'climatizacion' | 'agua' | 'aires'

interface Servicio {
  id: IdServicio
  nombre: string
  mensaje: string
}

export const SERVICIOS: Record<IdServicio, Servicio> = {
  piletas: {
    id: 'piletas',
    nombre: 'Mantenimiento y limpieza de piletas',
    mensaje: 'Hola SEL, quiero pedir presupuesto por mantenimiento y limpieza de mi pileta.',
  },
  limpieza: {
    id: 'limpieza',
    nombre: 'Limpieza',
    mensaje: 'Hola SEL, quiero pedir presupuesto por limpieza de mi pileta.',
  },
  mantenimiento: {
    id: 'mantenimiento',
    nombre: 'Mantenimiento',
    mensaje: 'Hola SEL, quiero pedir presupuesto por mantenimiento de mi pileta.',
  },
  pintura: {
    id: 'pintura',
    nombre: 'Pintura',
    mensaje: 'Hola SEL, quiero pedir presupuesto por pintura de mi pileta.',
  },
  climatizacion: {
    id: 'climatizacion',
    nombre: 'Climatización de piletas',
    mensaje: 'Hola SEL, quiero pedir presupuesto por climatización de mi pileta.',
  },
  agua: {
    id: 'agua',
    nombre: 'Cuidado del agua',
    mensaje: 'Hola SEL, quiero pedir presupuesto por cuidado del agua de mi pileta.',
  },
  aires: {
    id: 'aires',
    nombre: 'Aires acondicionados',
    mensaje: 'Hola SEL, quiero pedir presupuesto por limpieza y mantenimiento de mi aire acondicionado.',
  },
}

export function enlacePresupuesto(id: IdServicio): string {
  return enlaceWhatsApp(SERVICIOS[id].mensaje)
}

// Consulta general desde la cobertura: coordinar un presupuesto según la localidad.
export function enlaceCobertura(): string {
  return enlaceWhatsApp('Hola SEL, quiero pedir presupuesto.')
}

export function enlaceConsultaGeneral(): string {
  return enlaceWhatsApp('Hola SEL, quiero hacer una consulta.')
}

// Consulta de productos (no es un presupuesto de servicio).
export function enlaceConsultaProductos(lineas: { etiqueta: string; cantidad: number }[]): string {
  const detalle = lineas.map((l) => `- ${l.etiqueta}: ${l.cantidad} ${l.cantidad === 1 ? 'unidad' : 'unidades'}`)
  return enlaceWhatsApp(['Hola SEL, quiero consultar por estos productos:', ...detalle].join('\n'))
}
