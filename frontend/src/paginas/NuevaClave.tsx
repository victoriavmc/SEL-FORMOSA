import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ErrorApi, pedir } from '../api/cliente'
import { AccesoLayout } from '../componentes/AccesoLayout'

interface Invitacion {
  correo: string
  nombre: string
  apellido: string
  activada: boolean
}

// Enlace de activación (invitación) o de restablecimiento. Llega desde el correo.
export function NuevaClave() {
  const { uid = '', token = '' } = useParams()
  const [datos, setDatos] = useState<Invitacion | null>(null)
  const [errorCarga, setErrorCarga] = useState<string | null>(null)
  const [nombre, setNombre] = useState('')
  const [apellido, setApellido] = useState('')
  const [clave, setClave] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const [verClave, setVerClave] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [listo, setListo] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    pedir<Invitacion>('/api/auth/clave/revisar/', { metodo: 'POST', cuerpo: { uid, token } })
      .then((d) => {
        if (d) {
          setDatos(d)
          setNombre(d.nombre)
          setApellido(d.apellido)
          // El token ya no debe quedar en la barra de direcciones: se valida una vez y se quita de la URL.
          window.history.replaceState(null, '', '/clave/en-uso')
        }
      })
      .catch((e: unknown) => setErrorCarga(e instanceof ErrorApi ? e.message : 'No pudimos revisar el enlace.'))
  }, [uid, token])

  async function guardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    // Nombre y apellido sólo se piden al activar una cuenta nueva.
    if (!datos?.activada && (!nombre.trim() || !apellido.trim())) {
      setError('Completá tu nombre y tu apellido.')
      return
    }
    if (clave.length < 10) {
      setError('La contraseña debe tener al menos 10 caracteres.')
      return
    }
    if (clave !== confirmar) {
      setError('Las contraseñas no coinciden.')
      return
    }
    setEnviando(true)
    try {
      await pedir('/api/auth/clave/confirmar/', {
        metodo: 'POST',
        cuerpo: {
          uid,
          token,
          password: clave,
          confirmar,
          ...(datos?.activada ? {} : { nombre: nombre.trim(), apellido: apellido.trim() }),
        },
      })
      setListo(true)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No pudimos guardar la contraseña. Intentá de nuevo.')
    } finally {
      setEnviando(false)
      setClave('')
      setConfirmar('')
    }
  }

  const titulo = listo ? 'Cuenta lista' : datos?.activada ? 'Creá tu nueva contraseña' : 'Activá tu cuenta'

  return (
    <AccesoLayout>
      <h1 id="titulo-clave">{titulo}</h1>

      {listo ? (
        <>
          <p className="texto-apoyo">Ya podés ingresar al panel de SEL con tu correo y tu nueva contraseña.</p>
          <p>
            <Link className="boton boton--principal" to="/ingresar">
              Ir al inicio de sesión
            </Link>
          </p>
        </>
      ) : errorCarga ? (
        <>
          <p className="alerta" role="alert">
            {errorCarga}{' '}
            <Link to="/recuperar">Pedir un enlace nuevo</Link>
          </p>
        </>
      ) : !datos ? (
        <p className="estado" role="status">Revisando el enlace…</p>
      ) : (
        <form onSubmit={guardar} noValidate className="formulario" aria-labelledby="titulo-clave">
          <p className="texto-apoyo">
            {datos.activada
              ? 'Elegí una contraseña nueva de al menos 10 caracteres. Que no sea muy común ni parecida a tu correo.'
              : 'Completá tus datos y elegí una contraseña de al menos 10 caracteres. Que no sea muy común ni parecida a tu correo.'}
          </p>
          {error && (
            <p className="alerta" role="alert">
              {error}
            </p>
          )}
          {!datos.activada && (
            <>
              <div className="campo">
                <label htmlFor="alta-correo">Correo electrónico</label>
                <input id="alta-correo" name="correo" type="email" value={datos.correo} readOnly aria-readonly="true" />
              </div>
              <div className="campo">
                <label htmlFor="alta-nombre">Nombre</label>
                <input id="alta-nombre" name="nombre" autoComplete="given-name" value={nombre} onChange={(e) => setNombre(e.target.value)} disabled={enviando} required />
              </div>
              <div className="campo">
                <label htmlFor="alta-apellido">Apellido</label>
                <input id="alta-apellido" name="apellido" autoComplete="family-name" value={apellido} onChange={(e) => setApellido(e.target.value)} disabled={enviando} required />
              </div>
            </>
          )}
          <div className="campo">
            <label htmlFor="nueva-clave">Nueva contraseña</label>
            <div className="campo__con-boton">
              <input id="nueva-clave" name="clave" type={verClave ? 'text' : 'password'} autoComplete="new-password" value={clave} onChange={(e) => setClave(e.target.value)} disabled={enviando} required />
              <button type="button" className="boton boton--texto" aria-pressed={verClave} onClick={() => setVerClave((v) => !v)}>
                {verClave ? 'Ocultar' : 'Mostrar'} contraseña
              </button>
            </div>
          </div>
          <div className="campo">
            <label htmlFor="confirmar-clave">Confirmar contraseña</label>
            <input id="confirmar-clave" name="confirmar" type={verClave ? 'text' : 'password'} autoComplete="new-password" value={confirmar} onChange={(e) => setConfirmar(e.target.value)} disabled={enviando} required />
          </div>
          <button type="submit" className="boton boton--principal boton--ancho" disabled={enviando}>
            {enviando ? 'Guardando…' : datos.activada ? 'Guardar nueva contraseña' : 'Activar cuenta'}
          </button>
        </form>
      )}
    </AccesoLayout>
  )
}
