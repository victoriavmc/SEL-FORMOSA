import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ErrorApi, pedir } from '../api/cliente'
import { AccesoLayout } from '../componentes/AccesoLayout'
import { PANEL_POR_ROL, useSesion } from '../auth/contextoSesion'

// Cambio de contraseña propio. Con contraseña temporal es obligatorio antes de seguir.
export function CambiarClave() {
  const { usuario, salir } = useSesion()
  const obligatorio = Boolean(usuario?.must_change_password)
  const [actual, setActual] = useState('')
  const [nueva, setNueva] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const [ver, setVer] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [confirmandoAyuda, setConfirmandoAyuda] = useState(false)
  const [enviandoAyuda, setEnviandoAyuda] = useState(false)
  const [avisoAyuda, setAvisoAyuda] = useState<string | null>(null)
  const [modalTipo, setModalTipo] = useState<'correo' | 'whatsapp' | null>(null)

  async function enviarAyuda() {
    setAvisoAyuda(null)
    setEnviandoAyuda(true)
    try {
      await pedir('/api/auth/contactar-administracion/', { metodo: 'POST', cuerpo: {} })
      setConfirmandoAyuda(false)
      setModalTipo('correo')
    } catch (e) {
      setAvisoAyuda(e instanceof ErrorApi ? e.message : 'No pudimos enviar el correo. Probá de nuevo.')
    } finally {
      setEnviandoAyuda(false)
    }
  }

  const nombreAyuda = usuario?.nombre || 'Hola'
  const navegar = useNavigate()
  const esAdministracion = usuario?.rol === 'recuperacion'

  // La administración, si se olvidó la contraseña, recibe un código en su correo.
  async function enviarCodigo() {
    setError(null)
    setEnviando(true)
    try {
      await pedir('/api/auth/codigo/pedir/', { metodo: 'POST', cuerpo: { email: usuario?.email ?? '' } })
      navegar('/codigo-acceso', { state: { correo: usuario?.email ?? '', enviado: true } })
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos enviar el código. Intentá de nuevo.')
    } finally {
      setEnviando(false)
    }
  }
  // Número de la administración para WhatsApp (con código de país). Se configura en .env.local.
  const WHATSAPP_ADMIN: string = import.meta.env.VITE_WHATSAPP_ADMIN || '5490000000000'

  function avisarPorWhatsApp() {
    const texto = `Hola, soy ${nombreAyuda}. Necesito ayuda para cambiar mi contraseña del panel de SEL.`
    window.open(`https://wa.me/${WHATSAPP_ADMIN}?text=${encodeURIComponent(texto)}`, '_blank', 'noopener,noreferrer')
    setConfirmandoAyuda(false)
    setModalTipo('whatsapp')
  }

  async function guardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    if (nueva.length < 10) {
      setError('La nueva contraseña debe tener al menos 10 caracteres.')
      return
    }
    if (nueva === actual) {
      setError('La nueva contraseña tiene que ser distinta de la actual.')
      return
    }
    if (nueva !== confirmar) {
      setError('Las contraseñas no coinciden.')
      return
    }
    setEnviando(true)
    try {
      await pedir('/api/auth/cambiar-clave/', { metodo: 'POST', cuerpo: { actual, nueva, confirmar } })
      // El servidor cerró la sesión: se vuelve a ingresar con la contraseña nueva.
      await salir()
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos cambiar la contraseña. Intentá de nuevo.')
    } finally {
      setEnviando(false)
      setActual('')
      setNueva('')
      setConfirmar('')
    }
  }

  return (
    <AccesoLayout>
      {!obligatorio && usuario?.rol && (
        <div className="acceso__cabecera">
          <Link to={PANEL_POR_ROL[usuario.rol]} className="volver-flecha" aria-label="Volver al panel">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M19 12H5" />
              <path d="M12 19l-7-7 7-7" />
            </svg>
          </Link>
        </div>
      )}
      <h1 id="titulo-cambio">{obligatorio ? 'Cambiá tu contraseña' : 'Cambiar mi contraseña'}</h1>
      {obligatorio ? (
        <p className="cambio-clave__aviso" role="status">
          Por seguridad, debés establecer una nueva contraseña antes de continuar.
        </p>
      ) : (
        <p className="texto-apoyo">Elegí una contraseña nueva. Al guardarla, vas a tener que volver a ingresar.</p>
      )}
      <form onSubmit={guardar} noValidate className="formulario" aria-labelledby="titulo-cambio">
        {error && (
          <p className="alerta" role="alert">
            {error}
          </p>
        )}
        <div className="campo">
          <label htmlFor="clave-actual">{obligatorio ? 'Contraseña temporal' : 'Contraseña actual'}</label>
          <input id="clave-actual" name="actual" type={ver ? 'text' : 'password'} autoComplete="current-password" value={actual} onChange={(e) => setActual(e.target.value)} disabled={enviando} required />
        </div>
        <div className="campo">
          <label htmlFor="clave-nueva">Nueva contraseña</label>
          <input id="clave-nueva" name="nueva" type={ver ? 'text' : 'password'} autoComplete="new-password" value={nueva} onChange={(e) => setNueva(e.target.value)} disabled={enviando} required aria-describedby="ayuda-clave" />
          <span id="ayuda-clave" className="campo__ayuda">Mínimo 10 caracteres. No debe ser parecida a tu correo.</span>
        </div>
        <div className="campo">
          <label htmlFor="clave-confirmar">Confirmar nueva contraseña</label>
          <input id="clave-confirmar" name="confirmar" type={ver ? 'text' : 'password'} autoComplete="new-password" value={confirmar} onChange={(e) => setConfirmar(e.target.value)} disabled={enviando} required />
        </div>
        <label className="cambio-clave__ver">
          <input type="checkbox" checked={ver} onChange={(e) => setVer(e.target.checked)} />
          Mostrar las contraseñas
        </label>
        <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
          {enviando ? 'Guardando…' : 'Guardar nueva contraseña'}
        </button>
        {esAdministracion && (
          <div className="cambio-clave__olvido">
            <p>¿Olvidaste la contraseña actual?</p>
            <button type="button" className="boton boton--secundario boton--ancho" disabled={enviando} onClick={() => void enviarCodigo()}>
              Enviar código al correo
            </button>
          </div>
        )}
      </form>

      {usuario?.rol === 'encargada' && (
      <section className="cambio-clave__ayuda" aria-labelledby="titulo-ayuda">
        <h2 id="titulo-ayuda">¿No podés cambiarla?</h2>
        {avisoAyuda && (
          <p className="alerta" role="alert">
            {avisoAyuda}
          </p>
        )}
        {confirmandoAyuda ? (
          <div role="group" aria-label="Confirmar el envío" className="cambio-clave__confirmar">
            <p>¿Estás segura? Se le va a enviar un correo a la administradora.</p>
            <div className="admin-acciones">
              <button type="button" className="boton boton--principal" disabled={enviandoAyuda} onClick={() => void enviarAyuda()}>
                {enviandoAyuda ? 'Enviando…' : 'Sí, enviar'}
              </button>
              <button type="button" className="boton boton--secundario" disabled={enviandoAyuda} onClick={() => setConfirmandoAyuda(false)}>
                No, cancelar
              </button>
            </div>
          </div>
        ) : (
          <div className="cambio-clave__botones">
            <button type="button" className="boton boton--secundario boton--ancho" onClick={() => setConfirmandoAyuda(true)}>
              Enviar correo a la administradora
            </button>
            <button type="button" className="boton boton--secundario boton--ancho" onClick={avisarPorWhatsApp}>
              Avisar por WhatsApp
            </button>
          </div>
        )}
      </section>
      )}

      {modalTipo && (
        <div className="modal-fondo" role="presentation">
          <div className="modal modal--ayuda" role="dialog" aria-modal="true" aria-labelledby="titulo-ayuda-modal">
            {/* Imagen opcional: se muestra si existe /img/modal-ayuda.webp. */}
            <img
              className="modal__imagen"
              src="/img/modal-ayuda.webp"
              alt=""
              onError={(e) => (e.currentTarget.style.display = 'none')}
            />
            <h2 id="titulo-ayuda-modal">{modalTipo === 'correo' ? 'Correo enviado' : 'WhatsApp abierto'}</h2>
            <p>Boluda, me debés una coca de vidrio.</p>
            <div className="admin-acciones">
              <button type="button" className="boton boton--principal" onClick={() => setModalTipo(null)}>
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}
    </AccesoLayout>
  )
}
