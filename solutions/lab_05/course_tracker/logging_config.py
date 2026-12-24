"""Настройка логирования приложения CourseTracker.

Логи пишутся в файл data/app.log (с ротацией) и дублируются в консоль
только для уровня WARNING и выше.
"""

import logging
import logging.handlers
from pathlib import Path

LOG_FILE = Path("data/app.log")
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.INFO) -> None:
    """Настраивает корневой логгер приложения.

    - Файловый обработчик: все сообщения уровня INFO и выше,
      с ротацией по размеру (5 МБ, до 3 файлов).
    - Консольный обработчик: только WARNING и выше.
    """
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Убираем старые обработчики (на случай повторного вызова)
    root_logger.handlers.clear()

    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # Файловый обработчик с ротацией
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5 МБ
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # Консольный обработчик — только предупреждения и ошибки
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Логируем запуск
    root_logger.info("Логирование инициализировано (файл: %s)", LOG_FILE)
