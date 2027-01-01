import { useEffect, useRef, useState } from 'react'
import { enlaceConsultaProductos } from '../config/contacto'
import { pedir } from '../api/cliente'

export interface Producto {
  id: number
  nombre: string
  presentacion: string
  imagen: string
  precioLista: number
  precioEfectivo?: number
  enOferta?: boolean
  marca?: string
  descripcion?: string
}

interface ProductoApi {
  id: number
  nombre: string
  presentacion: string
  marca: string
  descripcion: string
  foto_url: string
  precio_lista: number
  precio_efectivo: number | null
  en_oferta: boolean
}

function desdeApi(p: ProductoApi): Producto {
  return {
    id: p.id,
    nombre: p.nombre,
    presentacion: p.presentacion,
    imagen: p.foto_url,
    precioLista: p.precio_lista,
    precioEfectivo: p.precio_efectivo ?? undefined,
    enOferta: p.en_oferta,
    marca: p.marca || undefined,
    descripcion: p.descripcion || undefined,
  }
}

export function formatearPesos(monto: number): string {
  return `$${monto.toLocaleString('es-AR')}`
}

function etiquetaProducto(producto: Producto): string {
  const marca = producto.marca ? `${producto.marca} ` : ''
  return `${marca}${producto.nombre} (${producto.presentacion})`
}

type Cantidades = Record<string, number>

function textoUnidades(cantidad: number): string {
  return cantidad === 1 ? '1 unidad' : `${cantidad} unidades`
}


