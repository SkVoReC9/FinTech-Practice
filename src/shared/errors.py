class AppError(Exception):
    def __init__(self, message: str, code: str = "app_error", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self, message: str, code: str = "not_found"):
        super().__init__(message=message, code=code, status_code=404)


class ValidationAppError(AppError):
    def __init__(self, message: str, code: str = "validation_error"):
        super().__init__(message=message, code=code, status_code=400)


class ConflictError(AppError):
    def __init__(self, message: str, code: str = "conflict"):
        super().__init__(message=message, code=code, status_code=409)
