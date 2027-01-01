import { useEffect, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { PANEL_POR_ROL, useSesion, type Rol } from './contextoSesion'

// Protección de interfaz únicamente. La autorización real la valida la API en cada petición.
// La sesión se consulta recién al entrar a una pantalla privada.
export function RutaPrivada({
  children,
  rol,
  cambioClave = false,
}: {
  children: ReactNode
  rol?: Exclude<Rol, ''>
  cambioClave?: boolean
}) {
  const { usuario, cargando, verificada, verificar } = useSesion()
  const ubicacion = useLocation()

  useEffect(() => {
    if (!verificada) void verificar()
  }, [verificada, verificar])

  if (!verificada || cargando) {
    return <p className="estado" role="status">Cargando…</p>
  }
  if (!usuario) {
    return <Navigate to="/ingresar" replace state={{ desde: ubicacion.pathname }} />
  }
  if (usuario.must_change_password && !cambioClave) {
    // Contraseña temporal: primero debe elegir una propia.
    return <Navigate to="/cambiar-clave" replace />
  }
  if (rol && usuario.rol !== rol) {
    // Otra cuenta: la lleva a su propio panel en vez de mostrar una pantalla que no puede usar.
    return <Navigate to={usuario.rol ? PANEL_POR_ROL[usuario.rol] : '/ingresar'} replace />
  }
  return <>{children}</>
}