export function CarruselProductos() {
  const pista = useRef<HTMLUListElement>(null)
  // Las flechas siempre están visibles; se desactivan cuando no hay nada para mover hacia ese lado.
  const [puedeAtras, setPuedeAtras] = useState(false)
  const [puedeAdelante, setPuedeAdelante] = useState(false)
  // Cantidad por producto. Un producto está elegido si su cantidad es mayor a 0.
  const [cantidades, setCantidades] = useState<Cantidades>({})
  const elegidos = Object.keys(cantidades).filter((n) => cantidades[n] > 0)
  const [modalAbierto, setModalAbierto] = useState(false)
  // El modal de "seguir eligiendo" aparece solo una vez, al elegir el primer producto.
  const [modalVisto, setModalVisto] = useState(false)

  const [productos, setProductos] = useState<Producto[]>([])
  const [carga, setCarga] = useState<'cargando' | 'listo' | 'error'>('cargando')

  useEffect(() => {
    let activo = true
    pedir<ProductoApi[]>('/api/publico/productos/')
      .then((datos) => {
        if (activo) {
          setProductos((datos ?? []).map(desdeApi))
          setCarga('listo')
        }
      })
      .catch(() => {
        if (activo) setCarga('error')
      })
    return () => {
      activo = false
    }
  }, [])

  const seleccionados = productos.filter((p) => elegidos.includes(String(p.id)))
  // Contador del botón "Mi consulta": suma las unidades de todos los productos elegidos.
  const totalUnidades = elegidos.reduce((suma, n) => suma + cantidades[n], 0)

  function alternar(nombre: string) {
    const agrega = !elegidos.includes(nombre)
    setCantidades((actual) => {
      const copia = { ...actual }
      if (copia[nombre]) delete copia[nombre]
      else copia[nombre] = 1
      return copia
    })
    if (agrega && !modalVisto) {
      setModalAbierto(true)
      setModalVisto(true)
    }
  }

  function cambiarCantidad(nombre: string, cambio: number) {
    setCantidades((actual) => ({
      ...actual,
      [nombre]: Math.min(99, Math.max(1, (actual[nombre] ?? 1) + cambio)),
    }))
  }

  function quitar(nombre: string) {
    const restantes = elegidos.filter((n) => n !== nombre)
    setCantidades((actual) => {
      const copia = { ...actual }
      delete copia[nombre]
      return copia
    })
    if (restantes.length === 0) setModalAbierto(false)
  }

  // Escape cierra el modal, como se espera de un cuadro de diálogo.
  useEffect(() => {
    if (!modalAbierto) return
    function alPresionar(evento: KeyboardEvent) {
      if (evento.key === 'Escape') setModalAbierto(false)
    }
    window.addEventListener('keydown', alPresionar)
    return () => window.removeEventListener('keydown', alPresionar)
  }, [modalAbierto])

  useEffect(() => {
    const el = pista.current
    if (!el) return
    function actualizar() {
      if (!el) return
      const maximo = el.scrollWidth - el.clientWidth
      setPuedeAtras(el.scrollLeft > 2)
      setPuedeAdelante(el.scrollLeft < maximo - 2)
    }
    actualizar()
    el.addEventListener('scroll', actualizar, { passive: true })
    window.addEventListener('resize', actualizar)
    const observador = new ResizeObserver(actualizar)
    observador.observe(el)
    return () => {
      el.removeEventListener('scroll', actualizar)
      window.removeEventListener('resize', actualizar)
      observador.disconnect()
    }
  }, [productos])

  function desplazar(sentido: 1 | -1) {
    const el = pista.current
    if (!el) return
    const reducido = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    el.scrollBy({ left: sentido * el.clientWidth * 0.8, behavior: reducido ? 'auto' : 'smooth' })
  }

  return (
    <section className="productos" id="productos" aria-labelledby="titulo-productos">
      <div className="productos__cabecera">
        <h2 id="titulo-productos">Productos para tu pileta</h2>

      </div>

      <div className="productos__mak">
        <p className="productos__mak-texto">
          Trabajamos con <strong>productos MAK</strong>
        </p>
        <img className="productos__mak-botellas" src="/img/SEL_MAK.webp" alt="" width="900" height="560" loading="lazy" />
      </div>

      <div className="productos__guia">
        <p>Elegí los productos y consultá por WhatsApp.</p>
        <div className="productos__acciones">
          <button
            type="button"
            className={seleccionados.length > 0 ? 'boton boton--principal productos__contador' : 'boton boton--principal productos__contador productos__contador--oculto'}
            onClick={() => setModalAbierto(true)}
          >
            Mi consulta ({totalUnidades})
          </button>
        </div>
      </div>

      {carga === 'cargando' && <p className="estado" role="status">Cargando productos…</p>}
      {carga === 'error' && (
        <p className="alerta" role="alert">
          No pudimos cargar los productos. Probá de nuevo más tarde.
        </p>
      )}
      {carga === 'listo' && productos.length === 0 && (
        <p className="estado-vacio">Pronto vas a encontrar acá los productos disponibles.</p>
      )}
      <div className="productos__carrusel">
      {puedeAtras && (
        <button type="button" className="productos__lateral productos__lateral--anterior" aria-label="Ver productos anteriores" onClick={() => desplazar(-1)}>
          <span aria-hidden="true">‹</span>
        </button>
      )}
      {puedeAdelante && (
        <button type="button" className="productos__lateral productos__lateral--siguiente" aria-label="Ver productos siguientes" onClick={() => desplazar(1)}>
          <span aria-hidden="true">›</span>
        </button>
      )}
      <ul className="productos__pista" ref={pista} tabIndex={0} aria-label="Lista de productos, se desplaza con las flechas">
        {productos.map((producto) => {
          const clave = String(producto.id)
          const elegido = elegidos.includes(clave)
          const clases = ['producto', producto.enOferta ? 'producto--oferta' : '', elegido ? 'producto--elegido' : '']
            .filter(Boolean)
            .join(' ')
          return (
            <li key={producto.id} className={clases} onClick={() => alternar(clave)}>
              <div className="producto__imagen">
                {producto.enOferta && <span className="producto__marca">OFERTA</span>}
                <img src={producto.imagen} alt="" loading="lazy" width="480" height="320" />
              </div>
              <div className="producto__datos">
                {producto.marca && <p className="producto__brand">{producto.marca}</p>}
                <h3>{producto.nombre}</h3>
                <p className="producto__presentacion">{producto.presentacion}</p>
                {producto.descripcion && <p className="producto__descripcion">{producto.descripcion}</p>}
                <dl className="producto__precios">
                  <div>
                    <dt>Precio de lista</dt>
                    <dd>{formatearPesos(producto.precioLista)}</dd>
                  </div>
                  {producto.precioEfectivo !== undefined && (
                    <>
                      <div className="producto__descuento">
                        <dt>Descuento</dt>
                        <dd>−{formatearPesos(producto.precioLista - producto.precioEfectivo)}</dd>
                      </div>
                      <div className="producto__efectivo">
                        <dt>Precio en efectivo</dt>
                        <dd>{formatearPesos(producto.precioEfectivo)}</dd>
                      </div>
                    </>
                  )}
                </dl>
                <div className="producto__elegir" aria-hidden="true">
                  <span className="producto__casilla">{elegido ? '✓' : ''}</span>
                  <span>{elegido ? `Elegido · ${textoUnidades(cantidades[clave])}` : 'Elegir para consultar'}</span>
                </div>
                <input
                  type="checkbox"
                  className="sr-solo"
                  aria-label={`Elegir ${producto.nombre} para consultar`}
                  checked={elegido}
                  onChange={() => alternar(clave)}
                  onClick={(e) => e.stopPropagation()}
                />
              </div>
            </li>
          )
        })}
      </ul>
      </div>

      {modalAbierto && (
        <div className="modal__fondo" onClick={() => setModalAbierto(false)}>
          <div
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="titulo-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal__cabecera">
              <h3 id="titulo-modal">
                {seleccionados.length === 1 ? 'Elegiste 1 producto' : `Elegiste ${seleccionados.length} productos`}
              </h3>
              <button
                type="button"
                className="boton boton--texto modal__vaciar"
                onClick={() => {
                  setCantidades({})
                  setModalAbierto(false)
                }}
              >
                Vaciar todo
              </button>
            </div>
            <ul className="modal__lista">
              {seleccionados.map((p) => (
                <li key={p.id}>
                  <span className="modal__nombre">{etiquetaProducto(p)}</span>
                  <div className="modal__cantidad" role="group" aria-label={`Cantidad de ${etiquetaProducto(p)}`}>
                    <button
                      type="button"
                      className="modal__paso"
                      aria-label={`Quitar una unidad de ${etiquetaProducto(p)}`}
                      disabled={cantidades[String(p.id)] <= 1}
                      onClick={() => cambiarCantidad(String(p.id), -1)}
                    >
                      −
                    </button>
                    <span className="modal__numero" aria-live="polite">
                      {cantidades[String(p.id)]}
                    </span>
                    <button
                      type="button"
                      className="modal__paso"
                      aria-label={`Agregar una unidad de ${etiquetaProducto(p)}`}
                      onClick={() => cambiarCantidad(String(p.id), 1)}
                    >
                      +
                    </button>
                  </div>
                  <button
                    type="button"
                    className="boton boton--texto modal__quitar"
                    aria-label={`Quitar ${etiquetaProducto(p)} de la consulta`}
                    onClick={() => quitar(String(p.id))}
                  >
                    Quitar
                  </button>
                </li>
              ))}
            </ul>
            <p>Podés agregar más productos o enviar la consulta ya.</p>
            <div className="modal__acciones">
              <button type="button" className="boton boton--secundario" autoFocus onClick={() => setModalAbierto(false)}>
                Agregar más productos
              </button>
              <a
                className="boton boton--principal"
                href={enlaceConsultaProductos(seleccionados.map((p) => ({ etiqueta: etiquetaProducto(p), cantidad: cantidades[String(p.id)] })))}
                target="_blank"
                rel="noopener noreferrer"
              >
                Enviar consulta ya
              </a>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
