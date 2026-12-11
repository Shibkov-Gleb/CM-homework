"""Операции над числами в префиксных выражениях."""

from decimal import MAX_EMAX, MIN_EMIN, Context, Decimal, DecimalException

from .errors import ConfigError


def require_numbers(operator, operands):
    """Проверить числовой тип всех операндов."""
    if not all(isinstance(operand, Decimal) for operand in operands):
        message = f"Операция {str(operator)!r} принимает только числа."
        raise ConfigError(message, operator.line, operator.column)


def add_numbers(operator, left, right):
    """Сложить числа, сохранив все разряды суммы."""
    require_numbers(operator, (left, right))
    if not left:
        return right
    if not right:
        return left
    first_place = max(left.adjusted(), right.adjusted())
    last_place = min(left.as_tuple().exponent, right.as_tuple().exponent)
    precision = first_place - last_place + 2
    try:
        context = Context(prec=precision, Emin=MIN_EMIN, Emax=MAX_EMAX)
        return context.add(left, right)
    except (DecimalException, MemoryError, ValueError) as error:
        message = "Сумма выходит за поддерживаемый диапазон чисел."
        raise ConfigError(message, operator.line, operator.column) from error
