import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { descargarArchivo, ErrorApi, pedir } from '../api/cliente'
import { AdminLayout } from './AdminLayout'
import { ETIQUETA_ESTADO, pesos, type ProductoAdmin } from './tipos'
import './listado-movil.css'

type Pestana = 'todos' | 'publicados' | 'pausados' | 'papelera'

const PESTANAS: { id: Pestana; texto: string }[] = [
  { id: 'todos', texto: 'Todos' },
  { id: 'publicados', texto: 'Publicados' },
  { id: 'pausados', texto: 'Pausados' },
  { id: 'papelera', texto: 'Papelera' },
]

export function ListadoProductos() {
  const ubicacion = useLocation()
  const [pestana, setPestana] = useState<Pestana>('todos')
  const [texto, setTexto] = useState('')
  const [productos, setProductos] = useState<ProductoAdmin[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(
    (ubicacion.state as { mensaje?: string } | null)?.mensaje ?? null,
  )
  const [confirmando, setConfirmando] = useState<{ id: number; accion: 'eliminar' | 'definitivo' } | null>(null)
  const [recarga, setRecarga] = useState(0)

  // Los avisos de éxito desaparecen solos después de unos segundos.
  useEffect(() => {
    if (!aviso) return
    const espera = window.setTimeout(() => setAviso(null), 4000)
    return () => window.clearTimeout(espera)
  }, [aviso])
  const [elegidos, setElegidos] = useState<number[]>([])
  const [conPortada, setConPortada] = useState(false)
  const [exportando, setExportando] = useState(false)

  // Solo los publicados se pueden exportar: el backend también lo verifica.
  const permiteExportar = pestana === 'todos' || pestana === 'publicados'
  const hayPublicados = (productos ?? []).some((p) => p.estado === 'publicado')

  useEffect(() => {
    let activo = true
    const ruta =
      pestana === 'papelera'
        ? '/api/admin/papelera/'
        : `/api/admin/productos/?${new URLSearchParams({
            ...(pestana === 'publicados' ? { estado: 'publicado' } : {}),
            ...(pestana === 'pausados' ? { estado: 'pausado' } : {}),
            ...(texto.trim() ? { q: texto.trim() } : {}),
          }).toString()}`
    const espera = window.setTimeout(() => {
      pedir<ProductoAdmin[]>(ruta)
        .then((datos) => activo && setProductos(datos ?? []))
        .catch((e) => activo && setError(e instanceof ErrorApi ? e.message : 'No pudimos cargar los productos.'))
    }, 250)
    return () => {
      activo = false
      window.clearTimeout(espera)
    }
  }, [pestana, texto, recarga])

  async function accion(producto: ProductoAdmin, nombreAccion: string) {
    setError(null)
    setAviso(null)
    try {
      await pedir(`/api/admin/productos/${producto.id}/${nombreAccion}/`, { metodo: 'POST' })
      setAviso(`«${producto.nombre}»: ${mensajeAccion(nombreAccion)}.`)
      setConfirmando(null)
      setRecarga((n) => n + 1)
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos completar la acción.')
    }
  }

  async function borrarDefinitivamente(producto: ProductoAdmin) {
    setError(null)
    try {
      await pedir(`/api/admin/papelera/${producto.id}/`, { metodo: 'DELETE' })
      setAviso(`«${producto.nombre}» se borró definitivamente.`)
      setConfirmando(null)
      setRecarga((n) => n + 1)
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos borrar el producto.')
    }
  }

  function alternarElegido(id: number) {
    setElegidos((actuales) => (actuales.includes(id) ? actuales.filter((x) => x !== id) : [...actuales, id]))
  }

  async function exportar(todos: boolean) {
    setError(null)
    setAviso(null)
    setExportando(true)
    try {
      await descargarArchivo(
        '/api/admin/exportar-pdf/',
        todos ? { todos: true, portada: conPortada } : { ids: elegidos, portada: conPortada },
        'catalogo-sel.pdf',
      )
      setAviso(todos ? 'Se generó el PDF con todos los publicados.' : `Se generó el PDF con ${elegidos.length} producto(s).`)
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos generar el PDF. Probá de nuevo.')
    } finally {
      setExportando(false)
    }
  }

  return (
    <AdminLayout>
      <div className="panel-titulo">
        <h1>Productos</h1>
        {pestana !== 'papelera' && (
          <Link to="/admin/productos/nuevo" className="boton boton--principal">
            + Agregar producto
          </Link>
        )}
      </div>

      <section className="panel-tarjeta" aria-label="Listado de productos">
      <div className="admin-barra">
        <div role="tablist" aria-label="Filtrar productos" className="admin-pestanas">
          {PESTANAS.map((p) => (
            <button
              key={p.id}
              type="button"
              role="tab"
              aria-selected={pestana === p.id}
              className={pestana === p.id ? 'admin-pestana admin-pestana--activa' : 'admin-pestana'}
              onClick={() => {
                setPestana(p.id)
                setProductos(null)
                setConfirmando(null)
              }}
            >
              {p.texto}
            </button>
          ))}
        </div>
        {pestana !== 'papelera' && (
          <div className="campo admin-buscador">
            <label htmlFor="buscar-producto">Buscar por nombre o marca</label>
            <input
              id="buscar-producto"
              type="search"
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              placeholder="Ej.: cloro"
            />
          </div>
        )}
      </div>

      {permiteExportar && (
        <div className="admin-exportar" role="group" aria-label="Exportar catálogo en PDF">
          <label className="admin-check">
            <input type="checkbox" checked={conPortada} onChange={(e) => setConPortada(e.target.checked)} />
            Incluir portada de servicios
          </label>
          <button
            type="button"
            className="boton boton--secundario"
            disabled={exportando || elegidos.length === 0}
            onClick={() => void exportar(false)}
          >
            Exportar seleccionados ({elegidos.length})
          </button>
          <button
            type="button"
            className="boton boton--principal"
            disabled={exportando || !hayPublicados}
            onClick={() => void exportar(true)}
          >
            {exportando ? 'Generando PDF…' : 'Exportar todos los publicados'}
          </button>
        </div>
      )}

      {aviso && (
        <p className="aviso" role="status">
          {aviso}
        </p>
      )}
      {error && (
        <p className="alerta" role="alert">
          {error}
        </p>
      )}

      {productos === null && !error && <p className="estado" role="status">Cargando productos…</p>}

      {productos !== null && productos.length === 0 && (
        <div className="panel-vacio">
          <svg width="72" height="72" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
            <path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5v-9Zm0 0L12 12l9-4.5M12 12v9" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
          </svg>
          <h2>{pestana === 'papelera' ? 'La papelera está vacía' : 'Todavía no hay productos en esta lista'}</h2>
          <p>
            {pestana === 'papelera'
              ? 'Los productos que mandes a la papelera aparecen acá.'
              : 'Usá «Agregar producto» para cargar el primero.'}
          </p>
        </div>
      )}

      {productos !== null && productos.length > 0 && (
        <div className="admin-tabla-contenedor">
          <table className="admin-tabla">
            <caption className="sr-solo">Lista de productos</caption>
            <thead>
              <tr>
                {permiteExportar && <th scope="col"><span aria-hidden="true">Selección</span><span className="sr-solo">Selección para PDF</span></th>}
                <th scope="col">Foto</th>
                <th scope="col">Producto</th>
                <th scope="col">Precio de lista</th>
                <th scope="col">En efectivo</th>
                <th scope="col">Oferta</th>
                <th scope="col">Estado</th>
                <th scope="col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {productos.map((p) => {
                const confirmaEliminar = confirmando?.id === p.id && confirmando.accion === 'eliminar'
                const confirmaDefinitivo = confirmando?.id === p.id && confirmando.accion === 'definitivo'
                return (
                  <tr key={p.id}>
                    {permiteExportar && (
                      <td data-etiqueta="Incluir en PDF" className="admin-celda-seleccion">
                        {p.estado === 'publicado' && (
                          <input
                            type="checkbox"
                            checked={elegidos.includes(p.id)}
                            onChange={() => alternarElegido(p.id)}
                            aria-label={`Incluir ${p.nombre} en el PDF`}
                          />
                        )}
                      </td>
                    )}
                    <td className="admin-celda-foto">
                      <img className="admin-miniatura" src={p.foto_url} alt="" width="64" height="64" loading="lazy" />
                    </td>
                    <td className="admin-celda-producto">
                      <strong>{p.nombre}</strong>
                      <br />
                      <span className="admin-secundario">{p.presentacion}</span>
                    </td>
                    <td data-etiqueta="Precio de lista">{pesos(p.precio_lista)}</td>
                    <td data-etiqueta="En efectivo">{p.precio_efectivo === null ? '—' : pesos(p.precio_efectivo)}</td>
                    <td data-etiqueta="Oferta">{p.en_oferta ? 'Sí' : 'No'}</td>
                    <td data-etiqueta="Estado">
                      <span className={`admin-estado admin-estado--${p.estado}`}>{ETIQUETA_ESTADO[p.estado]}</span>
                    </td>
                    <td className="admin-celda-acciones">
                      {confirmaEliminar && (
                        <div className="admin-confirmar" role="group" aria-label={`Confirmar eliminar ${p.nombre}`}>
                          <span>¿Mandar «{p.nombre}» a la papelera?</span>
                          <button type="button" className="boton boton--principal" onClick={() => void accion(p, 'eliminar')}>
                            Sí, eliminar
                          </button>
                          <button type="button" className="boton boton--secundario" onClick={() => setConfirmando(null)}>
                            Cancelar
                          </button>
                        </div>
                      )}
                      {confirmaDefinitivo && (
                        <div className="admin-confirmar" role="group" aria-label={`Confirmar borrar ${p.nombre}`}>
                          <span>¿Borrar «{p.nombre}» para siempre? No se puede deshacer.</span>
                          <button type="button" className="boton boton--principal" onClick={() => void borrarDefinitivamente(p)}>
                            Sí, borrar
                          </button>
                          <button type="button" className="boton boton--secundario" onClick={() => setConfirmando(null)}>
                            Cancelar
                          </button>
                        </div>
                      )}
                      {!confirmaEliminar && !confirmaDefinitivo && pestana !== 'papelera' && (
                        <div className="admin-acciones">
                          <Link className="boton boton--secundario boton--editar" to={`/admin/productos/${p.id}`} aria-label={`Editar ${p.nombre}`}>
                            Editar
                          </Link>
                          {p.estado === 'publicado' && (
                            <button type="button" className="boton boton--secundario boton--pausar" aria-label={`Pausar ${p.nombre}`} onClick={() => void accion(p, 'pausar')}>
                              Pausar
                            </button>
                          )}
                          {p.estado !== 'publicado' && (
                            <button type="button" className="boton boton--secundario" aria-label={`Publicar ${p.nombre}`} onClick={() => void accion(p, 'publicar')}>
                              Publicar
                            </button>
                          )}

                          <button type="button" className="boton boton--secundario boton--eliminar" aria-label={`Mandar ${p.nombre} a la papelera`} onClick={() => setConfirmando({ id: p.id, accion: 'eliminar' })}>
                            Eliminar
                          </button>
                        </div>
                      )}
                      {!confirmaEliminar && !confirmaDefinitivo && pestana === 'papelera' && (
                        <div className="admin-acciones">
                          <button type="button" className="boton boton--secundario" aria-label={`Restaurar ${p.nombre}`} onClick={() => void accion(p, 'restaurar')}>
                            Restaurar
                          </button>
                          <button type="button" className="boton boton--texto" aria-label={`Borrar ${p.nombre} para siempre`} onClick={() => setConfirmando({ id: p.id, accion: 'definitivo' })}>
                            Borrar para siempre
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
      </section>
    </AdminLayout>
  )
}

function mensajeAccion(accion: string): string {
  const textos: Record<string, string> = {
    pausar: 'quedó pausado',
    borrador: 'quedó como borrador',
    publicar: 'quedó publicado',
    eliminar: 'fue a la papelera',
    restaurar: 'volvió a la lista, pausado',
  }
  return textos[accion] ?? 'se actualizó'
}
