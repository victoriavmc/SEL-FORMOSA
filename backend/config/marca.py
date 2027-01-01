"""Datos específicos de la marca y del contacto.

El número real se carga en .env (SEL_WHATSAPP_NUMERO y SEL_WHATSAPP_MOSTRAR), nunca en el código.
Si faltan, se usan valores de ejemplo. Para reutilizar el proyecto con otro negocio,
se cambian las variables y el frontend (frontend/.env.local).
Los valores de contacto aparecen en el sitio y en los PDF.
"""

import os

NOMBRE = "SEL"
SLOGAN = "Donde llegue el calor formoseño, llegamos nosotros."
WHATSAPP_NUMERO = os.environ.get("SEL_WHATSAPP_NUMERO") or "5490000000000"
WHATSAPP_MOSTRAR = os.environ.get("SEL_WHATSAPP_MOSTRAR") or "0000 000000"

SERVICIOS_PORTADA = [
    "Mantenimiento y limpieza de piletas",
    "Pintura",
    "Cuidado del agua",
    "Climatización de piletas",
    "Aires acondicionados",
]
