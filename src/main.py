"""Преобразование учебной конфигурации из stdin в JSON на stdout."""

import argparse
import sys

import simplejson

from .errors import ConfigError
from .parser import parse_config

EXIT_SUCCESS = 0
EXIT_ERROR = 1
JSON_INDENT = 2


def main(argv=None):
    """Прочитать конфигурацию, вывести JSON и вернуть код завершения."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    try:
        value = parse_config(sys.stdin.read())
        output = simplejson.dumps(
            value, ensure_ascii=False, indent=JSON_INDENT, use_decimal=True
        )
        print(output)
    except (ConfigError, OSError, UnicodeError) as error:
        print(f"Ошибка. {error}", file=sys.stderr)
        return EXIT_ERROR
    except RecursionError:
        print("Ошибка. Слишком глубокая вложенность JSON.", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
