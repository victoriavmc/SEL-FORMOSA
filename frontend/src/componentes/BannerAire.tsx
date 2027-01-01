import { enlacePresupuesto } from '../config/contacto'

// Bloque comercial de aires acondicionados, debajo del carrusel de productos.
// Fondo azul marino, foto integrada y llamado a la acción hacia WhatsApp.
export function BannerAire() {
  return (
    <section className="banner-aire" id="aires" aria-labelledby="titulo-aire">
      <div className="banner-aire__texto">
        <p className="banner-aire__etiqueta">Confort todo el año</p>
        <h2 id="titulo-aire">Tu aire acondicionado, siempre a punto.</h2>
        <p className="banner-aire__detalle">
          Servicio de limpieza y mantenimiento de equipos split. Prepará tu hogar para el calor formoseño.
        </p>
        <a
          className="boton boton--principal"
          href={enlacePresupuesto('aires')}
          target="_blank"
          rel="noopener noreferrer"
        >
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
            <path
              d="M17.2 14.4c-.3-.1-1.7-.8-1.9-.9-.3-.1-.5-.1-.7.1-.2.3-.8.9-.9 1.1-.2.2-.3.2-.6.1-.3-.1-1.2-.4-2.3-1.4-.8-.8-1.4-1.7-1.6-2-.2-.3 0-.5.1-.6l.4-.5c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.1c-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.5s1.1 2.9 1.2 3.1c.1.2 2.1 3.2 5.1 4.5 2.1.9 2.5.7 3 .7.5-.1 1.7-.7 1.9-1.4.2-.7.2-1.3.2-1.4-.1-.2-.3-.3-.6-.4z"
              fill="currentColor"
            />
            <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="1.6" />
          </svg>
          Solicitar presupuesto de aire acondicionado
        </a>
      </div>
      <img
        className="banner-aire__foto"
        src="/img/aire-unidad.webp"
        srcSet="/img/aire-unidad-640.webp 640w, /img/aire-unidad.webp 1600w"
        sizes="(max-width: 760px) 100vw, 50vw"
        decoding="async"
        alt="Equipo de aire acondicionado split instalado en la pared"
        width="324"
        height="432"
        loading="lazy"
      />
    </section>
  )
}
