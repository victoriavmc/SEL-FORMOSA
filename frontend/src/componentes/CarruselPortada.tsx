import { useEffect, useState } from 'react'
import { enlacePresupuesto } from '../config/contacto'

const TOTAL = 2
const INTERVALO_MS = 6000

// Diapositivas del banner principal: piscinas y aire acondicionado.
// Cambia solo cada 6 segundos. Se pausa al pasar el mouse o enfocar, y se detiene
// para siempre cuando la persona navega a mano. No cambia con movimiento reducido.
export function CarruselPortada() {
  const [indice, setIndice] = useState(0)
  const [automatico, setAutomatico] = useState(
    () => !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  )
  const [pausadoPorUsuario, setPausadoPorUsuario] = useState(false)
  const [pausadoPorPuntero, setPausadoPorPuntero] = useState(false)

  function ir(nuevo: number) {
    // Navegación manual: la presentación automática deja de correr.
    setAutomatico(false)
    setIndice((nuevo + TOTAL) % TOTAL)
  }

  const corriendo = automatico && !pausadoPorUsuario && !pausadoPorPuntero

  useEffect(() => {
    if (!corriendo) return
    const temporizador = window.setInterval(() => {
      if (document.hidden) return
      setIndice((actual) => (actual + 1) % TOTAL)
    }, INTERVALO_MS)
    return () => window.clearInterval(temporizador)
  }, [corriendo])

  return (
    <section className="portada-carrusel" aria-roledescription="carrusel" aria-label="Destacados de SEL">
      <div
        className="portada-carrusel__marco"
        onMouseEnter={() => setPausadoPorPuntero(true)}
        onMouseLeave={() => setPausadoPorPuntero(false)}
        onFocus={() => setPausadoPorPuntero(true)}
        onBlur={(evento) => {
          if (!evento.currentTarget.contains(evento.relatedTarget as Node)) setPausadoPorPuntero(false)
        }}
      >
        <div className="portada-carrusel__diapositiva" role="group" aria-roledescription="diapositiva" aria-label={`${indice + 1} de ${TOTAL}`} key={indice}>
          {indice === 0 ? (
            <section className="portada" aria-labelledby="titulo-inicio">
              <img
                className="portada__imagen"
                src="/img/portada-servicio.webp"
                alt="Técnico de SEL limpiando una pileta con cepillo telescópico"
                width="1600"
                height="542"
                fetchPriority="high"
              />
              <div className="portada__texto">
                <p className="portada__etiqueta">SERVICIOS DE MANTENIMIENTO PARA TU HOGAR</p>
                <h1 id="titulo-inicio">
                  Mantenimiento y <span className="portada__destacado">limpieza de piletas</span>
                </h1>
                <p className="portada__subtitulo">
                  Tu pileta impecable y tu aire acondicionado a punto. En SEL nos ocupamos de tu comodidad durante todo el año.
                </p>
                <a className="boton boton--principal portada__cta" href={enlacePresupuesto('piletas')} target="_blank" rel="noopener noreferrer">
                  Solicitar presupuesto de piletas
                </a>
              </div>
            </section>
          ) : (
            <section className="portada portada--aire-fondo" aria-labelledby="titulo-aire-portada">
              <img
                className="portada__imagen"
                src="/img/banner-aire-tecnico.webp"
                alt="Técnico de SEL revisando un equipo de aire acondicionado split"
                width="1600"
                height="800"
              />
              <div className="portada__texto">
                <p className="portada__etiqueta">PREPARATE PARA EL CALOR FORMOSEÑO</p>
                <h2 id="titulo-aire-portada">
                  Limpieza y mantenimiento de <span className="portada__destacado">aires acondicionados</span>
                </h2>
                <p className="portada__subtitulo">
                  Que el calor no te tome por sorpresa. Disfrutá de un hogar fresco y confortable con SEL.
                </p>
                <a className="boton boton--principal portada__cta" href={enlacePresupuesto('aires')} target="_blank" rel="noopener noreferrer">
                  Solicitar presupuesto de aire acondicionado
                </a>
              </div>
            </section>
          )}
        </div>

        <button type="button" className="portada-carrusel__flecha portada-carrusel__flecha--anterior" aria-label="Diapositiva anterior" onClick={() => ir(indice - 1)}>
          <span aria-hidden="true">‹</span>
        </button>
        <button type="button" className="portada-carrusel__flecha portada-carrusel__flecha--siguiente" aria-label="Diapositiva siguiente" onClick={() => ir(indice + 1)}>
          <span aria-hidden="true">›</span>
        </button>

        <div className="portada-carrusel__puntos">
          {automatico && (
            <button
              type="button"
              className="portada-carrusel__pausa"
              aria-label={pausadoPorUsuario ? 'Reanudar presentación' : 'Pausar presentación'}
              aria-pressed={pausadoPorUsuario}
              onClick={() => setPausadoPorUsuario((p) => !p)}
            >
              {pausadoPorUsuario ? (
                <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M7 5l12 7-12 7z" fill="currentColor" /></svg>
              ) : (
                <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M7 5h3v14H7zM14 5h3v14h-3z" fill="currentColor" /></svg>
              )}
            </button>
          )}
          {Array.from({ length: TOTAL }, (_, i) => (
            <button
              key={i}
              type="button"
              className={i === indice ? 'punto punto--activo' : 'punto'}
              aria-label={`Ir a la diapositiva ${i + 1}`}
              aria-current={i === indice ? 'true' : undefined}
              onClick={() => ir(i)}
            >
              <span aria-hidden="true" />
            </button>
          ))}
        </div>
      </div>

      <div className="eslogan">
        <p className="eslogan__titulo">
          <span className="eslogan__blanco">El calor es de Formosa.</span>{' '}
          <span className="eslogan__celeste">El confort es de SEL.</span>
        </p>
        <span className="eslogan__separador" aria-hidden="true" />
        <p className="eslogan__detalle">Cuidamos tu pileta y tu aire acondicionado con servicios profesionales de limpieza y mantenimiento.</p>
      </div>
    </section>
  )
}
