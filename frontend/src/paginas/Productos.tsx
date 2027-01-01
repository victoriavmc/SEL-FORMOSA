import { useSesion } from '../auth/contextoSesion'

// Etapa 0: la pantalla de productos se construye en la Etapa 2.
export function Productos() {
  const { usuario } = useSesion()

  return (
    <section aria-labelledby="titulo-productos">
      <h1 id="titulo-productos">Productos</h1>
      <p className="texto-apoyo">Sesión iniciada como {usuario?.email}.</p>
      <p className="estado-vacio">El listado de productos todavía no está disponible.</p>
    </section>
  )
}
