import { enlacePresupuesto, SERVICIOS, type IdServicio } from '../config/contacto'

// Cada tarjeta es un enlace completo: consulta el presupuesto de ese servicio por WhatsApp.
// Las imágenes son provisorias (recortes del mockup): reemplazar el archivo indicado.
interface TarjetaServicio {
  id: IdServicio
  clase: string
  imagen?: string
}

const TARJETAS: TarjetaServicio[] = [
  { id: 'limpieza', clase: 'mosaico__item--limpieza', imagen: '/img/servicios/limpieza.webp' },
  { id: 'mantenimiento', clase: 'mosaico__item--mantenimiento', imagen: '/img/servicios/mantenimiento.webp' },
  { id: 'pintura', clase: 'mosaico__item--pintura', imagen: '/img/servicios/pintura.webp' },
  { id: 'climatizacion', clase: 'mosaico__item--climatizacion', imagen: '/img/servicios/climatizacion.webp' },
  { id: 'agua', clase: 'mosaico__item--agua', imagen: '/img/servicios/agua.webp' },
]

export function MosaicoServicios() {
  return (
    <section className="servicios" id="piletas" aria-labelledby="titulo-servicios">
      <div className="servicios__cabecera">
        <h2 id="titulo-servicios">Servicios para piletas</h2>
        <a className="boton boton--principal" href={enlacePresupuesto('piletas')} target="_blank" rel="noopener noreferrer">
          Solicitar presupuesto de piletas
        </a>
      </div>
      <ul className="mosaico">
        {TARJETAS.map((tarjeta) => {
          const servicio = SERVICIOS[tarjeta.id]
          return (
            <li key={tarjeta.id} className={`mosaico__item ${tarjeta.clase}`}>
              <a className="mosaico__enlace" href={enlacePresupuesto(tarjeta.id)} target="_blank" rel="noopener noreferrer">
                {tarjeta.imagen && (
                  <img
                    className="mosaico__imagen"
                    src={tarjeta.imagen}
                    srcSet={`${tarjeta.imagen.replace('.webp', '-640.webp')} 640w, ${tarjeta.imagen} 1600w`}
                    sizes="(max-width: 760px) 50vw, 33vw"
                    alt=""
                    loading="lazy"
                    decoding="async"
                  />
                )}
                <span className="mosaico__texto">
                  <span className="mosaico__nombre">{servicio.nombre}</span>
                  <span className="sr-solo">Solicitar presupuesto de {servicio.nombre}</span>
                </span>
              </a>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
