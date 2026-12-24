"""Erreurs métier. Les services lèvent ces exceptions ; main.py les convertit en réponses HTTP."""


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, detail: str, *, headers: dict[str, str] | None = None):
        super().__init__(detail)
        self.detail = detail
        self.headers = headers


class NotFoundError(AppError):
    status_code, code = 404, "not_found"


class ConflictError(AppError):
    status_code, code = 409, "conflict"

    def __init__(self, detail: str, *, existing_id: str | None = None):
        super().__init__(detail)
        self.existing_id = existing_id


class AuthenticationError(AppError):
    status_code, code = 401, "not_authenticated"

    def __init__(self, detail: str = "Authentification requise ou invalide."):
        super().__init__(detail, headers={"WWW-Authenticate": "Bearer"})


class PermissionDeniedError(AppError):
    status_code, code = 403, "forbidden"


class InvalidInputError(AppError):
    """Donnée syntaxiquement valide mais inexploitable (fichier illisible, format non supporté)."""
    status_code, code = 422, "invalid_input"


class PayloadTooLargeError(AppError):
    status_code, code = 413, "payload_too_large"


class TooManyRequestsError(AppError):
    status_code, code = 429, "too_many_requests"

    def __init__(self, detail: str, retry_after_s: int):
        super().__init__(detail, headers={"Retry-After": str(retry_after_s)})


class AIServiceUnavailableError(AppError):
    status_code, code = 503, "ai_service_unavailable"


class AIServiceTimeoutError(AppError):
    status_code, code = 504, "ai_service_timeout"
