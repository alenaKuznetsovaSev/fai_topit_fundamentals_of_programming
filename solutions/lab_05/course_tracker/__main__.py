"""Точка входа в приложение. Пока просто заглушка."""

from course_tracker import __version__


def main() -> None:
    print(f"CourseTracker {__version__}")
    print("(Этап 1: модели готовы. Запустите тесты: pytest)")


if __name__ == "__main__":
    main()