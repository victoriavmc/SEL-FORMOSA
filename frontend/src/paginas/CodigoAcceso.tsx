import { useState, type FormEvent } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ErrorApi, pedir } from '../api/cliente'
import { AccesoLayout } from '../componentes/AccesoLayout'

// Administración: pide un código por correo y lo usa para cambiar la contraseña.
export function CodigoAcceso() {
  const ubicacion = useLocation()
  const desdeCuenta = (ubicacion.state as { correo?: string; enviado?: boolean } | null) ?? null
  const [paso, setPaso] = useState<'correo' | 'cambiar' | 'listo'>(desdeCuenta?.enviado ? 'cambiar' : 'correo')
  const [correo, setCorreo] = useState(desdeCuenta?.correo ?? '')
  const [codigo, setCodigo] = useState('')
  const [nueva, setNueva] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const [ver, setVer] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [aviso, setAviso] = useState<string | null>(
    desdeCuenta?.enviado ? 'Te enviamos un código de 6 dígitos a tu correo.' : null,
  )
  const [error, setError] = useState<string | null>(null)

  async function pedirCodigo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    if (!correo.trim()) {
      setError('Escribí tu correo.')
      return
    }
    setEnviando(true)
    try {
      await pedir('/api/auth/codigo/pedir/', { metodo: 'POST', cuerpo: { email: correo.trim() } })
      setAviso('Si el correo corresponde a la administración, te enviamos un código de 6 dígitos.')
      setPaso('cambiar')
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos enviar el código. Intentá de nuevo.')
    } finally {
      setEnviando(false)
    }
  }

  async function cambiarClave(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    if (codigo.trim().length !== 6) {
      setError('El código tiene 6 dígitos.')
      return
    }
    if (nueva.length < 10) {
      setError('La nueva contraseña debe tener al menos 10 caracteres.')
      return
    }
    if (nueva !== confirmar) {
      setError('Las contraseñas no coinciden.')
      return
    }
    setEnviando(true)
    try {
      await pedir('/api/auth/codigo/confirmar/', {
        metodo: 'POST',
        cuerpo: { email: correo.trim(), codigo: codigo.trim(), password: nueva, confirmar },
      })
      setPaso('listo')
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos cambiar la contraseña. Intentá de nuevo.')
    } finally {
      setEnviando(false)
      setNueva('')
      setConfirmar('')
    }
  }

  return (
    <AccesoLayout>
      <div className="acceso__cabecera">
        <Link to="/ingresar" className="volver-flecha" aria-label="Volver al inicio de sesión">
          <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M19 12H5" />
            <path d="M12 19l-7-7 7-7" />
          </svg>
        </Link>
      </div>

      {paso === 'listo' ? (
        <>
          <h1>Contraseña cambiada</h1>
          <p className="texto-apoyo">Ya podés ingresar con tu nueva contraseña.</p>
          <p>
            <Link className="boton boton--principal" to="/ingresar">
              Ir al inicio de sesión
            </Link>
          </p>
        </>
      ) : paso === 'correo' ? (
        <form onSubmit={pedirCodigo} noValidate className="formulario" aria-labelledby="titulo-codigo">
          <h1 id="titulo-codigo">Pedir código</h1>
          <p className="texto-apoyo">Te enviamos un código de 6 dígitos a tu correo para cambiar la contraseña.</p>
          {error && (
            <p className="alerta" role="alert">
              {error}
            </p>
          )}
          <div className="campo">
            <label htmlFor="codigo-correo">Correo electrónico</label>
            <input id="codigo-correo" type="email" autoComplete="email" value={correo} onChange={(e) => setCorreo(e.target.value)} disabled={enviando} required />
          </div>
          <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
            {enviando ? 'Enviando…' : 'Enviar código'}
          </button>
        </form>
      ) : (
        <form onSubmit={cambiarClave} noValidate className="formulario" aria-labelledby="titulo-codigo">
          <h1 id="titulo-codigo">Ingresá el código</h1>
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
          <div className="campo">
            <label htmlFor="codigo-numero">Código de 6 dígitos</label>
            <input id="codigo-numero" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={codigo} onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ''))} disabled={enviando} required />
          </div>
          <div className="campo">
            <label htmlFor="codigo-nueva">Nueva contraseña</label>
            <input id="codigo-nueva" type={ver ? 'text' : 'password'} autoComplete="new-password" value={nueva} onChange={(e) => setNueva(e.target.value)} disabled={enviando} required aria-describedby="codigo-ayuda" />
            <span id="codigo-ayuda" className="campo__ayuda">Mínimo 10 caracteres.</span>
          </div>
          <div className="campo">
            <label htmlFor="codigo-confirmar">Confirmar nueva contraseña</label>
            <input id="codigo-confirmar" type={ver ? 'text' : 'password'} autoComplete="new-password" value={confirmar} onChange={(e) => setConfirmar(e.target.value)} disabled={enviando} required />
          </div>
          <label className="cambio-clave__ver">
            <input type="checkbox" checked={ver} onChange={(e) => setVer(e.target.checked)} />
            Mostrar las contraseñas
          </label>
          <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
            {enviando ? 'Cambiando…' : 'Cambiar contraseña'}
          </button>
          <button type="button" className="boton boton--texto" onClick={() => setPaso('correo')}>
            Pedir otro código
          </button>
        </form>
      )}
    </AccesoLayout>
  )
}
