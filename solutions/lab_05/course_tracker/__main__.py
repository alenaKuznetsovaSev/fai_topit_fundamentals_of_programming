"""Точка входа в приложение. Запуск: python -m course_tracker"""

from .cli import main_loop


def main() -> None:
    main_loop()


if __name__ == "__main__":
    main()