import type { CSSProperties, ReactNode } from 'react'

// Diseño compartido de ingreso y recuperación: panel de marca a la izquierda, formulario a la derecha.
// En pantallas chicas el panel de marca queda arriba y compacto.
export function AccesoLayout({
  children,
  invertido = false,
  foto = '/img/acceso-escalera.webp',
}: {
  children: ReactNode
  invertido?: boolean
  foto?: string
}) {
  return (
    <section className={invertido ? 'acceso acceso--invertido' : 'acceso'} aria-label="Acceso al panel de SEL">
      <div className="acceso__marca" aria-hidden="true" style={{ '--foto-acceso': `url('${foto}')` } as CSSProperties}>
        <img className="acceso__logo" src="/img/logo-blanco.webp" alt="" width="180" height="72" />
        <p className="acceso__frase">
          Donde llegue el calor formoseño,
          <span className="acceso__frase-destacada"> llegamos nosotros.</span>
        </p>
      </div>
      <div className="acceso__formulario">{children}</div>
    </section>
  )
}
