import { TELEFONO_MOSTRAR, enlaceConsultaGeneral } from '../config/contacto'

export function PieSel() {
  return (
    <footer className="pie">
      <div className="pie__interno">
        <img className="pie__logo" src="/img/logo-blanco.webp" alt="SEL" width="180" height="72" />
        <p className="pie__frase">Donde llegue el calor formoseño, llegamos nosotros.</p>
        <a
          className="pie__contacto"
          href={enlaceConsultaGeneral()}
          target="_blank"
          rel="noopener noreferrer"
        >
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M3 21l1.6-4.6A9 9 0 1 1 8 19.6L3 21z" />
            <path d="M9 10c0 3 2 5 5 5l1-1.5-2-1-1 1c-1-.5-2-1.5-2.5-2.5l1-1-1-2z" />
          </svg>
          <span>{TELEFONO_MOSTRAR}</span>
          <span className="sr-solo"> (abre WhatsApp)</span>
        </a>
      </div>
    </footer>
  )
}
