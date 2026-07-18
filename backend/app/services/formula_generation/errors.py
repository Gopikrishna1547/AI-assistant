"""Safe formula-generation domain errors."""


class FormulaGenerationError(Exception):
    """Raised when a generation request cannot satisfy the bounded contract."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
