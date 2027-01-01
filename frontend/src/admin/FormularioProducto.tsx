import { useEffect, useRef, useState, type DragEvent, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ErrorApi, pedir } from '../api/cliente'
import { AdminLayout } from './AdminLayout'
import { pesos, type ProductoAdmin } from './tipos'

interface Sugerencia {
  campo: 'efectivo' | 'lista'
  sugerido: string
  opciones: number[]
}

const FORMATOS = ['image/jpeg', 'image/png', 'image/webp']
const TAMANO_MAXIMO = 5 * 1024 * 1024

export function FormularioProducto() {
  const { id } = useParams()
  const editando = Boolean(id)
  const navigate = useNavigate()

  const [cargando, setCargando] = useState(editando)
  const [nombre, setNombre] = useState('')
  const [presentacion, setPresentacion] = useState('')
  const [marca, setMarca] = useState('')
  const [descripcion, setDescripcion] = useState('')
  const [precioLista, setPrecioLista] = useState('')
  const [tieneEfectivo, setTieneEfectivo] = useState(false)
  const [precioEfectivo, setPrecioEfectivo] = useState('')
  const [enOferta, setEnOferta] = useState(false)
  const [fotoActual, setFotoActual] = useState<string | null>(null)
  const [fotoNueva, setFotoNueva] = useState<File | null>(null)
  const [vistaPrevia, setVistaPrevia] = useState<string | null>(null)
  const [sugerencia, setSugerencia] = useState<Sugerencia | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [errorFoto, setErrorFoto] = useState<string | null>(null)
  const [recalcular, setRecalcular] = useState(0)
  const inputFoto = useRef<HTMLInputElement>(null)

  // Carga del producto al editar.
  useEffect(() => {
    if (!editando) return
    let activo = true
    pedir<ProductoAdmin>(`/api/admin/productos/${id}/`)
      .then((p) => {
        if (!activo || !p) return
        setNombre(p.nombre)
        setPresentacion(p.presentacion)
        setMarca(p.marca)
        setDescripcion(p.descripcion)
        setPrecioLista(String(p.precio_lista))
        setTieneEfectivo(p.precio_efectivo !== null)
        setPrecioEfectivo(p.precio_efectivo === null ? '' : String(p.precio_efectivo))
        setEnOferta(p.en_oferta)
        setFotoActual(p.foto_url)
      })
      .catch((e) => activo && setError(e instanceof ErrorApi ? e.message : 'No pudimos cargar el producto.'))
      .finally(() => activo && setCargando(false))
    return () => {
      activo = false
    }
  }, [editando, id])

  // Vista previa de la foto elegida.
  useEffect(() => {
    if (!fotoNueva) {
      setVistaPrevia(null)
      return
    }
    const url = URL.createObjectURL(fotoNueva)
    setVistaPrevia(url)
    return () => URL.revokeObjectURL(url)
  }, [fotoNueva])

  // Sugerencia de precio: la pide a la API según lo que ya esté cargado.
  useEffect(() => {
    if (!tieneEfectivo) {
      setSugerencia(null)
      return
    }
    const lista = Number(precioLista)
    const efectivo = Number(precioEfectivo)
    let consulta: string | null = null
    if (precioEfectivo.trim() === '' && lista > 0) consulta = `lista=${lista}`
    else if (precioLista.trim() === '' && efectivo > 0) consulta = `efectivo=${efectivo}`
    if (!consulta) {
      setSugerencia(null)
      return
    }
    let activo = true
    const espera = window.setTimeout(() => {
      pedir<Sugerencia>(`/api/admin/precios/sugerir/?${consulta}`)
        .then((s) => activo && setSugerencia(s))
        .catch(() => activo && setSugerencia(null))
    }, 350)
    return () => {
      activo = false
      window.clearTimeout(espera)
    }
  }, [precioLista, precioEfectivo, tieneEfectivo, recalcular])

  function elegirFoto(archivo: File | undefined) {
    setErrorFoto(null)
    if (!archivo) return
    if (!FORMATOS.includes(archivo.type)) {
      setErrorFoto('Formato no permitido. Usá JPG, PNG o WebP.')
      return
    }
    if (archivo.size > TAMANO_MAXIMO) {
      setErrorFoto('La foto supera el tamaño máximo de 5 MB.')
      return
    }
    setFotoNueva(archivo)
  }

  async function guardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    if (!nombre.trim() || !presentacion.trim() || !precioLista.trim()) {
      setError('Completá el nombre, la presentación y el precio de lista.')
      return
    }
    if (!editando && !fotoNueva) {
      setError('Cargá una foto del producto.')
      return
    }
    const datos = new FormData()
    datos.append('nombre', nombre.trim())
    datos.append('presentacion', presentacion.trim())
    datos.append('marca', marca.trim())
    datos.append('descripcion', descripcion.trim())
    datos.append('precio_lista', precioLista.trim())
    datos.append('precio_efectivo', tieneEfectivo ? precioEfectivo.trim() : '')
    datos.append('en_oferta', enOferta ? 'true' : 'false')
    if (fotoNueva) datos.append('foto', fotoNueva)

    setEnviando(true)
    try {
      if (editando) {
        await pedir(`/api/admin/productos/${id}/`, { metodo: 'PATCH', cuerpo: datos })
      } else {
        await pedir('/api/admin/productos/', { metodo: 'POST', cuerpo: datos })
      }
      navigate('/admin', { state: { mensaje: editando ? 'Producto guardado.' : 'Producto guardado y publicado.' } })
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos guardar el producto. Intentá de nuevo.')
    } finally {
      setEnviando(false)
    }
  }

  const listaNumero = Number(precioLista)
  const efectivoNumero = Number(precioEfectivo)
  const ahorroAprox = tieneEfectivo && listaNumero > 0 && efectivoNumero > 0 && efectivoNumero < listaNumero
    ? listaNumero - efectivoNumero
    : null

  function alSoltarFoto(evento: DragEvent<HTMLDivElement>) {
    evento.preventDefault()
    elegirFoto(evento.dataTransfer.files?.[0])
  }

  const fotoVisible = vistaPrevia ?? fotoActual

  return (
    <AdminLayout>
      <div className="panel-titulo">
        <h1>{editando ? 'Editar producto' : 'Agregar producto'}</h1>
        <Link to="/admin" className="boton boton--secundario">
          Volver al listado
        </Link>
      </div>

      {cargando && <p className="estado" role="status">Cargando producto…</p>}

      {!cargando && (
        <form onSubmit={guardar} noValidate className="panel-tarjeta prod-form" aria-label={editando ? 'Editar producto' : 'Agregar producto'}>
          {error && (
            <p className="alerta prod-form__aviso" role="alert">
              {error}
            </p>
          )}

          <div className="prod-form__columnas">
            <section className="prod-seccion" aria-labelledby="prod-datos">
              <h2 id="prod-datos" className="prod-seccion__titulo">
                <IconoCaja /> Datos del producto
              </h2>
              <div className="campo">
                <label htmlFor="p-nombre">Nombre</label>
                <input id="p-nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} placeholder="Ej.: Alguicida" maxLength={120} required />
              </div>
              <div className="prod-form__fila">
                <div className="campo">
                  <label htmlFor="p-presentacion">Presentación</label>
                  <input id="p-presentacion" value={presentacion} onChange={(e) => setPresentacion(e.target.value)} placeholder="Ej.: 1 litro" maxLength={120} required />
                </div>
                <div className="campo">
                  <label htmlFor="p-marca">Marca (opcional)</label>
                  <input id="p-marca" value={marca} onChange={(e) => setMarca(e.target.value)} placeholder="Ej.: MAK" maxLength={80} />
                </div>
              </div>
              <div className="campo">
                <label htmlFor="p-descripcion">Descripción (opcional)</label>
                <textarea id="p-descripcion" value={descripcion} onChange={(e) => setDescripcion(e.target.value)} placeholder="Escribí una breve descripción" maxLength={500} rows={4} />
              </div>
            </section>

            <section className="prod-seccion" aria-labelledby="prod-foto">
              <h2 id="prod-foto" className="prod-seccion__titulo">
                <IconoImagen /> Foto del producto
              </h2>
              <div
                className={fotoVisible ? 'prod-drop prod-drop--con-foto' : 'prod-drop'}
                onDragOver={(e) => e.preventDefault()}
                onDrop={alSoltarFoto}
              >
                {fotoVisible ? (
                  <img className="prod-drop__vista" src={fotoVisible} alt="Vista previa de la foto del producto" />
                ) : (
                  <>
                    <IconoGaleria />
                    <p className="prod-drop__titulo">Arrastrá una foto acá</p>
                  </>
                )}
                <label htmlFor="p-foto" className="boton boton--secundario prod-drop__boton">
                  <IconoSubir /> {fotoVisible ? 'Cambiar foto' : 'Elegir foto'}
                </label>
                <input
                  id="p-foto"
                  ref={inputFoto}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-solo"
                  onChange={(e) => elegirFoto(e.target.files?.[0])}
                />
                <p className="prod-drop__ayuda">JPG, PNG o WebP · Máximo 5 MB<br />Mínimo 600 px por lado</p>
              </div>
              {errorFoto && (
                <p className="alerta" role="alert">
                  {errorFoto}
                </p>
              )}
            </section>
          </div>

          <section className="prod-seccion prod-seccion--ancha" aria-labelledby="prod-precios">
            <h2 id="prod-precios" className="prod-seccion__titulo">
              <IconoEtiqueta /> Precios
            </h2>
            <div className="prod-form__fila prod-form__fila--precios">
              <div className="campo">
                <label htmlFor="p-lista">Precio de lista</label>
                <div className="prod-moneda">
                  <span aria-hidden="true">$</span>
                  <input id="p-lista" inputMode="numeric" value={precioLista} onChange={(e) => setPrecioLista(e.target.value.replace(/\D/g, ''))} placeholder="0" required />
                </div>
              </div>
              <label className="prod-switch">
                <input type="checkbox" role="switch" checked={tieneEfectivo} onChange={(e) => setTieneEfectivo(e.target.checked)} />
                <span className="prod-switch__pista" aria-hidden="true" />
                Tiene precio en efectivo
              </label>
              <label className="prod-switch">
                <input type="checkbox" role="switch" checked={enOferta} onChange={(e) => setEnOferta(e.target.checked)} />
                <span className="prod-switch__pista" aria-hidden="true" />
                Marcar como oferta
              </label>
            </div>

            {tieneEfectivo && (
              <div className="prod-form__fila prod-form__fila--precios">
                <div className="campo">
                  <label htmlFor="p-efectivo">Precio en efectivo</label>
                  <div className="prod-moneda">
                    <span aria-hidden="true">$</span>
                    <input id="p-efectivo" inputMode="numeric" value={precioEfectivo} onChange={(e) => setPrecioEfectivo(e.target.value.replace(/\D/g, ''))} placeholder="0" />
                  </div>
                </div>
              </div>
            )}

            {tieneEfectivo && sugerencia && (
              <div className="admin-sugerencia" role="region" aria-label="Sugerencia de precio">
                <p>
                  Sugerido en {sugerencia.campo === 'efectivo' ? 'efectivo' : 'lista'}:{' '}
                  <strong>{pesos(Math.round(Number(sugerencia.sugerido)))}</strong>{' '}
                  <span className="admin-secundario">(25 % de referencia)</span>
                </p>
                <p className="admin-secundario">Elegí un importe redondeado o escribí el tuyo:</p>
                <div className="admin-opciones">
                  {sugerencia.opciones.map((op) => (
                    <button
                      key={op}
                      type="button"
                      className="boton boton--secundario"
                      onClick={() => (sugerencia.campo === 'efectivo' ? setPrecioEfectivo(String(op)) : setPrecioLista(String(op)))}
                    >
                      {pesos(op)}
                    </button>
                  ))}
                  <button type="button" className="boton boton--texto" onClick={() => setRecalcular((n) => n + 1)}>
                    Calcular de nuevo
                  </button>
                </div>
              </div>
            )}

            {ahorroAprox !== null && (
              <p className="admin-ahorro">
                El cliente ahorra <strong>{pesos(ahorroAprox)}</strong> pagando en efectivo.
              </p>
            )}
          </section>

          <div className="prod-form__pie">
            <Link to="/admin" className="boton boton--secundario prod-form__cancelar">
              Cancelar
            </Link>
            <button type="submit" className="boton boton--principal prod-form__guardar" disabled={enviando}>
              <IconoCheck /> {enviando ? 'Guardando…' : 'Guardar producto'}
            </button>
          </div>
        </form>
      )}
    </AdminLayout>
  )
}

