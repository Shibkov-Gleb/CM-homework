"""Разбор грамматики Lark и вычисление констант при трансляции."""

from decimal import Decimal, DecimalException
from pathlib import Path

from lark import Lark, UnexpectedInput, UnexpectedToken, v_args
from lark.exceptions import VisitError
from lark.visitors import Transformer_NonRecursive

from .errors import ConfigError
from .expressions import add_numbers, require_numbers

PARSER = Lark.open(
    "grammar.lark",
    rel_to=str(Path(__file__)),
    parser="lalr",
    maybe_placeholders=False,
)


@v_args(inline=True)
class ConfigTransformer(Transformer_NonRecursive):
    """Преобразовать разобранные узлы в значения конфигурации."""

    def __init__(self):
        """Создать таблицу констант для одного документа."""
        super().__init__()
        self.constants = {}

    def start(self, *children):
        """Вернуть корневое значение после вычисления объявлений."""
        return children[-1]

    def declaration(self, name, value):
        """Запомнить константу и проверить уникальность её имени."""
        if name in self.constants:
            message = f"Константа {str(name)!r} уже объявлена."
            raise ConfigError(message, name.line, name.column)
        self.constants[str(name)] = value

    def number(self, token):
        """Преобразовать числовой литерал в десятичное число."""
        try:
            return Decimal(token)
        except DecimalException as error:
            message = "Число выходит за поддерживаемый диапазон."
            raise ConfigError(message, token.line, token.column) from error

    def string(self, token):
        """Снять одинарные кавычки со строкового литерала."""
        return token[1:-1]

    def array(self, *values):
        """Вернуть элементы массива в исходном порядке."""
        return list(values)

    def entry(self, name, value):
        """Сохранить имя с координатами вместе со значением поля."""
        return name, value

    def dictionary(self, _keyword, *entries):
        """Собрать словарь и проверить уникальность имён полей."""
        result = {}
        for name, value in entries:
            if name in result:
                message = f"Ключ {str(name)!r} уже есть в словаре."
                raise ConfigError(message, name.line, name.column)
            result[str(name)] = value
        return result

    def reference(self, name):
        """Получить значение ранее объявленной константы."""
        try:
            return self.constants[str(name)]
        except KeyError as error:
            message = f"Константа {str(name)!r} не объявлена."
            raise ConfigError(message, name.line, name.column) from error

    def addition(self, operator, left, right):
        """Вычислить сумму двух операндов префиксного выражения."""
        return add_numbers(operator, left, right)

    def minimum(self, operator, *operands):
        """Получить наименьшее число в списке операндов."""
        require_numbers(operator, operands)
        return min(operands)


def syntax_error(error, source):
    """Добавить позицию и фрагмент ввода к сообщению об ошибке."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        message = "Синтаксическая ошибка: неожиданный конец ввода."
        return ConfigError(message, line, column)
    context = error.get_context(source).rstrip()
    message = f"Синтаксическая ошибка.\n{context}"
    return ConfigError(message, error.line, error.column)


def parse_config(source):
    """Разобрать документ и вернуть вычисленное корневое значение."""
    try:
        tree = PARSER.parse(source)
        return ConfigTransformer().transform(tree)
    except UnexpectedInput as error:
        raise syntax_error(error, source) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
