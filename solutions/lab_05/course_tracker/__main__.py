"""Точка входа в приложение. Запуск: python -m course_tracker"""

import logging

from .cli import main_loop
from .logging_config import setup_logging


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Запуск CourseTracker")
    try:
        main_loop()
    except Exception as e:
        logger.exception("Критическая ошибка: %s", e)
        print(f"⚠️  Критическая ошибка: {e}")
        raise
    finally:
        logging.getLogger(__name__).info("Завершение CourseTracker")


if __name__ == "__main__":
    main()