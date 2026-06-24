from fastapi import HTTPException, status


class AppException(HTTPException):

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(status_code=status_code, detail={"code": code, "message": message})


class NotFoundException(AppException):
    def __init__(self, resource: str, identifier: str = ""):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=f"{resource} não encontrado(a){f': {identifier}' if identifier else ''}.",
        )


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Credenciais inválidas ou expiradas."):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message=message,
        )


class ForbiddenException(AppException):
    def __init__(self, message: str = "Acesso negado."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message=message,
        )


class ConflictException(AppException):
    def __init__(self, message: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT",
            message=message,
        )


class BusinessRuleException(AppException):

    def __init__(self, rule_code: str, message: str):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code=f"BUSINESS_RULE_{rule_code}",
            message=message,
        )


class SessionExpiredException(AppException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            code="SESSION_EXPIRED",
            message="Sessão encerrada por inatividade (mais de 5 minutos sem interação).",
        )