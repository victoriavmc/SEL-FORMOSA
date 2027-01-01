export interface ProductoAdmin {
  id: number
  nombre: string
  presentacion: string
  marca: string
  descripcion: string
  foto_url: string
  precio_lista: number
  precio_efectivo: number | null
  en_oferta: boolean
  estado: 'publicado' | 'borrador' | 'pausado' | 'eliminado'
  eliminado_en: string | null
  resumen: { ahorro: number | null; porcentaje_ahorro: string | null }
  orden_carrusel: number
}

export const ETIQUETA_ESTADO: Record<ProductoAdmin['estado'], string> = {
  publicado: 'Publicado',
  borrador: 'Borrador',
  pausado: 'Pausado',
  eliminado: 'En papelera',
}

export function pesos(monto: number): string {
  return `$${monto.toLocaleString('es-AR')}`
}
