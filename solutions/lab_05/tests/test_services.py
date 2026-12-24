"""Модульные тесты для сервиса Course."""

import pytest

from course_tracker.exceptions import (
    ValidationError,
    NotFoundError,
    DuplicateError,
    BusinessLogicError,
)
from course_tracker.models import Student, Laboratory, SubmissionStatus
from course_tracker.course import Course


# ============================================================
# Фикстуры
# ============================================================

@pytest.fixture
def empty_course():
    """Пустой курс."""
    return Course("PYTHON-101")


@pytest.fixture
def course_with_student(empty_course):
    """Курс с одним студентом."""
    empty_course.add_student(Student("s001", "Анна Смирнова", "P3120"))
    return empty_course


@pytest.fixture
def course_with_lab(course_with_student):
    """Курс со студентом и одной лабораторной работой."""
    course_with_student.add_laboratory(
        Laboratory("lab_01", "Базовые типы", 100.0)
    )
    return course_with_student


# ============================================================
# Тесты регистрации студентов
# ============================================================

class TestStudentRegistration:
    def test_add_student(self, empty_course):
        """Студент успешно регистрируется."""
        student = Student("s001", "Анна Смирнова", "P3120")
        empty_course.add_student(student)
        assert "s001" in empty_course
        assert empty_course.get_student("s001") is student

    def test_duplicate_student_rejected(self, course_with_student):
        """Повторная регистрация того же id отклоняется."""
        duplicate = Student("s001", "Другая Анна", "P3121")
        with pytest.raises(DuplicateError):
            course_with_student.add_student(duplicate)

    def test_get_nonexistent_student_raises(self, empty_course):
        """Запрос несуществующего студента вызывает NotFoundError."""
        with pytest.raises(NotFoundError):
            empty_course.get_student("s999")

    def test_list_students_sorted_by_name(self, empty_course):
        """Список студентов отсортирован по имени."""
        empty_course.add_student(Student("s002", "Борис Иванов"))
        empty_course.add_student(Student("s001", "Анна Смирнова"))
        empty_course.add_student(Student("s003", "Виктор Петров"))
        names = [s.full_name for s in empty_course.list_students()]
        assert names == ["Анна Смирнова", "Борис Иванов", "Виктор Петров"]

    def test_search_students_case_insensitive(self, empty_course):
        """Поиск студентов не зависит от регистра."""
        empty_course.add_student(Student("s001", "Анна Смирнова"))
        empty_course.add_student(Student("s002", "Борис Иванов"))
        results = empty_course.search_students("анн")
        assert len(results) == 1
        assert results[0].student_id == "s001"


# ============================================================
# Тесты лабораторных работ
# ============================================================

class TestLaboratoryManagement:
    def test_add_laboratory(self, empty_course):
        """Лабораторная работа успешно добавляется."""
        lab = Laboratory("lab_01", "Базовые типы", 100.0)
        empty_course.add_laboratory(lab)
        assert empty_course.get_laboratory("lab_01") is lab

    def test_duplicate_laboratory_rejected(self, empty_course):
        """Повторное добавление работы с тем же id отклоняется."""
        empty_course.add_laboratory(Laboratory("lab_01", "A", 100.0))
        with pytest.raises(DuplicateError):
            empty_course.add_laboratory(Laboratory("lab_01", "B", 50.0))


# ============================================================
# Тесты сдачи работ
# ============================================================

