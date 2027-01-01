import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { useSesion } from '../auth/contextoSesion'
import './panel-movil.css'

const ETIQUETA_ROL: Record<string, string> = {
  encargada: 'Encargada de productos',
  recuperacion: 'Administrador de recuperación',
}

function IconoExterno() {
  return (
    <svg className="panel-icono" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M14 3h7v7M21 3l-9 9M19 14v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

// Encabezado del panel: una fila en escritorio y menú desplegable en celular.
export function AdminLayout({ children }: { children: ReactNode }) {
  const { usuario, salir } = useSesion()
  const ubicacion = useLocation()
  const [menuAbierto, setMenuAbierto] = useState(false)
  const [cuentaAbierta, setCuentaAbierta] = useState(false)
  const cuentaRef = useRef<HTMLDivElement>(null)
  const esEncargada = usuario?.rol === 'encargada'
  const primerNombre = usuario?.nombre?.split(' ')[0] || usuario?.email.split('@')[0] || ''
  const nombreCompleto = [usuario?.nombre, usuario?.apellido].filter(Boolean).join(' ') || 'Sin nombre cargado'
  const inicial = (usuario?.nombre || usuario?.email || '?').charAt(0).toUpperCase()

  // Al cambiar de pantalla se cierran los menús.
  useEffect(() => {
    setMenuAbierto(false)
    setCuentaAbierta(false)
  }, [ubicacion.pathname])

  // Escape cierra el menú de cuenta y el de navegación; clic fuera, sólo el de cuenta.
  useEffect(() => {
    function alTeclear(evento: KeyboardEvent) {
      if (evento.key === 'Escape') {
        setCuentaAbierta(false)
        setMenuAbierto(false)
      }
    }
    function alHacerClic(evento: MouseEvent) {
      if (cuentaRef.current && !cuentaRef.current.contains(evento.target as Node)) setCuentaAbierta(false)
    }
    document.addEventListener('keydown', alTeclear)
    document.addEventListener('mousedown', alHacerClic)
    return () => {
      document.removeEventListener('keydown', alTeclear)
      document.removeEventListener('mousedown', alHacerClic)
    }
  }, [])

  return (
    <>
      <header className="panel-cabecera">
        <div className="panel-cabecera__interno">
          <Link to={esEncargada ? '/admin' : '/recuperacion'} className="panel-cabecera__marca" aria-label="Panel de administración de SEL">
            <img src="/img/logo-blanco.webp" alt="SEL" width="132" height="53" />
          </Link>

          <button
            type="button"
            className="panel-cabecera__hamburguesa"
            aria-expanded={menuAbierto}
            aria-controls="panel-navegacion"
            aria-label={menuAbierto ? 'Cerrar menú' : 'Abrir menú'}
            onClick={() => setMenuAbierto((v) => !v)}
          >
            <span aria-hidden="true">{menuAbierto ? '✕' : '☰'}</span>
          </button>

          <nav id="panel-navegacion" className={menuAbierto ? 'panel-cabecera__nav panel-cabecera__nav--abierta' : 'panel-cabecera__nav'} aria-label="Panel">
            {esEncargada ? (
              <NavLink to="/admin" end className="panel-cabecera__enlace">
                Productos
              </NavLink>
            ) : (
              <NavLink to="/recuperacion" className="panel-cabecera__enlace">
                Gestión de accesos
              </NavLink>
            )}
            <a href="/" target="_blank" rel="noopener noreferrer" className="panel-cabecera__enlace panel-cabecera__externo">
              Ver página como cliente <IconoExterno />
              <span className="sr-solo"> (se abre en otra pestaña)</span>
            </a>
          </nav>

          <div className="panel-cabecera__cuenta" ref={cuentaRef}>
            <button
              type="button"
              className="panel-cabecera__usuario"
              aria-haspopup="menu"
              aria-expanded={cuentaAbierta}
              onClick={() => setCuentaAbierta((v) => !v)}
            >
              <span className="panel-avatar" aria-hidden="true">{inicial}</span>
              <span className="panel-cabecera__nombre">{primerNombre}</span>
              <span aria-hidden="true" className="panel-flecha">▾</span>
            </button>
            {cuentaAbierta && (
              <div className="panel-menu" role="menu" aria-label="Datos de la cuenta">
                <div className="panel-menu__datos">
                  <strong>{nombreCompleto}</strong>
                  <span>{usuario?.email}</span>
                  <span>{ETIQUETA_ROL[usuario?.rol ?? ''] ?? ''}</span>
                </div>
                <Link role="menuitem" to="/cambiar-clave" className="panel-menu__item">
                  Cambiar contraseña
                </Link>
              </div>
            )}
          </div>

          <button type="button" className="panel-cabecera__salir" onClick={() => void salir()}>
            Cerrar sesión
          </button>
        </div>
      </header>

      <div className="panel-contenido">{children}</div>
    </>
  )
}
