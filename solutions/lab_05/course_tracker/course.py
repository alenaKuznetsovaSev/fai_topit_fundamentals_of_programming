"""Основной сервис приложения — управление курсом.

Этап 3: добавлены генераторы для ленивой итерации по попыткам,
история попыток как переиспользуемый iterable и поддержка срезов.
"""

from dataclasses import dataclass, field
from typing import Optional, Iterator

from .exceptions import (
    ValidationError,
    NotFoundError,
    DuplicateError,
    BusinessLogicError,
)
from .models import Student, Laboratory, Submission, SubmissionStatus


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
    Поддерживает итерацию, срезы и специальные методы.
    """
    course_id: str
    _students: dict[str, Student] = field(default_factory=dict, repr=False)
    _laboratories: dict[str, Laboratory] = field(default_factory=dict, repr=False)
    _submissions: list[Submission] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if not self.course_id or not self.course_id.strip():
            raise ValidationError("Идентификатор курса не может быть пустым")
        self.course_id = self.course_id.strip()

    # ============================================================
    # Управление студентами
    # ============================================================

    def add_student(self, student: Student) -> None:
        if student.student_id in self._students:
            raise DuplicateError(
                f"Студент с id {student.student_id!r} уже зарегистрирован"
            )
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        if student_id not in self._students:
            raise NotFoundError(f"Студент {student_id!r} не найден")
        return self._students[student_id]

    def list_students(self, active_only: bool = False) -> list[Student]:
        students = self._students.values()
        if active_only:
            students = [s for s in students if s.is_active]
        else:
            students = list(students)
        return sorted(students, key=lambda s: s.full_name)

    def search_students(self, query: str) -> list[Student]:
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
        if lab.lab_id in self._laboratories:
            raise DuplicateError(
                f"Лабораторная работа с id {lab.lab_id!r} уже существует"
            )
        self._laboratories[lab.lab_id] = lab

    def get_laboratory(self, lab_id: str) -> Laboratory:
        if lab_id not in self._laboratories:
            raise NotFoundError(f"Лабораторная работа {lab_id!r} не найдена")
        return self._laboratories[lab_id]

    def list_laboratories(self) -> list[Laboratory]:
        return sorted(self._laboratories.values(), key=lambda l: l.lab_id)

    def search_laboratories(self, query: str) -> list[Laboratory]:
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
        return submission

    def _next_attempt_number(self, student_id: str, lab_id: str) -> int:
        max_attempt = 0
        for sub in self._submissions:
            if sub.student_id == student_id and sub.lab_id == lab_id:
                if sub.attempt > max_attempt:
                    max_attempt = sub.attempt
        return max_attempt + 1

    def accept_submission(
        self, student_id: str, lab_id: str, attempt: int, comment: str = ""
    ) -> Submission:
        submission = self._find_submission(student_id, lab_id, attempt)
        submission.accept(comment)
        return submission

    def reject_submission(
        self, student_id: str, lab_id: str, attempt: int, comment: str = ""
    ) -> Submission:
        submission = self._find_submission(student_id, lab_id, attempt)
        submission.reject(comment)
        return submission

    def _find_submission(
        self, student_id: str, lab_id: str, attempt: int
    ) -> Submission:
        for sub in self._submissions:
            if (sub.student_id == student_id and
                    sub.lab_id == lab_id and
                    sub.attempt == attempt):
                return sub
        raise NotFoundError(
            f"Попытка #{attempt} для {student_id}/{lab_id} не найдена"
        )

    def get_student_submissions(self, student_id: str) -> list[Submission]:
        self.get_student(student_id)
        return sorted(
            [s for s in self._submissions if s.student_id == student_id],
            key=lambda s: (s.lab_id, s.attempt)
        )

    # ============================================================
    # Генераторы для ленивой итерации (Этап 3)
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
    # История попыток (Этап 3)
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
        self.get_student(student_id)
        best_by_lab = self._best_submissions_for_student(student_id)
        if not best_by_lab:
            return None
        total = sum(s.score for s in best_by_lab.values())
        return total / len(best_by_lab)

    def student_best_score(self, student_id: str, lab_id: str) -> Optional[float]:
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
        best: dict[str, Submission] = {}
        for sub in self._submissions:
            if sub.student_id != student_id:
                continue
            if sub.lab_id not in best or sub.score > best[sub.lab_id].score:
                best[sub.lab_id] = sub
        return best

    def top_students(self, limit: int = 3) -> list[tuple[Student, float]]:
        students_with_scores = []
        for student in self._students.values():
            if not student.is_active:
                continue
            avg = self.student_average(student.student_id)
            if avg is not None:
                students_with_scores.append((student, avg))

        students_with_scores.sort(
            key=lambda pair: (-pair[1], pair[0].full_name)
        )
        return students_with_scores[:limit]

    def missing_laboratories(self, student_id: str) -> list[Laboratory]:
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
    # Специальные методы (расширенные на Этапе 3)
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