"""Диагностика ошибок во входной конфигурации."""


class ConfigError(ValueError):
    """Ошибка с номером строки и столбца во входном тексте."""

    def __init__(self, message, line, column):
        """Добавить координаты к сообщению об ошибке."""
        super().__init__(f"Строка {line}, столбец {column}. {message}")
