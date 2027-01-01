import { enlaceCobertura } from '../config/contacto'

export function CoberturaFormosa() {
  return (
    <section className="cobertura" id="contacto" aria-labelledby="titulo-cobertura">
      <div className="cobertura__contenido">
        <p className="cobertura__etiqueta">Cobertura provincial</p>
        <h2 id="titulo-cobertura">
          Atendemos en toda <span className="cobertura__destacado">Formosa</span>
        </h2>
        <p className="cobertura__texto">
          Escribinos por WhatsApp y coordinamos una visita, estés en Formosa Capital o en el interior de la provincia.
        </p>
        <a
          className="boton cobertura__boton"
          href={enlaceCobertura()}
          target="_blank"
          rel="noopener noreferrer"
        >
          <svg className="cobertura__wa" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
            <circle cx="12" cy="12" r="11" fill="#25d366" />
            <path
              d="M17.2 14.4c-.3-.1-1.7-.8-1.9-.9-.3-.1-.5-.1-.7.1-.2.3-.8.9-.9 1.1-.2.2-.3.2-.6.1-.3-.1-1.2-.4-2.3-1.4-.8-.8-1.4-1.7-1.6-2-.2-.3 0-.5.1-.6l.4-.5c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.1c-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.5s1.1 2.9 1.2 3.1c.1.2 2.1 3.2 5.1 4.5 2.1.9 2.5.7 3 .7.5-.1 1.7-.7 1.9-1.4.2-.7.2-1.3.2-1.4-.1-.2-.3-.3-.6-.4z"
              fill="#fff"
            />
          </svg>
          Solicitar presupuesto
        </a>
      </div>
      <figure className="cobertura__mapa">
        <img src="/img/mapa-formosa.png" alt="Mapa de la provincia de Formosa" width="530" height="426" loading="lazy" />
        <figcaption className="cobertura__ubicacion">Formosa</figcaption>
      </figure>
    </section>
  )
}