function Icono({ children }: { children: React.ReactNode }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {children}
    </svg>
  )
}

function IconoCaja() {
  return <Icono><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5v-9Zm0 0L12 12l9-4.5M12 12v9" /></Icono>
}

function IconoImagen() {
  return <Icono><rect x="3" y="4" width="18" height="16" rx="2" /><path d="m4 17 5-5 4 4 2-2 5 5" /><circle cx="15" cy="9" r="1.5" /></Icono>
}

function IconoGaleria() {
  return (
    <svg width="96" height="80" viewBox="0 0 96 80" fill="none" aria-hidden="true" focusable="false">
      <rect x="18" y="8" width="54" height="40" rx="5" stroke="#0050c8" strokeWidth="2.5" fill="#fff" />
      <rect x="6" y="18" width="54" height="40" rx="5" stroke="#0050c8" strokeWidth="2.5" fill="#fff" />
      <path d="m12 50 14-14 10 10 6-6 12 10" stroke="#0050c8" strokeWidth="2.5" strokeLinejoin="round" />
      <circle cx="70" cy="58" r="11" fill="#0050c8" />
      <path d="M70 52v12M64 58h12" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  )
}

function IconoSubir() {
  return <Icono><path d="M12 16V4M7 9l5-5 5 5M4 20h16" /></Icono>
}

function IconoEtiqueta() {
  return <Icono><path d="M3 12V4h8l10 10-8 8L3 12Z" /><circle cx="7.5" cy="8.5" r="1.3" /></Icono>
}

function IconoCheck() {
  return <Icono><path d="m5 12 4 4 10-10" /></Icono>
}
