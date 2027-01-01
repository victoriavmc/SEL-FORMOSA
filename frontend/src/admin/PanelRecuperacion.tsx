import { useEffect, useState, type FormEvent } from 'react'
import { ErrorApi, pedir } from '../api/cliente'
import { AdminLayout } from './AdminLayout'

type Accion = 'reenviar_invitacion' | 'enviar_recuperacion' | 'clave_temporal' | 'exigir_cambio'

interface Cuenta {
  id: number
  nombre: string
  apellido: string
  correo: string
  rol: string
  estado: 'activa' | 'inactiva'
  activacion: 'pendiente' | 'activada'
  ultimo_acceso: string | null
  debe_cambiar_clave: boolean
  acciones: Accion[]
}

interface Resultado {
  tipo: 'ok' | 'error'
  texto: string
}

const RUTAS: Record<Exclude<Accion, 'clave_temporal'>, string> = {
  reenviar_invitacion: 'reenviar-invitacion',
  enviar_recuperacion: 'enviar-recuperacion',
  exigir_cambio: 'exigir-cambio',
}

const TEXTOS: Record<Exclude<Accion, 'clave_temporal'>, string> = {
  reenviar_invitacion: 'Reenviar invitación de activación',
  enviar_recuperacion: 'Enviar enlace de recuperación',
  exigir_cambio: 'Solicitar cambio obligatorio de contraseña',
}

function fecha(valor: string | null): string {
  return valor ? new Date(valor).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' }) : 'Nunca'
}

