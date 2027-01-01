import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { ErrorApi } from '../api/cliente'
import { AccesoLayout } from '../componentes/AccesoLayout'
import { PANEL_POR_ROL, useSesion } from '../auth/contextoSesion'

export function Ingresar() {
  const { usuario, ingresar } = useSesion()
  const ubicacion = useLocation()
  // Cada rol vuelve a su propio panel; un enlace guardado sólo se respeta si es de esa área.
  const panel = usuario?.rol ? PANEL_POR_ROL[usuario.rol] : '/ingresar'
  const desde = (ubicacion.state as { desde?: string } | null)?.desde
  const destino = desde && desde.startsWith(panel) ? desde : panel

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [verClave, setVerClave] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (usuario) {
    return <Navigate to={destino} replace />
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)

    if (!email.trim() || !password) {
      setError('Completá el correo y la contraseña para ingresar.')
      return
    }

    setEnviando(true)
    try {
      await ingresar(email, password)
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos ingresar. Intentá de nuevo.')
      setPassword('')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <AccesoLayout>
      <h1 id="titulo-ingreso">Iniciar sesión</h1>
      <p className="texto-apoyo">Ingresá al panel de SEL.</p>

      <form onSubmit={enviar} noValidate className="formulario" aria-labelledby="titulo-ingreso">
        {error && (
          <p className="alerta" role="alert">
            {error}
          </p>
        )}

        <div className="campo">
          <label htmlFor="correo">Correo electrónico</label>
          <input
            id="correo"
            name="correo"
            type="email"
            autoComplete="username"
            inputMode="email"
            spellCheck={false}
            placeholder="nombre@ejemplo.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            disabled={enviando}
            required
          />
        </div>

        <div className="campo">
          <label htmlFor="clave">Contraseña</label>
          <div className="campo__con-boton">
            <input
              id="clave"
              name="clave"
              type={verClave ? 'text' : 'password'}
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={enviando}
              required
            />
            <button
              type="button"
              className="boton boton--texto"
              aria-pressed={verClave}
              onClick={() => setVerClave((v) => !v)}
            >
              {verClave ? 'Ocultar' : 'Mostrar'} contraseña
            </button>
          </div>
        </div>

        <p className="formulario__ayuda">
          <Link to="/recuperar">¿Olvidaste tu contraseña?</Link>
        </p>

        <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
          {enviando ? 'Ingresando…' : 'Ingresar'}
        </button>
      </form>

      <p className="volver">
        <Link to="/">Volver al sitio</Link>
      </p>
    </AccesoLayout>
  )
}
