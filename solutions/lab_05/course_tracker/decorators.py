"""Декораторы для инженерных задач: замер времени, логирование вызовов."""

import functools
import logging
import time
from typing import Callable, Any

logger = logging.getLogger(__name__)


def timed(func: Callable) -> Callable:
    """Декоратор: замеряет время выполнения функции и логирует результат.

    Используется для профилирования медленных операций:
    сохранение, загрузка, построение отчётов.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            logger.debug("%s() выполнена за %.4f с", func.__name__, elapsed)
            return result
        except Exception as e:
            elapsed = time.perf_counter() - start
            logger.warning(
                "%s() завершилась с ошибкой за %.4f с: %s",
                func.__name__, elapsed, e,
            )
            raise

    wrapper._timed = True  # метка для тестов
    return wrapper


def logged_call(func: Callable) -> Callable:
    """Декоратор: логирует вызов функции с аргументами.

    Полезен для отладки CLI-команд.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        logger.info(
            "Вызов %s(args=%r, kwargs=%r)",
            func.__name__, args, kwargs,
        )
        try:
            result = func(*args, **kwargs)
            logger.info("%s() завершилась успешно", func.__name__)
            return result
        except Exception as e:
            logger.error("%s() упала: %s", func.__name__, e, exc_info=True)
            raise

    return wrapper