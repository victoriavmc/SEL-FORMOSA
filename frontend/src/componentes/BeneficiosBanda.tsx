// Franja de beneficios de la portada. El porcentaje de descuento no se muestra en general:
// el ahorro se muestra por producto (docx, RF-01).
export function BeneficiosBanda() {
  return (
    <section className="beneficios" aria-label="Beneficios de compra">
      <ul className="beneficios__lista">
        <li className="beneficios__item">
          <svg className="beneficios__icono" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <rect x="2" y="6" width="20" height="12" rx="2" />
            <circle cx="12" cy="12" r="2.5" />
            <path d="M6 9.5v.01M18 14.5v.01" />
          </svg>
          <div>
            <p className="beneficios__titulo">Mejor precio en efectivo</p>
            <p className="beneficios__texto">Aprovechá precios especiales.</p>
          </div>
        </li>
        <li className="beneficios__item">
          <svg className="beneficios__icono" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
          </svg>
          <div>
            <p className="beneficios__titulo">Atención personalizada</p>
            <p className="beneficios__texto">Hablá directamente con nosotros.</p>
          </div>
        </li>
        <li className="beneficios__item">
          <svg className="beneficios__icono" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="9.5" />
            <path d="M8 12.5l2.7 2.7L16 9.5" />
          </svg>
          <div>
            <p className="beneficios__titulo">Compras sin complicaciones</p>
            <p className="beneficios__texto">Elegí tus productos y coordiná tu compra por WhatsApp.</p>
          </div>
        </li>
      </ul>
    </section>
  )
}
