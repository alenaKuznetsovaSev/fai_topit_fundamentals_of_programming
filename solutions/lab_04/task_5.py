"""
Расширяемый журнал учебного курса.
Демонстрация наследования, полиморфизма, абстрактных классов и протоколов.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Iterable, Callable, Optional


# ============================================================
# Абстрактный базовый класс события
# ============================================================

class CourseEvent(ABC):
    """Абстрактное событие курса.

    Все конкретные события наследуются от этого класса и реализуют
    абстрактные свойства/методы.
    """

    def __init__(self, student_id: str) -> None:
        if not student_id or not student_id.strip():
            raise ValueError("student_id не может быть пустым")
        self._student_id = student_id
        self._timestamp = datetime.now()

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Идентификатор студента, связанного с событием."""
        ...

    @property
    def timestamp(self) -> datetime:
        """Время создания события."""
        return self._timestamp

    @abstractmethod
    def describe(self) -> str:
        """Возвращает человекочитаемое описание события."""
        ...

    def __repr__(self) -> str:
        return f"{type(self).__name__}(student_id={self._student_id!r})"


# ============================================================
# Конкретные типы событий
# ============================================================

class SubmissionEvent(CourseEvent):
    """Сдача лабораторной работы."""

    def __init__(self, student_id: str, laboratory_id: str,
                 attempt: int, score: float) -> None:
        super().__init__(student_id)
        if not (0 <= score <= 100):
            raise ValueError(f"score должен быть в [0, 100], получено {score}")
        if attempt <= 0:
            raise ValueError(f"attempt должен быть положительным")
        self._laboratory_id = laboratory_id
        self._attempt = attempt
        self._score = score

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def laboratory_id(self) -> str:
        return self._laboratory_id

    @property
    def attempt(self) -> int:
        return self._attempt

    @property
    def score(self) -> float:
        return self._score

    def describe(self) -> str:
        return (f"[{self._timestamp:%Y-%m-%d %H:%M}] "
                f"Студент {self._student_id} сдал {self._laboratory_id} "
                f"(попытка {self._attempt}, балл {self._score:.1f})")


class AttendanceEvent(CourseEvent):
    """Посещение занятия."""

    def __init__(self, student_id: str, date: str, present: bool) -> None:
        super().__init__(student_id)
        self._date = date
        self._present = present

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def present(self) -> bool:
        return self._present

    def describe(self) -> str:
        status = "присутствовал" if self._present else "отсутствовал"
        return (f"[{self._timestamp:%Y-%m-%d %H:%M}] "
                f"Студент {self._student_id} {status} на занятии {self._date}")


class CommentEvent(CourseEvent):
    """Текстовая обратная связь."""

    def __init__(self, student_id: str, text: str) -> None:
        super().__init__(student_id)
        if not text or not text.strip():
            raise ValueError("Комментарий не может быть пустым")
        self._text = text

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def text(self) -> str:
        return self._text

    def describe(self) -> str:
        return (f"[{self._timestamp:%Y-%m-%d %H:%M}] "
                f"Комментарий для {self._student_id}: {self._text}")


class DeadlineEvent(CourseEvent):
    """Событие дедлайна (практическое расширение).

    Обратите внимание: это событие не связано с конкретным студентом,
    но наследует CourseEvent для совместимости с render_timeline().
    """

    def __init__(self, student_id: str, course_id: str,
                 title: str, due_date: str) -> None:
        super().__init__(student_id)
        self._course_id = course_id
        self._title = title
        self._due_date = due_date

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        return (f"[{self._timestamp:%Y-%m-%d %H:%M}] "
                f"ДЕДЛАЙН курса {self._course_id}: {self._title} до {self._due_date}")


# ============================================================
# Журнал курса
# ============================================================

