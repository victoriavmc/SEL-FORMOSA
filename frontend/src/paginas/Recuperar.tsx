import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { pedir } from '../api/cliente'
import { AccesoLayout } from '../componentes/AccesoLayout'

// Siempre muestra el mismo mensaje, exista o no la cuenta (no revela qué correos están registrados).
const MENSAJE_ENVIADO = 'Si el correo está registrado, te enviamos un enlace para crear o restablecer tu contraseña.'

export function Recuperar() {
  const [email, setEmail] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [mensaje, setMensaje] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    setMensaje(null)
    if (!email.trim()) {
      setError('Ingresá tu correo electrónico.')
      return
    }
    setEnviando(true)
    try {
      await pedir('/api/auth/recuperar/', { metodo: 'POST', cuerpo: { email } })
      setMensaje(MENSAJE_ENVIADO)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No pudimos enviar el enlace. Intentá de nuevo.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <AccesoLayout invertido foto="/img/acceso-gota.webp">
      <div className="acceso__cabecera">
        <Link to="/ingresar" className="volver-flecha" aria-label="Volver al inicio de sesión">
          <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M19 12H5" />
            <path d="M12 19l-7-7 7-7" />
          </svg>
        </Link>
        <div className="acceso__icono" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="8" cy="15" r="4" />
            <path d="M10.85 12.15 19 4" />
            <path d="M18 5l2 2" />
            <path d="M15 8l2 2" />
          </svg>
        </div>
      </div>
      <h1 id="titulo-recuperar">Recuperar contraseña</h1>
      <p className="texto-apoyo">
        Ingresá tu correo y te enviaremos un enlace para crear o restablecer tu contraseña.
      </p>

      <form onSubmit={enviar} noValidate className="formulario" aria-labelledby="titulo-recuperar">
        {error && (
          <p className="alerta" role="alert">
            {error}
          </p>
        )}
        {mensaje && (
          <p className="aviso" role="status">
            {mensaje}
          </p>
        )}

        <div className="campo">
          <label htmlFor="correo-recuperar">Correo electrónico</label>
          <input
            id="correo-recuperar"
            name="correo"
            type="email"
            autoComplete="username"
            inputMode="email"
            spellCheck={false}
            placeholder="nombre@ejemplo.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            disabled={enviando}
          />
        </div>

        <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
          {enviando ? 'Enviando…' : 'Enviar enlace'}
        </button>
      </form>
      <p className="acceso__ayuda">
        ¿Sos la administradora?
        <br />
        <Link to="/codigo-acceso">Pedí un código por correo</Link>
      </p>
    </AccesoLayout>
  )
}
