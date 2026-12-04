from typing import Any


class LibAIError(Exception):
    def __init__(self, message: str, value: Any) -> None:
        super().__init__()
        self.message = message
        self.value = value

    def __str__(self):
        return f"{self.message} (Value: {self.value})"


class SchemaValidationError(LibAIError):
    def __init__(self, message: str, error_code: Any):
        super().__init__(message, error_code)
        self.error_code = error_code

    def __str__(self):
        return super().__str__()


class ConfigurationError(LibAIError):
    def __init__(self, message, error_code):
        super().__init__(message, error_code)
        self.error_code = error_code

    def __str__(self):
        return super().__str__()
