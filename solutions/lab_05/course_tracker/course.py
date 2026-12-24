"""Основной сервис приложения — управление курсом.

Этап 4: добавлены снимки состояния и механизм отмены изменений.
"""

import copy
import logging

from dataclasses import dataclass, field
from typing import Optional, Iterator

from .exceptions import (
    ValidationError,
    NotFoundError,
    DuplicateError,
    BusinessLogicError,
)
from .models import Student, Laboratory, Submission, SubmissionStatus

logger = logging.getLogger(__name__)

# ============================================================
# История попыток сдачи (итерируемый объект)
# ============================================================

class SubmissionHistory:
    """История попыток сдачи с фильтрацией.

    Это iterable (не iterator!), поэтому его можно обходить много раз.
    Каждый вызов iter() создаёт новый генератор.

    Инварианты:
    - course — существующий курс.
    - student_id и/или lab_id — опциональные фильтры.
    """

    def __init__(
        self,
        course: "Course",
        student_id: Optional[str] = None,
        lab_id: Optional[str] = None,
    ) -> None:
        self._course = course
        self._student_id = student_id
        self._lab_id = lab_id

    def __iter__(self) -> Iterator[Submission]:
        """Каждый вызов создаёт новый генератор — повторный обход работает."""
        for submission in self._course._submissions:
            if self._student_id and submission.student_id != self._student_id:
                continue
            if self._lab_id and submission.lab_id != self._lab_id:
                continue
            yield submission

    def __len__(self) -> int:
        """Количество попыток в истории (ленивый подсчёт)."""
        return sum(1 for _ in self)

    def __repr__(self) -> str:
        filters = []
        if self._student_id:
            filters.append(f"student={self._student_id!r}")
        if self._lab_id:
            filters.append(f"lab={self._lab_id!r}")
        return f"SubmissionHistory({', '.join(filters)})"


# ============================================================
# Основной сервис
# ============================================================

