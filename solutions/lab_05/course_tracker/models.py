"""Модели предметной области: Student, Laboratory, Submission."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from .exceptions import ValidationError


# ============================================================
# Enum для статуса попытки сдачи
# ============================================================

class SubmissionStatus(str, Enum):
    """Статус попытки сдачи лабораторной работы."""
    SUBMITTED = "submitted"  # сдана на проверку
    ACCEPTED = "accepted"  # принята
    REJECTED = "rejected"  # отклонена


# ============================================================
# Модель Student
# ============================================================

@dataclass
class Student:
    """Студент учебного курса.

    Инварианты:
    - student_id: непустая строка без пробелов.
    - full_name: непустая строка.
    - group: учебная группа (может быть пустой).
    - registered_at: дата регистрации.
    - is_active: признак активности (по умолчанию True).
    """
    student_id: str
    full_name: str
    group: str = ""
    registered_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True

    def __post_init__(self) -> None:
        """Проверка инвариантов после инициализации."""
        if not self.student_id or not self.student_id.strip():
            raise ValidationError("Идентификатор студента не может быть пустым")
        if " " in self.student_id:
            raise ValidationError(
                f"Идентификатор студента не должен содержать пробелы: "
                f"{self.student_id!r}"
            )
        if not self.full_name or not self.full_name.strip():
            raise ValidationError("Имя студента не может быть пустым")

        # Нормализация: убираем лишние пробелы
        self.student_id = self.student_id.strip()
        self.full_name = " ".join(self.full_name.split())

    def deactivate(self) -> None:
        """Деактивирует студента (сохраняет в истории)."""
        self.is_active = False

    def activate(self) -> None:
        """Активирует студента."""
        self.is_active = True

    def __str__(self) -> str:
        status = "активен" if self.is_active else "деактивирован"
        return f"{self.full_name} ({self.student_id}, {self.group}, {status})"

    def __repr__(self) -> str:
        return f"Student({self.student_id!r}, {self.full_name!r}, {self.group!r})"


# ============================================================
# Модель Laboratory
# ============================================================

@dataclass
class Laboratory:
    """Лабораторная работа.

    Инварианты:
    - lab_id: непустой идентификатор.
    - title: непустое название.
    - description: краткое описание (может быть пустым).
    - max_score: положительный максимальный балл.
    - deadline: дата окончания приема (может быть None).
    - tags: множество уникальных нормализованных тегов.
    """
    lab_id: str
    title: str
    max_score: float
    description: str = ""
    deadline: Optional[datetime] = None
    tags: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        """Проверка инвариантов после инициализации."""
        if not self.lab_id or not self.lab_id.strip():
            raise ValidationError("Идентификатор работы не может быть пустым")
        if not self.title or not self.title.strip():
            raise ValidationError("Название работы не может быть пустым")
        if self.max_score <= 0:
            raise ValidationError(
                f"Максимальный балл должен быть положительным, "
                f"получено {self.max_score}"
            )

        # Нормализация
        self.lab_id = self.lab_id.strip()
        self.title = " ".join(self.title.split())

        # Нормализация тегов: убираем пустые, приводим к lower, убираем повторы
        normalized_tags = set()
        for tag in self.tags:
            cleaned = tag.strip().lower()
            if cleaned:
                normalized_tags.add(cleaned)
        self.tags = normalized_tags

    def __str__(self) -> str:
        deadline_str = (
            self.deadline.strftime("%Y-%m-%d") if self.deadline else "нет"
        )
        tags_str = ", ".join(sorted(self.tags)) if self.tags else "—"
        return (
            f"{self.lab_id}: {self.title} "
            f"(макс. {self.max_score}, дедлайн: {deadline_str}, "
            f"теги: {tags_str})"
        )

    def __repr__(self) -> str:
        return f"Laboratory({self.lab_id!r}, {self.title!r}, {self.max_score})"


# ============================================================
# Модель Submission
# ============================================================

@dataclass
class Submission:
    """Попытка сдачи лабораторной работы.

    Инварианты:
    - student_id и lab_id: непустые идентификаторы.
    - attempt: положительный номер попытки.
    - score: результат в диапазоне [0, max_score].
    - submitted_at: дата и время сдачи.
    - status: один из SubmissionStatus.
    """
    student_id: str
    lab_id: str
    attempt: int
    score: float
    max_score: float
    status: SubmissionStatus = SubmissionStatus.SUBMITTED
    comment: str = ""
    submitted_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        """Проверка инвариантов после инициализации."""
        if not self.student_id or not self.student_id.strip():
            raise ValidationError("Идентификатор студента не может быть пустым")
        if not self.lab_id or not self.lab_id.strip():
            raise ValidationError("Идентификатор работы не может быть пустым")
        if self.attempt <= 0:
            raise ValidationError(
                f"Номер попытки должен быть положительным, "
                f"получено {self.attempt}"
            )
        if self.max_score <= 0:
            raise ValidationError(
                f"Максимальный балл должен быть положительным, "
                f"получено {self.max_score}"
            )
        if not (0 <= self.score <= self.max_score):
            raise ValidationError(
                f"Результат должен быть в диапазоне [0, {self.max_score}], "
                f"получено {self.score}"
            )

        # Проверяем, что status — валидное значение
        if not isinstance(self.status, SubmissionStatus):
            try:
                self.status = SubmissionStatus(self.status)
            except ValueError:
                raise ValidationError(
                    f"Некорректный статус: {self.status!r}. "
                    f"Допустимые значения: {[s.value for s in SubmissionStatus]}"
                )

        # Нормализация
        self.student_id = self.student_id.strip()
        self.lab_id = self.lab_id.strip()

    def accept(self, comment: str = "") -> None:
        """Принимает попытку."""
        self.status = SubmissionStatus.ACCEPTED
        if comment:
            self.comment = comment

    def reject(self, comment: str = "") -> None:
        """Отклоняет попытку."""
        self.status = SubmissionStatus.REJECTED
        if comment:
            self.comment = comment

    @property
    def is_accepted(self) -> bool:
        """Принята ли попытка."""
        return self.status == SubmissionStatus.ACCEPTED

    @property
    def percentage(self) -> float:
        """Результат в процентах от максимального балла."""
        return (self.score / self.max_score) * 100

    def __str__(self) -> str:
        return (
            f"Попытка #{self.attempt}: {self.student_id} → {self.lab_id}, "
            f"{self.score}/{self.max_score} ({self.percentage:.1f}%), "
            f"статус: {self.status.value}"
        )

    def __repr__(self) -> str:
        return (
            f"Submission({self.student_id!r}, {self.lab_id!r}, "
            f"attempt={self.attempt}, score={self.score})"
        )