// Gestión de accesos: el administrador ve datos completos y sólo las acciones que corresponden.
export function PanelRecuperacion() {
  const [cuentas, setCuentas] = useState<Cuenta[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [resultado, setResultado] = useState<Resultado | null>(null)
  const [confirmando, setConfirmando] = useState<{ id: number; accion: Exclude<Accion, 'clave_temporal'> } | null>(null)
  const [temporal, setTemporal] = useState<Cuenta | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [recarga, setRecarga] = useState(0)

  useEffect(() => {
    pedir<Cuenta[]>('/api/recuperacion/cuentas/')
      .then((datos) => setCuentas(datos ?? []))
      .catch((e: unknown) => setError(e instanceof ErrorApi ? e.message : 'No pudimos cargar las cuentas.'))
  }, [recarga])

  async function ejecutar(cuenta: Cuenta, accion: Exclude<Accion, 'clave_temporal'>) {
    setEnviando(true)
    setResultado(null)
    try {
      const datos = await pedir<{ detail: string }>(`/api/recuperacion/cuentas/${cuenta.id}/${RUTAS[accion]}/`, {
        metodo: 'POST',
        cuerpo: { confirmar: true },
      })
      setResultado({ tipo: 'ok', texto: datos?.detail ?? 'Listo.' })
      setRecarga((n) => n + 1)
    } catch (e) {
      setResultado({ tipo: 'error', texto: e instanceof ErrorApi ? e.message : 'No pudimos completar la acción.' })
    } finally {
      setEnviando(false)
      setConfirmando(null)
    }
  }

  return (
    <AdminLayout>
      <section className="admin-bloque" aria-labelledby="titulo-accesos">
        <h1 id="titulo-accesos">Gestión de accesos</h1>
        <p className="texto-apoyo">Administrá las cuentas de encargada. No podés ver contraseñas.</p>

        {error && (
          <p className="alerta" role="alert">
            {error}
          </p>
        )}

        {cuentas?.length === 0 && <p className="estado-vacio">No hay cuentas de encargada.</p>}

        {cuentas?.map((cuenta) => {
          const nombreCompleto = [cuenta.nombre, cuenta.apellido].filter(Boolean).join(' ') || 'Sin nombre todavía'
          const acciones = cuenta.acciones.filter((a): a is Exclude<Accion, 'clave_temporal'> => a !== 'clave_temporal')
          const tieneTemporal = cuenta.acciones.includes('clave_temporal')
          return (
            <article key={cuenta.id} className="admin-bloque" aria-label={`Cuenta de ${nombreCompleto}`}>
              <h2>{nombreCompleto}</h2>
              <dl className="admin-datos">
                <dt>Correo electrónico</dt>
                <dd>{cuenta.correo}</dd>
                <dt>Rol</dt>
                <dd>{cuenta.rol}</dd>
                <dt>Estado de la cuenta</dt>
                <dd>{cuenta.estado === 'activa' ? 'Activa' : 'Inactiva'}</dd>
                <dt>Activación</dt>
                <dd>{cuenta.activacion === 'activada' ? 'Activada' : 'Pendiente de activar'}</dd>
                <dt>Último acceso</dt>
                <dd>{fecha(cuenta.ultimo_acceso)}</dd>
                <dt>Contraseña temporal o cambio pendiente</dt>
                <dd>{cuenta.debe_cambiar_clave ? 'Sí, debe cambiarla al ingresar' : 'No'}</dd>
              </dl>

              {confirmando?.id === cuenta.id ? (
                <div role="group" aria-label={`Confirmar ${TEXTOS[confirmando.accion]}`} className="admin-bloque">
                  <p>¿Confirmás: {TEXTOS[confirmando.accion].toLowerCase()} para {cuenta.correo}?</p>
                  <div className="admin-acciones">
                    <button type="button" className="boton boton--principal" disabled={enviando} onClick={() => void ejecutar(cuenta, confirmando.accion)}>
                      {enviando ? 'Enviando…' : 'Sí, confirmar'}
                    </button>
                    <button type="button" className="boton boton--secundario" disabled={enviando} onClick={() => setConfirmando(null)}>
                      Cancelar
                    </button>
                  </div>
                </div>
              ) : (
                <div className="admin-acciones">
                  {acciones.map((accion) => (
                    <button key={accion} type="button" className="boton boton--secundario" disabled={enviando} onClick={() => setConfirmando({ id: cuenta.id, accion })}>
                      {TEXTOS[accion]}
                    </button>
                  ))}
                  {tieneTemporal && (
                    <button type="button" className="boton boton--secundario" disabled={enviando} onClick={() => setTemporal(cuenta)}>
                      Establecer contraseña temporal
                    </button>
                  )}
                </div>
              )}
            </article>
          )
        })}

        {resultado && (
          <p className={resultado.tipo === 'ok' ? 'exito' : 'alerta'} role={resultado.tipo === 'ok' ? 'status' : 'alert'}>
            {resultado.texto}
          </p>
        )}

      </section>

      {temporal && (
        <ContrasenaTemporal
          cuenta={temporal}
          onCerrar={() => setTemporal(null)}
          onListo={(texto) => {
            setTemporal(null)
            setResultado({ tipo: 'ok', texto })
            setRecarga((n) => n + 1)
          }}
        />
      )}
    </AdminLayout>
  )
}

function ContrasenaTemporal({ cuenta, onCerrar, onListo }: { cuenta: Cuenta; onCerrar: () => void; onListo: (texto: string) => void }) {
  const [clave, setClave] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const [claveAdmin, setClaveAdmin] = useState('')
  const [ver, setVer] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirmar_(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)
    if (clave.length < 10) {
      setError('La contraseña temporal debe tener al menos 10 caracteres.')
      return
    }
    if (clave !== confirmar) {
      setError('Las contraseñas no coinciden.')
      return
    }
    if (!claveAdmin) {
      setError('Ingresá tu contraseña de administrador para confirmar.')
      return
    }
    setEnviando(true)
    try {
      const datos = await pedir<{ detail: string }>(`/api/recuperacion/cuentas/${cuenta.id}/clave-temporal/`, {
        metodo: 'POST',
        cuerpo: { clave, confirmar, clave_admin: claveAdmin },
      })
      onListo(datos?.detail ?? 'Contraseña temporal establecida.')
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : 'No pudimos establecer la contraseña temporal.')
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="presentation">
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="titulo-temporal">
        <h2 id="titulo-temporal">Establecer contraseña temporal</h2>
        <form onSubmit={confirmar_} noValidate className="formulario">
          {error && (
            <p className="alerta" role="alert">
              {error}
            </p>
          )}
          <div className="campo">
            <label htmlFor="temporal-correo">Correo de la encargada</label>
            <input id="temporal-correo" value={cuenta.correo} readOnly aria-readonly="true" />
          </div>
          <div className="campo">
            <label htmlFor="temporal-clave">Nueva contraseña temporal</label>
            <input id="temporal-clave" type={ver ? 'text' : 'password'} autoComplete="new-password" value={clave} onChange={(e) => setClave(e.target.value)} disabled={enviando} required />
          </div>
          <div className="campo">
            <label htmlFor="temporal-confirmar">Confirmar contraseña temporal</label>
            <input id="temporal-confirmar" type={ver ? 'text' : 'password'} autoComplete="new-password" value={confirmar} onChange={(e) => setConfirmar(e.target.value)} disabled={enviando} required />
          </div>
          <div className="campo">
            <label htmlFor="temporal-admin">Tu contraseña de administrador (para confirmar)</label>
            <input id="temporal-admin" type="password" autoComplete="current-password" value={claveAdmin} onChange={(e) => setClaveAdmin(e.target.value)} disabled={enviando} required />
          </div>
          <button type="button" className="boton boton--texto" aria-pressed={ver} onClick={() => setVer((v) => !v)}>
            {ver ? 'Ocultar' : 'Mostrar'} contraseñas
          </button>
          <div className="admin-acciones">
            <button type="button" className="boton boton--secundario" onClick={onCerrar} disabled={enviando}>
              Cancelar
            </button>
            <button type="submit" className="boton boton--principal" disabled={enviando}>
              {enviando ? 'Confirmando…' : 'Confirmar restablecimiento'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