@dataclass
class Course:
    """Учебный курс.

    Объединяет студентов, лабораторные работы и попытки сдачи.
    Предоставляет операции регистрации, поиска, сдачи и статистики.
    Поддерживает итерацию, срезы, снимки состояния и отмену изменений.

    Инварианты:
    - Каждый student_id уникален.
    - Каждый lab_id уникален.
    - Попытки сдачи связаны с существующими студентами и работами.
    - Номер попытки для пары (student_id, lab_id) назначается автоматически.
    """
    course_id: str
    _students: dict[str, Student] = field(default_factory=dict, repr=False)
    _laboratories: dict[str, Laboratory] = field(default_factory=dict, repr=False)
    _submissions: list[Submission] = field(default_factory=list, repr=False)
    _snapshots: list[dict] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if not self.course_id or not self.course_id.strip():
            raise ValidationError("Идентификатор курса не может быть пустым")
        self.course_id = self.course_id.strip()

    # ============================================================
    # Управление студентами
    # ============================================================

    def add_student(self, student: Student) -> None:
        """Регистрирует студента в курсе.

        Raises:
            DuplicateError: если студент с таким id уже есть.
        """
        if student.student_id in self._students:
            raise DuplicateError(
                f"Студент с id {student.student_id!r} уже зарегистрирован"
            )
        self._students[student.student_id] = student
        logger.info("Добавлен студент: %s (%s)", student.full_name, student.student_id)

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента по id.

        Raises:
            NotFoundError: если студент не найден.
        """
        if student_id not in self._students:
            raise NotFoundError(f"Студент {student_id!r} не найден")
        return self._students[student_id]

    def list_students(self, active_only: bool = False) -> list[Student]:
        """Возвращает список студентов, отсортированный по имени."""
        students = self._students.values()
        if active_only:
            students = [s for s in students if s.is_active]
        else:
            students = list(students)
        return sorted(students, key=lambda s: s.full_name)

    def search_students(self, query: str) -> list[Student]:
        """Ищет студентов по подстроке в имени (без учёта регистра)."""
        query_lower = query.lower()
        return sorted(
            [s for s in self._students.values()
             if query_lower in s.full_name.lower()],
            key=lambda s: s.full_name
        )

    # ============================================================
    # Управление лабораторными работами
    # ============================================================

    def add_laboratory(self, lab: Laboratory) -> None:
        """Добавляет лабораторную работу.

        Raises:
            DuplicateError: если работа с таким id уже есть.
        """
        if lab.lab_id in self._laboratories:
            raise DuplicateError(
                f"Лабораторная работа с id {lab.lab_id!r} уже существует"
            )
        self._laboratories[lab.lab_id] = lab

    def get_laboratory(self, lab_id: str) -> Laboratory:
        """Возвращает лабораторную работу по id.

        Raises:
            NotFoundError: если работа не найдена.
        """
        if lab_id not in self._laboratories:
            raise NotFoundError(f"Лабораторная работа {lab_id!r} не найдена")
        return self._laboratories[lab_id]

    def list_laboratories(self) -> list[Laboratory]:
        """Возвращает список лабораторных работ, отсортированный по id."""
        return sorted(self._laboratories.values(), key=lambda l: l.lab_id)

    def search_laboratories(self, query: str) -> list[Laboratory]:
        """Ищет работы по подстроке в названии, описании или тегах."""
        query_lower = query.lower()
        results = []
        for lab in self._laboratories.values():
            if (query_lower in lab.title.lower() or
                    query_lower in lab.description.lower() or
                    any(query_lower in tag for tag in lab.tags)):
                results.append(lab)
        return sorted(results, key=lambda l: l.lab_id)

    # ============================================================
    # Сдача работ
    # ============================================================

    def submit(
        self,
        student_id: str,
        lab_id: str,
        score: float,
        comment: str = "",
    ) -> Submission:
        """Регистрирует попытку сдачи.

        Автоматически назначает номер попытки.

        Raises:
            NotFoundError: если студент или работа не найдены.
            BusinessLogicError: если студент деактивирован.
            ValidationError: если балл вне диапазона.
        """
        student = self.get_student(student_id)
        lab = self.get_laboratory(lab_id)

        if not student.is_active:
            raise BusinessLogicError(
                f"Студент {student_id!r} деактивирован и не может сдавать работы"
            )

        if not (0 <= score <= lab.max_score):
            raise ValidationError(
                f"Балл {score} вне диапазона [0, {lab.max_score}]"
            )

        # Определяем номер попытки
        attempt = self._next_attempt_number(student_id, lab_id)

        submission = Submission(
            student_id=student_id,
            lab_id=lab_id,
            attempt=attempt,
            score=score,
            max_score=lab.max_score,
            comment=comment,
        )
        self._submissions.append(submission)
        logger.info(
            "Попытка #%d: %s → %s, %.1f/%.1f",
            submission.attempt, student_id, lab_id, score, lab.max_score,
        )
        return submission

    def _next_attempt_number(self, student_id: str, lab_id: str) -> int:
        """Возвращает следующий номер попытки для пары (student_id, lab_id)."""
        max_attempt = 0
        for sub in self._submissions:
            if sub.student_id == student_id and sub.lab_id == lab_id:
                if sub.attempt > max_attempt:
                    max_attempt = sub.attempt
        return max_attempt + 1

    def accept_submission(
        self, student_id: str, lab_id: str, attempt: int, comment: str = ""
    ) -> Submission:
        """Принимает попытку сдачи.

        Raises:
            NotFoundError: если попытка не найдена.
        """
        submission = self._find_submission(student_id, lab_id, attempt)
        submission.accept(comment)
        return submission

    def reject_submission(
        self, student_id: str, lab_id: str, attempt: int, comment: str = ""
    ) -> Submission:
        """Отклоняет попытку сдачи."""
        submission = self._find_submission(student_id, lab_id, attempt)
        submission.reject(comment)
        return submission

    def _find_submission(
        self, student_id: str, lab_id: str, attempt: int
    ) -> Submission:
        """Ищет конкретную попытку сдачи."""
        for sub in self._submissions:
            if (sub.student_id == student_id and
                    sub.lab_id == lab_id and
                    sub.attempt == attempt):
                return sub
        raise NotFoundError(
            f"Попытка #{attempt} для {student_id}/{lab_id} не найдена"
        )

    def get_student_submissions(self, student_id: str) -> list[Submission]:
        """Возвращает все попытки студента, отсортированные по lab_id и attempt."""
        self.get_student(student_id)  # проверка существования
        return sorted(
            [s for s in self._submissions if s.student_id == student_id],
            key=lambda s: (s.lab_id, s.attempt)
        )

    # ============================================================
    # Генераторы для ленивой итерации
    # ============================================================

    def iter_submissions(self) -> Iterator[Submission]:
        """Ленивая итерация по всем попыткам сдачи."""
        for submission in self._submissions:
            yield submission

    def iter_submissions_for_student(self, student_id: str) -> Iterator[Submission]:
        """Ленивая итерация по попыткам конкретного студента."""
        self.get_student(student_id)  # проверка существования
        for submission in self._submissions:
            if submission.student_id == student_id:
                yield submission

    def iter_submissions_for_lab(self, lab_id: str) -> Iterator[Submission]:
        """Ленивая итерация по попыткам конкретной работы."""
        self.get_laboratory(lab_id)
        for submission in self._submissions:
            if submission.lab_id == lab_id:
                yield submission

    def iter_accepted_submissions(self) -> Iterator[Submission]:
        """Ленивая итерация по принятым попыткам."""
        for submission in self._submissions:
            if submission.is_accepted:
                yield submission

    # ============================================================
    # История попыток
    # ============================================================

    def student_history(self, student_id: str) -> SubmissionHistory:
        """Возвращает историю попыток студента.

        Поддерживает повторный обход.
        """
        self.get_student(student_id)
        return SubmissionHistory(self, student_id=student_id)

    def lab_history(self, lab_id: str) -> SubmissionHistory:
        """Возвращает историю попыток по конкретной работе."""
        self.get_laboratory(lab_id)
        return SubmissionHistory(self, lab_id=lab_id)

    def combined_history(
        self, student_id: str, lab_id: str
    ) -> SubmissionHistory:
        """Возвращает историю попыток студента по конкретной работе."""
        self.get_student(student_id)
        self.get_laboratory(lab_id)
        return SubmissionHistory(self, student_id=student_id, lab_id=lab_id)

    # ============================================================
    # Статистика
    # ============================================================

    def student_average(self, student_id: str) -> Optional[float]:
        """Средний балл студента по лучшим попыткам. None, если нет сдач."""
        self.get_student(student_id)
        best_by_lab = self._best_submissions_for_student(student_id)
        if not best_by_lab:
            return None
        total = sum(s.score for s in best_by_lab.values())
        return total / len(best_by_lab)

    def student_best_score(self, student_id: str, lab_id: str) -> Optional[float]:
        """Лучший балл студента по конкретной работе. None, если нет сдач."""
        self.get_student(student_id)
        self.get_laboratory(lab_id)
        best = None
        for sub in self._submissions:
            if sub.student_id == student_id and sub.lab_id == lab_id:
                if best is None or sub.score > best:
                    best = sub.score
        return best

    def _best_submissions_for_student(
        self, student_id: str
    ) -> dict[str, Submission]:
        """Возвращает лучшие попытки студента по каждой работе."""
        best: dict[str, Submission] = {}
        for sub in self._submissions:
            if sub.student_id != student_id:
                continue
            if sub.lab_id not in best or sub.score > best[sub.lab_id].score:
                best[sub.lab_id] = sub
        return best

    def top_students(self, limit: int = 3) -> list[tuple[Student, float]]:
        """Возвращает топ студентов по среднему баллу.

        Студенты без сдач не учитываются.
        Возвращает список пар (Student, average_score).
        """
        students_with_scores = []
        for student in self._students.values():
            if not student.is_active:
                continue
            avg = self.student_average(student.student_id)
            if avg is not None:
                students_with_scores.append((student, avg))

        # Сортируем по убыванию среднего, при равенстве — по имени
        students_with_scores.sort(
            key=lambda pair: (-pair[1], pair[0].full_name)
        )
        return students_with_scores[:limit]

    def missing_laboratories(self, student_id: str) -> list[Laboratory]:
        """Возвращает список работ, которые студент ещё не сдал (или не принял)."""
        student = self.get_student(student_id)
        submitted_labs = {
            sub.lab_id for sub in self._submissions
            if sub.student_id == student_id and sub.is_accepted
        }
        return sorted(
            [lab for lab in self._laboratories.values()
             if lab.lab_id not in submitted_labs],
            key=lambda l: l.lab_id
        )

    # ============================================================
    # Снимки состояния и отмена (Этап 4)
    # ============================================================

    def create_snapshot(self) -> None:
        """Создаёт снимок текущего состояния.

        Использует copy.deepcopy() для полной независимости снимка
        от текущего состояния. Снимки хранятся в стеке.
        """
        snapshot = {
            "students": copy.deepcopy(self._students),
            "laboratories": copy.deepcopy(self._laboratories),
            "submissions": copy.deepcopy(self._submissions),
        }
        self._snapshots.append(snapshot)
        logger.info(
            "Снимок #%d создан (студентов: %d, работ: %d, попыток: %d)",
            len(self._snapshots),
            len(snapshot["students"]),
            len(snapshot["laboratories"]),
            len(snapshot["submissions"]),
        )

    def restore_snapshot(self) -> None:
        """Восстанавливает последний снимок.

        Raises:
            BusinessLogicError: если стек снимков пуст.
        """
        if not self._snapshots:
            raise BusinessLogicError("Нет снимков для восстановления")
        snapshot = self._snapshots.pop()
        self._students = snapshot["students"]
        self._laboratories = snapshot["laboratories"]
        self._submissions = snapshot["submissions"]
        logger.info(
            "Снимок восстановлен. Осталось снимков: %d",
            len(self._snapshots),
        )

    def undo(self) -> None:
        """Отменяет последнее изменение (синоним restore_snapshot)."""
        self.restore_snapshot()

    @property
    def snapshots_count(self) -> int:
        """Количество доступных снимков."""
        return len(self._snapshots)

    # ============================================================
    # Специальные методы
    # ============================================================

    def __len__(self) -> int:
        """Число зарегистрированных студентов."""
        return len(self._students)

    def __contains__(self, student_id: str) -> bool:
        """Проверка: зарегистрирован ли студент."""
        return student_id in self._students

    def __iter__(self) -> Iterator[Student]:
        """Обход студентов (в порядке регистрации)."""
        return iter(self._students.values())

    def __getitem__(self, index):
        """Поддержка срезов для студентов.

        Поддерживает как одиночные индексы (course[0]),
        так и срезы (course[1:3]).
        """
        students = list(self._students.values())
        return students[index]

    def __str__(self) -> str:
        return (
            f"Курс {self.course_id}: "
            f"{len(self._students)} студентов, "
            f"{len(self._laboratories)} работ, "
            f"{len(self._submissions)} попыток"
        )

    def __repr__(self) -> str:
        return f"Course({self.course_id!r})"