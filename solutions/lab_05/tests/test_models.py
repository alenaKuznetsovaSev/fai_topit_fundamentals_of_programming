"""Модульные тесты для моделей предметной области."""

import pytest
from datetime import datetime

from course_tracker.exceptions import ValidationError
from course_tracker.models import Student, Laboratory, Submission, SubmissionStatus


# ============================================================
# Тесты модели Student
# ============================================================

class TestStudent:
    """Тесты создания и поведения студента."""

    def test_student_is_created(self):
        """Корректный студент создаётся без ошибок."""
        student = Student("s001", "Анна Смирнова", "P3120")
        assert student.student_id == "s001"
        assert student.full_name == "Анна Смирнова"
        assert student.group == "P3120"
        assert student.is_active is True

    def test_student_rejects_empty_id(self):
        """Пустой идентификатор отклоняется."""
        with pytest.raises(ValidationError):
            Student("", "Анна Смирнова", "P3120")

    def test_student_rejects_whitespace_id(self):
        """Идентификатор из пробелов отклоняется."""
        with pytest.raises(ValidationError):
            Student("   ", "Анна Смирнова", "P3120")

    def test_student_rejects_id_with_spaces(self):
        """Идентификатор с пробелами отклоняется."""
        with pytest.raises(ValidationError):
            Student("s 001", "Анна Смирнова", "P3120")

    def test_student_rejects_empty_name(self):
        """Пустое имя отклоняется."""
        with pytest.raises(ValidationError):
            Student("s001", "", "P3120")

    def test_student_normalizes_whitespace(self):
        """Лишние пробелы в имени нормализуются."""
        student = Student("s001", "  Анна   Смирнова  ", "P3120")
        assert student.full_name == "Анна Смирнова"

    def test_student_deactivation(self):
        """Деактивация меняет флаг is_active."""
        student = Student("s001", "Анна Смирнова", "P3120")
        student.deactivate()
        assert student.is_active is False
        student.activate()
        assert student.is_active is True

    def test_student_default_group(self):
        """Группа по умолчанию — пустая строка."""
        student = Student("s001", "Анна Смирнова")
        assert student.group == ""


# ============================================================
# Тесты модели Laboratory
# ============================================================

class TestLaboratory:
    """Тесты создания и поведения лабораторной работы."""

    def test_laboratory_is_created(self):
        """Корректная лабораторная работа создаётся без ошибок."""
        lab = Laboratory("lab_01", "Базовые типы", 100.0)
        assert lab.lab_id == "lab_01"
        assert lab.title == "Базовые типы"
        assert lab.max_score == 100.0

    def test_laboratory_rejects_empty_id(self):
        """Пустой идентификатор отклоняется."""
        with pytest.raises(ValidationError):
            Laboratory("", "Базовые типы", 100.0)

    def test_laboratory_rejects_empty_title(self):
        """Пустое название отклоняется."""
        with pytest.raises(ValidationError):
            Laboratory("lab_01", "", 100.0)

    def test_laboratory_rejects_non_positive_max_score(self):
        """Неположительный максимальный балл отклоняется."""
        with pytest.raises(ValidationError):
            Laboratory("lab_01", "Базовые типы", 0)
        with pytest.raises(ValidationError):
            Laboratory("lab_01", "Базовые типы", -10)

    def test_laboratory_normalizes_tags(self):
        """Теги нормализуются: приводятся к lower, убираются пустые и повторы."""
        lab = Laboratory(
            "lab_01", "Базовые типы", 100.0,
            tags={"Python", "python", "  ", "TYPES", "types"}
        )
        assert lab.tags == {"python", "types"}

    def test_laboratory_with_deadline(self):
        """Лабораторная работа с дедлайном создаётся корректно."""
        deadline = datetime(2026, 10, 15)
        lab = Laboratory("lab_01", "Базовые типы", 100.0, deadline=deadline)
        assert lab.deadline == deadline


# ============================================================
# Тесты модели Submission
# ============================================================

class TestSubmission:
    """Тесты создания и поведения попытки сдачи."""

    def test_submission_is_created(self):
        """Корректная попытка сдачи создаётся без ошибок."""
        sub = Submission("s001", "lab_01", 1, 87.5, 100.0)
        assert sub.student_id == "s001"
        assert sub.lab_id == "lab_01"
        assert sub.attempt == 1
        assert sub.score == 87.5
        assert sub.status == SubmissionStatus.SUBMITTED

    def test_submission_rejects_too_large_score(self):
        """Балл больше максимального отклоняется."""
        with pytest.raises(ValidationError):
            Submission("s001", "lab_01", 1, 101.0, 100.0)

    def test_submission_rejects_negative_score(self):
        """Отрицательный балл отклоняется."""
        with pytest.raises(ValidationError):
            Submission("s001", "lab_01", 1, -5.0, 100.0)

    def test_submission_rejects_zero_attempt(self):
        """Нулевой номер попытки отклоняется."""
        with pytest.raises(ValidationError):
            Submission("s001", "lab_01", 0, 50.0, 100.0)

    def test_submission_rejects_negative_attempt(self):
        """Отрицательный номер попытки отклоняется."""
        with pytest.raises(ValidationError):
            Submission("s001", "lab_01", -1, 50.0, 100.0)

    def test_submission_boundary_scores(self):
        """Граничные значения балла (0 и max) принимаются."""
        sub_min = Submission("s001", "lab_01", 1, 0.0, 100.0)
        assert sub_min.score == 0.0
        sub_max = Submission("s001", "lab_01", 1, 100.0, 100.0)
        assert sub_max.score == 100.0

    def test_submission_accept_and_reject(self):
        """Методы accept() и reject() меняют статус."""
        sub = Submission("s001", "lab_01", 1, 87.5, 100.0)
        assert sub.status == SubmissionStatus.SUBMITTED

        sub.accept("Отлично!")
        assert sub.status == SubmissionStatus.ACCEPTED
        assert sub.is_accepted is True
        assert sub.comment == "Отлично!"

        sub.reject("Переделать")
        assert sub.status == SubmissionStatus.REJECTED
        assert sub.is_accepted is False

    def test_submission_percentage(self):
        """Вычисление процента от максимального балла."""
        sub = Submission("s001", "lab_01", 1, 75.0, 100.0)
        assert sub.percentage == pytest.approx(75.0)

        sub2 = Submission("s001", "lab_01", 1, 50.0, 200.0)
        assert sub2.percentage == pytest.approx(25.0)

    def test_submission_from_string_status(self):
        """Статус можно задать строкой."""
        sub = Submission(
            "s001", "lab_01", 1, 50.0, 100.0,
            status="accepted"
        )
        assert sub.status == SubmissionStatus.ACCEPTED

    def test_submission_rejects_invalid_status(self):
        """Некорректный статус отклоняется."""
        with pytest.raises(ValidationError):
            Submission(
                "s001", "lab_01", 1, 50.0, 100.0,
                status="invalid_status"
            )
