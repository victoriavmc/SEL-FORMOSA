import { useEffect, useRef, useState } from 'react'
import { useSesion } from '../auth/contextoSesion'

// Enlaces internos de la portada. Cada uno lleva a una sección con su id.
const ENLACES_PRINCIPALES = [
  { href: '#piletas', texto: 'Piletas' },
  { href: '#productos', texto: 'Productos' },
  { href: '#aires', texto: 'Aires acondicionados' },
  { href: '#contacto', texto: 'Contacto' },
]

export function Encabezado() {
  const { usuario, salir } = useSesion()
  const referencia = useRef<HTMLElement>(null)
  const [visible, setVisible] = useState(true)

  // Publica la altura real del encabezado para compensarla en el contenido de la página.
  useEffect(() => {
    const el = referencia.current
    if (!el) return
    const observador = new ResizeObserver(() => {
      document.documentElement.style.setProperty('--altura-encabezado', `${el.offsetHeight}px`)
    })
    observador.observe(el)
    return () => observador.disconnect()
  }, [])

  // Se oculta al bajar la página y vuelve al subir, al llevar el mouse arriba o al enfocar algo dentro.
  useEffect(() => {
    let ultimoY = window.scrollY
    function alDesplazar() {
      const y = window.scrollY
      if (y < 80 || y < ultimoY - 2) setVisible(true)
      else if (y > ultimoY + 4) setVisible(false)
      ultimoY = y
    }
    function alMoverMouse(evento: MouseEvent) {
      if (evento.clientY < 48) setVisible(true)
    }
    window.addEventListener('scroll', alDesplazar, { passive: true })
    window.addEventListener('mousemove', alMoverMouse)
    return () => {
      window.removeEventListener('scroll', alDesplazar)
      window.removeEventListener('mousemove', alMoverMouse)
    }
  }, [])

  return (
    <header
      ref={referencia}
      className={visible ? 'encabezado' : 'encabezado encabezado--oculto'}
      onMouseEnter={() => setVisible(true)}
      onFocus={() => setVisible(true)}
    >
      <div className="encabezado__interno">
        <a
          href="#"
          className="encabezado__marca"
          aria-label="SEL, volver al principio de la página"
          onClick={(evento) => {
            evento.preventDefault()
            const reducido = window.matchMedia('(prefers-reduced-motion: reduce)').matches
            window.scrollTo({ top: 0, behavior: reducido ? 'auto' : 'smooth' })
          }}
        >
          <img src="/img/logo-azul.webp" alt="SEL" width="360" height="144" />
        </a>

        <nav className="encabezado__nav" aria-label="Navegación principal">
          <ul className="encabezado__lista">
            {ENLACES_PRINCIPALES.map((enlace) => (
              <li key={enlace.href}>
                <a className="encabezado__enlace" href={`/${enlace.href}`}>
                  {enlace.texto}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        {usuario && (
          <div className="encabezado__sesion">
            <span className="encabezado__correo">{usuario.email}</span>
            <button type="button" className="boton boton--secundario" onClick={() => void salir()}>
              Cerrar sesión
            </button>
          </div>
        )}
      </div>
    </header>
  )
}