class TestSubmission:
    def test_submit_assigns_attempt_number(self, course_with_lab):
        """Номер попытки назначается автоматически."""
        sub1 = course_with_lab.submit("s001", "lab_01", 50.0)
        sub2 = course_with_lab.submit("s001", "lab_01", 75.0)
        assert sub1.attempt == 1
        assert sub2.attempt == 2

    def test_submit_to_nonexistent_student_raises(self, course_with_lab):
        """Сдача работы несуществующему студенту отклоняется."""
        with pytest.raises(NotFoundError):
            course_with_lab.submit("s999", "lab_01", 50.0)

    def test_submit_to_nonexistent_lab_raises(self, course_with_student):
        """Сдача несуществующей работы отклоняется."""
        with pytest.raises(NotFoundError):
            course_with_student.submit("s001", "lab_99", 50.0)

    def test_submit_score_out_of_range_raises(self, course_with_lab):
        """Балл вне диапазона отклоняется."""
        with pytest.raises(ValidationError):
            course_with_lab.submit("s001", "lab_01", 150.0)
        with pytest.raises(ValidationError):
            course_with_lab.submit("s001", "lab_01", -10.0)

    def test_submit_by_deactivated_student_raises(self, course_with_lab):
        """Деактивированный студент не может сдавать работы."""
        course_with_lab.get_student("s001").deactivate()
        with pytest.raises(BusinessLogicError):
            course_with_lab.submit("s001", "lab_01", 50.0)

    def test_accept_and_reject_submission(self, course_with_lab):
        """Методы accept/reject меняют статус попытки."""
        sub = course_with_lab.submit("s001", "lab_01", 75.0)
        assert sub.status == SubmissionStatus.SUBMITTED

        course_with_lab.accept_submission("s001", "lab_01", 1, "OK")
        assert sub.status == SubmissionStatus.ACCEPTED
        assert sub.is_accepted is True

        course_with_lab.reject_submission("s001", "lab_01", 1, "Переделать")
        assert sub.status == SubmissionStatus.REJECTED

    def test_multiple_attempts_tracked(self, course_with_lab):
        """Несколько попыток по одной работе корректно сохраняются."""
        course_with_lab.submit("s001", "lab_01", 50.0)
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 90.0)

        submissions = course_with_lab.get_student_submissions("s001")
        assert len(submissions) == 3
        assert [s.attempt for s in submissions] == [1, 2, 3]


# ============================================================
# Тесты статистики
# ============================================================

class TestStatistics:
    def test_student_average(self, course_with_lab):
        """Средний балл студента считается по лучшим попыткам."""
        course_with_lab.add_laboratory(
            Laboratory("lab_02", "Циклы", 100.0)
        )
        course_with_lab.submit("s001", "lab_01", 60.0)
        course_with_lab.submit("s001", "lab_01", 80.0)  # лучшая по lab_01
        course_with_lab.submit("s001", "lab_02", 90.0)

        avg = course_with_lab.student_average("s001")
        assert avg == pytest.approx(85.0)  # (80 + 90) / 2

    def test_student_average_no_submissions(self, course_with_lab):
        """Средний балл без сдач — None."""
        assert course_with_lab.student_average("s001") is None

    def test_student_best_score(self, course_with_lab):
        """Лучший балл по работе определяется корректно."""
        course_with_lab.submit("s001", "lab_01", 50.0)
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 60.0)

        best = course_with_lab.student_best_score("s001", "lab_01")
        assert best == 75.0

    def test_top_students(self, empty_course):
        """Топ студентов сортируется по убыванию среднего балла."""
        empty_course.add_student(Student("s001", "Анна"))
        empty_course.add_student(Student("s002", "Борис"))
        empty_course.add_student(Student("s003", "Виктор"))
        empty_course.add_laboratory(Laboratory("lab_01", "L1", 100.0))

        empty_course.submit("s001", "lab_01", 70.0)
        empty_course.submit("s002", "lab_01", 90.0)
        empty_course.submit("s003", "lab_01", 80.0)

        top = empty_course.top_students(limit=2)
        assert len(top) == 2
        assert top[0][0].student_id == "s002"  # 90
        assert top[1][0].student_id == "s003"  # 80

    def test_missing_laboratories(self, empty_course):
        """Несданные работы определяются корректно."""
        empty_course.add_student(Student("s001", "Анна"))
        empty_course.add_laboratory(Laboratory("lab_01", "L1", 100.0))
        empty_course.add_laboratory(Laboratory("lab_02", "L2", 100.0))
        empty_course.add_laboratory(Laboratory("lab_03", "L3", 100.0))

        # Сдаём и принимаем только lab_01
        sub = empty_course.submit("s001", "lab_01", 80.0)
        empty_course.accept_submission("s001", "lab_01", 1)

        missing = empty_course.missing_laboratories("s001")
        missing_ids = [lab.lab_id for lab in missing]
        assert missing_ids == ["lab_02", "lab_03"]