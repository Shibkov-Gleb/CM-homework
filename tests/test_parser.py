"""Проверки грамматики варианта 30 и вычисления выражений."""

import unittest
from decimal import Decimal

from src.errors import ConfigError
from src.parser import parse_config


class ParserTests(unittest.TestCase):
    """Проверки всех языковых конструкций и их вложенности."""

    def test_scientific_numbers(self):
        """Прочитать числа с разными знаками, точками и экспонентами."""
        source = "({0e0, +002E-1, -3.50e+2, 4.e1, 567e-12})"
        expected = list(map(Decimal, ("0", "0.2", "-350", "40", "5.67e-10")))
        self.assertEqual(parse_config(source), expected)

    def test_strings(self):
        """Сохранить пустую строку, Unicode и обратную косую черту."""
        source = r"""({'', 'Текст с "кавычками"', 'C:\temp', 'table()'})"""
        expected = ["", 'Текст с "кавычками"', r"C:\temp", "table()"]
        self.assertEqual(parse_config(source), expected)

    def test_nested_collections(self):
        """Разобрать словари и массивы внутри друг друга."""
        source = "table(items => ({({-2e0}), table(name => 'датчик')}))"
        expected = {"items": [[Decimal("-2")], {"name": "датчик"}]}
        self.assertEqual(parse_config(source), expected)

    def test_empty_collections(self):
        """Разобрать пустые вложенные и корневые коллекции."""
        self.assertEqual(parse_config("table()"), {})
        self.assertEqual(parse_config("({})"), [])
        self.assertEqual(parse_config("({table(), ({})})"), [{}, []])

    def test_constants_of_all_types(self):
        """Подставить константы каждого типа в итоговую конфигурацию."""
        source = """
            name := 'узел';
            number := 2.5e0;
            items := ({?[name], ?[number]});
            node := table(items => ?[items]);
            ?[node]
        """
        self.assertEqual(parse_config(source), {"items": ["узел", 2.5]})

    def test_keywords_are_names_in_name_positions(self):
        """Использовать table и min в именах констант и полей."""
        source = """
            table := 3e0;
            min := ?[+ table 1];
            table(table => ?[min], min => ?[min min table], minimum => 0e0)
        """
        expected = {"table": 4, "min": 3, "minimum": 0}
        self.assertEqual(parse_config(source), expected)

    def test_operations_and_nested_expressions(self):
        """Вычислить сложение и min с числами и именами во вложении."""
        source = """
            base := +1.25e1;
            adjusted := ?[+ base -1];
            ({?[min 1.4e1 ?[+ adjusted +1] 16], ?[min adjusted]})
        """
        self.assertEqual(parse_config(source), [12.5, 11.5])

    def test_addition_preserves_decimal_precision(self):
        """Сохранить дроби и разряды за пределами обычной точности."""
        self.assertEqual(parse_config("?[+ 1e-1 2e-1]"), Decimal("0.3"))
        self.assertEqual(
            parse_config("?[+ 1e40 1]"),
            Decimal("10000000000000000000000000000000000000001"),
        )
        self.assertEqual(parse_config("?[+ 0e9 -12]"), Decimal("-12"))
        self.assertEqual(parse_config("?[+ +12 0e9]"), Decimal("12"))

    def test_constants_are_local_to_each_document(self):
        """Начинать каждый разбор с пустой таблицей констант."""
        self.assertEqual(parse_config("x := 7e0; ?[x]"), 7)
        with self.assertRaisesRegex(ConfigError, "'x' не объявлена"):
            parse_config("?[x]")


class InvalidConfigTests(unittest.TestCase):
    """Проверки синтаксических ошибок и ошибок в константах."""

    def test_invalid_literals_and_names(self):
        """Отклонить неверные числа, строки и идентификаторы."""
        for source in (
            "1", "1.2", ".5e0", "3e+", "1e0e1", "NaN", '"text"',
            "'незакрытая", "'много\nстрок'", "table(A => 1e0)",
            "table(a1 => 1e0)", "table(a_b => 1e0)", "table(я => 1e0)",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    parse_config(source)

    def test_invalid_structures(self):
        """Отклонить неполный документ и неверные разделители."""
        for source in (
            "", "x := 1e0;", "x := 1e0 ?[x]", "'a' 'b'", "{1e0}",
            "({1e0 2e0})", "({1e0,})", "table(key: 1e0)",
            "table(a => 1e0 b => 2e0)", "table(a => 1e0,)", "table(",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    parse_config(source)

    def test_invalid_expressions(self):
        """Отклонить неизвестные операции и неверную арность."""
        for source in (
            "?[]", "?[* 1 2]", "?[max 1 2]", "?[+ 1]", "?[+ 1 2 3]",
            "?[min 1, 2]", "?[+ 1.5 2]",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    parse_config(source)

    def test_undefined_constants(self):
        """Отклонить ссылки вперёд и ссылки на неизвестные имена."""
        for source in ("y := ?[x]; x := 1e0; ?[y]", "?[+ x 1]"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "'x' не объявлена"):
                    parse_config(source)

    def test_duplicates(self):
        """Сообщить позиции повторных констант и полей словаря."""
        with self.assertRaisesRegex(ConfigError, "Строка 2, столбец 1"):
            parse_config("x := 1e0;\nx := 2e0; ?[x]")
        with self.assertRaisesRegex(ConfigError, "Ключ 'a' уже есть"):
            parse_config("table(a => 1e0, a => 2e0)")

    def test_invalid_operand_types(self):
        """Диагностировать нечисловые операнды сложения и min."""
        with self.assertRaisesRegex(ConfigError, "только числа"):
            parse_config("x := 'текст'; ?[+ x 1]")
        with self.assertRaisesRegex(ConfigError, "только числа"):
            parse_config("x := ({}); ?[min 1 x]")

    def test_syntax_error_location(self):
        """Показать координаты синтаксической ошибки и конца ввода."""
        with self.assertRaisesRegex(ConfigError, "Строка 2, столбец 3"):
            parse_config("table(\n  Invalid => 1e0)")
        with self.assertRaisesRegex(ConfigError, "Строка 3, столбец 1"):
            parse_config("table(\n  key =>\n")
