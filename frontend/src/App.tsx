import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { RutaPrivada } from './auth/RutaPrivada'
import { Encabezado } from './componentes/Encabezado'
import { PieSel } from './componentes/PieSel'
import { Ingresar } from './paginas/Ingresar'
import { Inicio } from './paginas/Inicio'
import { Productos } from './paginas/Productos'
import { Recuperar } from './paginas/Recuperar'
import { NuevaClave } from './paginas/NuevaClave'
import { ListadoProductos } from './admin/ListadoProductos'
import { FormularioProducto } from './admin/FormularioProducto'
import { PanelRecuperacion } from './admin/PanelRecuperacion'
import { CambiarClave } from './paginas/CambiarClave'
import { CodigoAcceso } from './paginas/CodigoAcceso'

// Las pantallas de acceso tienen su propio diseño de página completa, sin encabezado.
const RUTAS_DE_ACCESO = ['/ingresar', '/recuperar', '/codigo-acceso']

export default function App() {
  const ubicacion = useLocation()
  const esAcceso = RUTAS_DE_ACCESO.includes(ubicacion.pathname) || ubicacion.pathname.startsWith('/clave/') || ubicacion.pathname === '/cambiar-clave' || ubicacion.pathname === '/codigo-acceso'
  // El panel tiene su propio encabezado y no muestra el sitio público.
  const esAdmin = ubicacion.pathname.startsWith('/admin') || ubicacion.pathname.startsWith('/recuperacion')

  return (
    <>
      <a className="saltar-contenido" href="#contenido">
        Ir al contenido
      </a>
      {!esAcceso && !esAdmin && <Encabezado />}
      <main id="contenido" className={esAcceso ? 'pagina-acceso' : esAdmin ? 'admin-principal' : ubicacion.pathname === '/' ? 'pagina-publica' : 'contenedor'}>
        <Routes>
          <Route path="/" element={<Inicio />} />
          <Route path="/ingresar" element={<Ingresar />} />
          <Route path="/recuperar" element={<Recuperar />} />
          <Route path="/codigo-acceso" element={<CodigoAcceso />} />
          <Route path="/clave/:uid/:token" element={<NuevaClave />} />
          <Route
            path="/productos"
            element={
              <RutaPrivada rol="encargada">
                <Productos />
              </RutaPrivada>
            }
          />
          <Route
            path="/recuperacion"
            element={
              <RutaPrivada rol="recuperacion">
                <PanelRecuperacion />
              </RutaPrivada>
            }
          />
          <Route
            path="/admin"
            element={
              <RutaPrivada rol="encargada">
                <ListadoProductos />
              </RutaPrivada>
            }
          />
          <Route
            path="/admin/productos/nuevo"
            element={
              <RutaPrivada rol="encargada">
                <FormularioProducto />
              </RutaPrivada>
            }
          />
          <Route
            path="/admin/productos/:id"
            element={
              <RutaPrivada rol="encargada">
                <FormularioProducto />
              </RutaPrivada>
            }
          />
          <Route
            path="/cambiar-clave"
            element={
              <RutaPrivada cambioClave>
                <CambiarClave />
              </RutaPrivada>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      {!esAcceso && !esAdmin && <PieSel />}
    </>
  )
}
