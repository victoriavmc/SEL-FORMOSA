import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { ErrorApi, pedir } from '../api/cliente'
import { ContextoSesion, type Usuario } from './contextoSesion'

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [cargando, setCargando] = useState(false)
  const [verificada, setVerificada] = useState(false)

  // Pregunta a la API si hay sesión. Se llama solo desde pantallas privadas.
  const verificar = useCallback(async () => {
    setCargando(true)
    try {
      setUsuario(await pedir<Usuario>('/api/auth/me/'))
    } catch {
      setUsuario(null)
    } finally {
      setVerificada(true)
      setCargando(false)
    }
  }, [])

  const ingresar = useCallback(async (email: string, password: string) => {
    const datos = await pedir<Usuario>('/api/auth/login/', {
      metodo: 'POST',
      cuerpo: { email, password },
    })
    setUsuario(datos)
    setVerificada(true)
  }, [])

  const salir = useCallback(async () => {
    try {
      await pedir('/api/auth/logout/', { metodo: 'POST' })
    } catch (error) {
      // Si la sesión ya venció, igual se cierra del lado del cliente.
      if (!(error instanceof ErrorApi) || error.status >= 500) throw error
    } finally {
      setUsuario(null)
    }
  }, [])

  const valor = useMemo(
    () => ({ usuario, cargando, verificada, verificar, ingresar, salir }),
    [usuario, cargando, verificada, verificar, ingresar, salir],
  )

  return <ContextoSesion.Provider value={valor}>{children}</ContextoSesion.Provider>
}