class CourseJournal:
    """Журнал событий курса. Хранит события в порядке добавления.

    Поддерживает:
    - len(journal) — количество событий
    - for event in journal — обход всех событий
    - journal[i] и journal[i:j] — доступ по индексу и срезу
    - Генераторы для фильтрации
    """

    def __init__(self) -> None:
        self._events: list[CourseEvent] = []

    def add(self, event: CourseEvent) -> None:
        """Добавляет событие в журнал."""
        self._events.append(event)

    def __len__(self) -> int:
        return len(self._events)

    def __iter__(self):
        """Обход всех событий."""
        return iter(self._events)

    def __getitem__(self, index):
        """Доступ по индексу или срезу.

        Поддерживает как одиночные индексы (journal[0]),
        так и срезы (journal[1:3]).
        """
        return self._events[index]

    def events_for_student(self, student_id: str):
        """Генератор: события конкретного студента."""
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type):
        """Генератор: события заданного типа."""
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict:
        """Агрегированные данные по журналу.

        Возвращает НОВЫЙ словарь — не раскрывает внутренний список.
        """
        by_student: dict[str, int] = {}
        by_type: dict[str, int] = {}

        for event in self._events:
            by_student[event.student_id] = by_student.get(event.student_id, 0) + 1
            type_name = type(event).__name__
            by_type[type_name] = by_type.get(type_name, 0) + 1

        return {
            "total": len(self._events),
            "by_student": dict(by_student),
            "by_type": dict(by_type),
        }

    def __str__(self) -> str:
        return f"Журнал курса: {len(self._events)} событий"

    def __repr__(self) -> str:
        return f"CourseJournal(events={len(self._events)})"


# ============================================================
# Полиморфная обработка
# ============================================================

