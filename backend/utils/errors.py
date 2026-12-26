from __future__ import annotations


class AppError(Exception):
    status_code = 400
    code = "app_error"

    def __init__(self, message: str, status_code: int | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        if status_code: self.status_code = status_code
        if code: self.code = code


class ModelNotAvailable(AppError):
    status_code, code = 503, "model_not_available"


class DatasetNotAvailable(AppError):
    status_code, code = 503, "dataset_not_available"


class NotFound(AppError):
    status_code, code = 404, "not_found"
