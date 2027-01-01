from django.http import HttpRequest, HttpResponse

# Política mínima para la API. El frontend se sirve desde otro origen (ver docs/SECURITY.md).
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
)


class SecurityHeadersMiddleware:
    """Añade encabezados de seguridad que Django no activa por defecto."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if request.path.startswith("/api/"):
            # Respuestas de sesión o de datos privados nunca se guardan en caché compartida.
            response.setdefault("Cache-Control", "no-store")
            # Las rutas con tokens no deben filtrar la URL de origen a terceros.
            response["Referrer-Policy"] = "no-referrer"
        return response