def render_timeline(events: Iterable[CourseEvent]) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события.

    НЕ ПРОВЕРЯЕТ конкретный тип через isinstance — опирается только
    на общий интерфейс (метод describe()). Это и есть полиморфизм.
    """
    lines = []
    for event in events:
        lines.append(event.describe())
    return "\n".join(lines)


# ============================================================
# Пользовательский протокол: ScoreView
# ============================================================

class ScoreView:
    """Ленивое представление только результатов сдачи.

    Отдельный итерируемый объект, поддерживает повторный обход,
    потому что каждый вызов iter() создаёт новый генератор.
    """

    def __init__(self, journal: CourseJournal) -> None:
        self._journal = journal

    def __iter__(self):
        """Каждый вызов создаёт новый генератор → повторный обход работает."""
        for event in self._journal:
            if isinstance(event, SubmissionEvent):
                yield event.score

    def __repr__(self) -> str:
        return "ScoreView(<lazy>)"


# ============================================================
# Практическое расширение: FilteredJournalView
# ============================================================

class FilteredJournalView:
    """Ленивое представление журнала с фильтром.

    Принимает журнал и предикат (функцию, возвращающую bool).
    Поддерживает повторный обход.
    """

    def __init__(self, journal: CourseJournal, predicate: Callable[[CourseEvent], bool]) -> None:
        self._journal = journal
        self._predicate = predicate

    def __iter__(self):
        """Каждый вызов создаёт новый генератор → повторный обход работает."""
        for event in self._journal:
            if self._predicate(event):
                yield event

    def __repr__(self) -> str:
        return "FilteredJournalView(<lazy>)"


# ============================================================
# Демонстрационный сценарий
# ============================================================

if __name__ == "__main__":
    print("=== Создание журнала и событий ===\n")

    journal = CourseJournal()

    # Студенты
    STUDENTS = ["s001", "s002", "s003"]

    # 10+ событий разных типов
    journal.add(SubmissionEvent("s001", "lab_01", 1, 75.0))
    journal.add(AttendanceEvent("s001", "2026-10-01", True))
    journal.add(CommentEvent("s001", "Молодец, но стоит пересдать"))
    journal.add(SubmissionEvent("s001", "lab_01", 2, 92.0))  # вторая попытка

    journal.add(SubmissionEvent("s002", "lab_01", 1, 60.0))
    journal.add(AttendanceEvent("s002", "2026-10-01", False))
    journal.add(CommentEvent("s002", "Нужно больше практики"))

    journal.add(SubmissionEvent("s003", "lab_01", 1, 98.0))
    journal.add(AttendanceEvent("s003", "2026-10-01", True))
    journal.add(SubmissionEvent("s003", "lab_02", 1, 100.0))

    # Дедлайн (практическое расширение)
    journal.add(DeadlineEvent("all", "PYTHON-101", "lab_03", "2026-11-01"))

    print(f"{journal}")
    print(f"len(journal) = {len(journal)}")

    # ============================================================
    # Выборка событий одного студента
    # ============================================================
    print("\n=== События студента s001 ===")
    for event in journal.events_for_student("s001"):
        print(f"  {event.describe()}")

    # ============================================================
    # Выборка событий одного типа
    # ============================================================
    print("\n=== Только события сдачи ===")
    for event in journal.events_by_type(SubmissionEvent):
        print(f"  {event.describe()}")

    # ============================================================
    # Срез журнала
    # ============================================================
    print("\n=== Срез журнала [2:5] ===")
    for event in journal[2:5]:
        print(f"  {event.describe()}")

    # ============================================================
    # Временная шкала (полиморфизм)
    # ============================================================
    print("\n=== Временная шкала всех событий ===")
    print(render_timeline(journal))

    # ============================================================
    # Статистика по ScoreView
    # ============================================================
    print("\n=== Статистика по ScoreView ===")
    scores = ScoreView(journal)

    # Собираем в список для статистики
    scores_list = list(scores)
    print(f"Все баллы: {scores_list}")

    # Повторный обход работает!
    scores_list_2 = list(scores)
    print(f"Повторный обход: {scores_list_2}")
    print(f"Обходы совпадают: {scores_list == scores_list_2}")

    # Статистика
    if scores_list:
        total = 0.0
        for s in scores_list:
            total += s
        mean = total / len(scores_list)
        print(f"Средний балл: {mean:.2f}")
        print(f"Минимум: {min(scores_list)}")
        print(f"Максимум: {max(scores_list)}")

    # ============================================================
    # Summary
    # ============================================================
    print("\n=== Summary журнала ===")
    summary = journal.summary()
    print(f"Всего событий: {summary['total']}")
    print(f"По студентам: {summary['by_student']}")
    print(f"По типам: {summary['by_type']}")

    # ============================================================
    # Практическое расширение: DeadlineEvent
    # ============================================================
    print("\n=== DeadlineEvent в общей шкале ===")
    print("render_timeline работает с DeadlineEvent БЕЗ изменений:")
    print(render_timeline(journal.events_by_type(DeadlineEvent)))

    # ============================================================
    # FilteredJournalView
    # ============================================================
    print("\n=== FilteredJournalView ===")


    # Фильтр через именованную функцию
    def is_high_score(event: CourseEvent) -> bool:
        return isinstance(event, SubmissionEvent) and event.score >= 90


    high_scores_view = FilteredJournalView(journal, is_high_score)
    print("События с баллом >= 90 (именованная функция):")
    for event in high_scores_view:
        print(f"  {event.describe()}")

    # Повторный обход
    print("Повторный обход того же представления:")
    for event in high_scores_view:
        print(f"  {event.describe()}")

    # Фильтр через lambda
    print("\nСобытия студента s003 (lambda):")
    s003_view = FilteredJournalView(journal, lambda e: e.student_id == "s003")
    for event in s003_view:
        print(f"  {event.describe()}")

    # Фильтр через lambda для посещаемости
    print("\nТолько отсутствующие (lambda):")
    absent_view = FilteredJournalView(
        journal,
        lambda e: isinstance(e, AttendanceEvent) and not e.present
    )
    for event in absent_view:
        print(f"  {event.describe()}")