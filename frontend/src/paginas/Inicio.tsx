import { BannerAire } from '../componentes/BannerAire'
import { BeneficiosBanda } from '../componentes/BeneficiosBanda'
import { CarruselPortada } from '../componentes/CarruselPortada'
import { CarruselProductos } from '../componentes/CarruselProductos'
import { CoberturaFormosa } from '../componentes/CoberturaFormosa'
import { MosaicoServicios } from '../componentes/MosaicoServicios'

// Portada pública provisional. El catálogo completo se construye en la Etapa 3.
export function Inicio() {
  return (
    <>
      <CarruselPortada />
      <BeneficiosBanda />
      <MosaicoServicios />
      <CarruselProductos />
      <BannerAire />
      <CoberturaFormosa />
    </>
  )
}
