"""Проверки интерфейса командной строки и примеров из README."""

import json
import os
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_cli(source, *arguments):
    """Вызвать модуль CLI и получить оба потока и код завершения."""
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "-m", "src.main", *arguments],
        input=source,
        capture_output=True,
        encoding="utf-8",
        cwd=PROJECT_ROOT,
        timeout=10,
    )


class CliTests(unittest.TestCase):
    """Проверки JSON, диагностики, параметров и запуска оболочки."""

    def test_stdout_contains_only_json(self):
        """Прочитать JSON из stdout и проверить Unicode и точность."""
        process = run_cli("table(label => 'сумма', value => ?[+ 1e40 1])")
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, "")
        self.assertIn("сумма", process.stdout)
        data = json.loads(process.stdout, parse_float=Decimal)
        self.assertEqual(data["value"], 10 ** 40 + 1)

    def test_large_numbers_remain_json_numbers(self):
        """Вывести числа, выходящие за диапазон двоичного float."""
        process = run_cli("({1e999, -2.500e-999})")
        self.assertEqual(process.returncode, 0, process.stderr)
        expected = [Decimal("1e999"), Decimal("-2.500e-999")]
        self.assertEqual(json.loads(process.stdout, parse_float=Decimal),
                         expected)

    def test_errors_are_written_to_stderr(self):
        """Возвратить ошибку с координатами и пустым stdout."""
        for source, message in (
            ("table(key =>)", "Синтаксическая ошибка"),
            ("table(key => ?[unknown])", "не объявлена"),
        ):
            with self.subTest(source=source):
                process = run_cli(source)
                self.assertEqual(process.returncode, 1)
                self.assertEqual(process.stdout, "")
                self.assertIn(message, process.stderr)
                self.assertIn("Строка 1, столбец", process.stderr)
                self.assertNotIn("Traceback", process.stderr)

    def test_arguments_and_help(self):
        """Показать справку и отклонить неизвестный аргумент."""
        help_result = run_cli("", "--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--help", help_result.stdout)
        error_result = run_cli("table()", "--invalid")
        self.assertEqual(error_result.returncode, 2)
        self.assertEqual(error_result.stdout, "")

    def test_shell_launcher_from_another_directory(self):
        """Запустить проект по абсолютному пути из другого каталога."""
        with TemporaryDirectory() as directory:
            process = subprocess.run(
                [str(PROJECT_ROOT / "run.sh")],
                input="table()",
                capture_output=True,
                encoding="utf-8",
                cwd=directory,
                env={**os.environ, "PYTHON": sys.executable},
                timeout=10,
            )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout), {})

    def test_three_example_configurations(self):
        """Преобразовать примеры веб-сервиса, теплицы и музея."""
        examples = {
            "web.cfg": ("buffer", 192),
            "greenhouse.cfg": (
                "zones", [{"crop": "Томаты", "target": 27},
                          {"crop": "Салат", "target": 20}],
            ),
            "museum.cfg": ("tickets", {"full": 300, "student": 250}),
        }
        for filename, (key, expected) in examples.items():
            with self.subTest(filename=filename):
                path = PROJECT_ROOT / "examples" / filename
                process = run_cli(path.read_text(encoding="utf-8"))
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertEqual(json.loads(process.stdout)[key], expected)
