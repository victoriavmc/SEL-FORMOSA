import { createContext, useContext } from 'react'

export type Rol = 'encargada' | 'recuperacion' | ''

export interface Usuario {
  email: string
  rol: Rol
  nombre: string
  apellido: string
  must_change_password: boolean
}

// Cada rol entra a su propia pantalla. La API es la que decide qué puede hacer.
export const PANEL_POR_ROL: Record<Exclude<Rol, ''>, string> = {
  encargada: '/admin',
  recuperacion: '/recuperacion',
}

export interface EstadoSesion {
  usuario: Usuario | null
  cargando: boolean
  // La sesión solo se consulta en pantallas privadas; el sitio público no la pregunta.
  verificada: boolean
  verificar: () => Promise<void>
  ingresar: (email: string, password: string) => Promise<void>
  salir: () => Promise<void>
}

export const ContextoSesion = createContext<EstadoSesion | null>(null)

export function useSesion(): EstadoSesion {
  const contexto = useContext(ContextoSesion)
  if (!contexto) throw new Error('useSesion debe usarse dentro de ProveedorSesion')
  return contexto
}
