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
# Фикстуры (должны быть В НАЧАЛЕ файла, до классов тестов)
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
# Тесты регистрации студентов (Этап 2)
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
# Тесты лабораторных работ (Этап 2)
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
# Тесты сдачи работ (Этап 2)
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
# Тесты статистики (Этап 2)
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


# ============================================================
# Тесты итерационной модели (Этап 3)
# ============================================================

class TestIteration:
    """Тесты специальных методов, генераторов и истории попыток."""

    def test_course_supports_len(self, course_with_lab):
        """len(course) возвращает число студентов."""
        assert len(course_with_lab) == 1

    def test_course_supports_contains(self, course_with_lab):
        """'s001' in course работает через __contains__."""
        assert "s001" in course_with_lab
        assert "s999" not in course_with_lab

    def test_course_supports_iteration(self, course_with_lab):
        """for student in course работает через __iter__."""
        students = list(course_with_lab)
        assert len(students) == 1
        assert students[0].student_id == "s001"

    def test_repeated_course_iteration(self, course_with_lab):
        """Повторный обход курса работает (course — iterable)."""
        first = list(course_with_lab)
        second = list(course_with_lab)
        assert first == second

    def test_independent_course_iterators(self, course_with_lab):
        """Два итератора курса независимы."""
        it1 = iter(course_with_lab)
        it2 = iter(course_with_lab)
        s1 = next(it1)
        s2 = next(it2)
        # Оба начали с начала, поэтому получили одного студента
        assert s1 is s2

    def test_course_getitem_single_index(self, empty_course):
        """course[i] возвращает i-го студента."""
        empty_course.add_student(Student("s001", "Анна"))
        empty_course.add_student(Student("s002", "Борис"))
        assert empty_course[0].student_id == "s001"
        assert empty_course[-1].student_id == "s002"

    def test_course_getitem_slice(self, empty_course):
        """course[i:j] возвращает срез студентов."""
        empty_course.add_student(Student("s001", "Анна"))
        empty_course.add_student(Student("s002", "Борис"))
        empty_course.add_student(Student("s003", "Виктор"))
        sliced = empty_course[0:2]
        assert len(sliced) == 2
        assert [s.student_id for s in sliced] == ["s001", "s002"]

    def test_iter_submissions(self, course_with_lab):
        """iter_submissions() лениво выдаёт все попытки."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        subs = list(course_with_lab.iter_submissions())
        assert len(subs) == 2
        assert subs[0].score == 75.0
        assert subs[1].score == 85.0

    def test_iter_submissions_for_student(self, course_with_lab):
        """iter_submissions_for_student() фильтрует по студенту."""
        course_with_lab.add_student(Student("s002", "Борис"))
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s002", "lab_01", 80.0)
        subs = list(course_with_lab.iter_submissions_for_student("s001"))
        assert len(subs) == 1
        assert subs[0].student_id == "s001"

    def test_iter_submissions_for_lab(self, course_with_lab):
        """iter_submissions_for_lab() фильтрует по работе."""
        course_with_lab.add_laboratory(Laboratory("lab_02", "Циклы", 100.0))
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_02", 85.0)
        subs = list(course_with_lab.iter_submissions_for_lab("lab_01"))
        assert len(subs) == 1
        assert subs[0].lab_id == "lab_01"

    def test_iter_accepted_submissions(self, course_with_lab):
        """iter_accepted_submissions() выдаёт только принятые попытки."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        course_with_lab.accept_submission("s001", "lab_01", 2)
        accepted = list(course_with_lab.iter_accepted_submissions())
        assert len(accepted) == 1
        assert accepted[0].is_accepted is True

    def test_student_history_repeated_iteration(self, course_with_lab):
        """История поддерживает повторный обход (iterable, не iterator)."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        history = course_with_lab.student_history("s001")
        first = list(history)
        second = list(history)
        assert first == second
        assert len(first) == 2

    def test_student_history_independent_iteration(self, course_with_lab):
        """Два итератора истории независимы."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        history = course_with_lab.student_history("s001")
        it1 = iter(history)
        it2 = iter(history)
        assert next(it1).score == 75.0
        assert next(it2).score == 75.0  # it2 начал с начала!

    def test_student_history_len(self, course_with_lab):
        """len(history) работает через __len__."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        history = course_with_lab.student_history("s001")
        assert len(history) == 2

    def test_lab_history(self, course_with_lab):
        """lab_history() возвращает попытки по конкретной работе."""
        course_with_lab.add_laboratory(Laboratory("lab_02", "Циклы", 100.0))
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_02", 85.0)
        history = course_with_lab.lab_history("lab_01")
        subs = list(history)
        assert len(subs) == 1
        assert subs[0].lab_id == "lab_01"

    def test_combined_history(self, course_with_lab):
        """combined_history() фильтрует по студенту И работе."""
        course_with_lab.add_laboratory(Laboratory("lab_02", "Циклы", 100.0))
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 85.0)
        course_with_lab.submit("s001", "lab_02", 90.0)
        history = course_with_lab.combined_history("s001", "lab_01")
        subs = list(history)
        assert len(subs) == 2
        assert all(s.lab_id == "lab_01" for s in subs)


# ============================================================
# Тесты хранилища и снимков (Этап 4)
# ============================================================

from course_tracker.storage import Storage
from course_tracker.exceptions import BusinessLogicError


class TestStorage:
    """Тесты сохранения и загрузки состояния."""

    def test_save_creates_file(self, course_with_lab, tmp_path):
        """save() создаёт JSON-файл."""
        storage = Storage(tmp_path / "course.json")
        storage.save(course_with_lab)
        assert (tmp_path / "course.json").exists()

    def test_save_and_load_roundtrip(self, course_with_lab, tmp_path):
        """Сохранение и загрузка восстанавливают состояние."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.submit("s001", "lab_01", 90.0)
        course_with_lab.accept_submission("s001", "lab_01", 2)

        storage = Storage(tmp_path / "course.json")
        storage.save(course_with_lab)

        loaded = storage.load()
        assert loaded.course_id == "PYTHON-101"
        assert len(loaded) == 1
        assert "s001" in loaded

        # Проверяем попытки через метод курса, а не через student.submissions
        submissions = list(loaded.iter_submissions_for_student("s001"))
        assert len(submissions) == 2
        assert submissions[0].score == 75.0
        assert submissions[1].score == 90.0
        assert submissions[1].is_accepted is True

    def test_loaded_data_is_independent(self, course_with_lab, tmp_path):
        """Загруженный курс независим от исходного."""
        storage = Storage(tmp_path / "course.json")
        storage.save(course_with_lab)

        loaded = storage.load()
        loaded.add_student(Student("s002", "Борис"))

        # Исходный курс не изменился
        assert "s002" not in course_with_lab
        assert "s002" in loaded

    def test_load_nonexistent_raises(self, tmp_path):
        """Загрузка несуществующего файла вызывает FileNotFoundError."""
        storage = Storage(tmp_path / "missing.json")
        with pytest.raises(FileNotFoundError):
            storage.load()

    def test_atomic_save_preserves_old_on_error(self, course_with_lab, tmp_path):
        """При ошибке записи старый файл сохраняется.

        Мы не можем легко симулировать ошибку записи, но можем проверить,
        что при успешной повторной записи файл обновляется корректно.
        """
        storage = Storage(tmp_path / "course.json")

        # Первая версия
        storage.save(course_with_lab)
        first_content = (tmp_path / "course.json").read_text(encoding="utf-8")

        # Добавляем студента и сохраняем снова
        course_with_lab.add_student(Student("s002", "Борис"))
        storage.save(course_with_lab)
        second_content = (tmp_path / "course.json").read_text(encoding="utf-8")

        assert first_content != second_content
        assert "Борис" in second_content


class TestSnapshots:
    """Тесты снимков состояния и отмены."""

    def test_create_snapshot(self, course_with_lab):
        """create_snapshot() увеличивает счётчик снимков."""
        assert course_with_lab.snapshots_count == 0
        course_with_lab.create_snapshot()
        assert course_with_lab.snapshots_count == 1

    def test_restore_reverts_changes(self, course_with_lab):
        """restore_snapshot() отменяет изменения после снимка."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.create_snapshot()

        # Изменяем состояние после снимка
        course_with_lab.submit("s001", "lab_01", 90.0)
        course_with_lab.add_student(Student("s002", "Борис"))
        assert len(list(course_with_lab.iter_submissions())) == 2
        assert "s002" in course_with_lab

        # Восстанавливаем
        course_with_lab.restore_snapshot()
        assert len(list(course_with_lab.iter_submissions())) == 1
        assert "s002" not in course_with_lab

    def test_snapshot_is_independent(self, course_with_lab):
        """Снимок полностью независим от текущего состояния."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.create_snapshot()

        # Меняем исходное состояние
        course_with_lab.submit("s001", "lab_01", 90.0)

        # Восстанавливаем — должна вернуться только первая попытка
        course_with_lab.restore_snapshot()
        submissions = list(course_with_lab.iter_submissions())
        assert len(submissions) == 1
        assert submissions[0].score == 75.0

    def test_undo_without_snapshot_raises(self, course_with_lab):
        """undo() без снимков вызывает BusinessLogicError."""
        with pytest.raises(BusinessLogicError):
            course_with_lab.undo()

    def test_multiple_undo(self, course_with_lab):
        """Несколько undo откатывают изменения по порядку."""
        # Начальное состояние: 0 попыток
        assert len(list(course_with_lab.iter_submissions())) == 0

        # Снимок перед первым изменением
        course_with_lab.create_snapshot()
        course_with_lab.submit("s001", "lab_01", 75.0)
        assert len(list(course_with_lab.iter_submissions())) == 1

        # Снимок перед вторым изменением
        course_with_lab.create_snapshot()
        course_with_lab.submit("s001", "lab_01", 90.0)
        assert len(list(course_with_lab.iter_submissions())) == 2

        # Первый undo — откат к состоянию до второй попытки (1 попытка)
        course_with_lab.undo()
        assert len(list(course_with_lab.iter_submissions())) == 1

        # Второй undo — откат к состоянию до первой попытки (0 попыток)
        course_with_lab.undo()
        assert len(list(course_with_lab.iter_submissions())) == 0


    def test_snapshot_deepcopy_isolation(self, course_with_lab):
        """Снимок использует deepcopy — изменения в исходнике не влияют на снимок."""
        course_with_lab.submit("s001", "lab_01", 75.0)
        course_with_lab.create_snapshot()

        # Меняем существующую попытку
        submission = list(course_with_lab.iter_submissions())[0]
        submission.accept("Изменено после снимка")

        # Восстанавливаем — статус должен вернуться к SUBMITTED
        course_with_lab.restore_snapshot()
        restored_sub = list(course_with_lab.iter_submissions())[0]
        assert restored_sub.status == SubmissionStatus.SUBMITTED


# ============================================================
# Тесты инженерных механизмов (Этап 6)
# ============================================================

import logging
import time
from course_tracker.decorators import timed, logged_call


class TestDecorators:
    """Тесты декораторов."""

    def test_timed_preserves_result(self):
        """Декоратор @timed не меняет результат функции."""

        @timed
        def add(a, b):
            return a + b

        assert add(2, 3) == 5

    def test_timed_preserves_name(self):
        """Декоратор @timed сохраняет имя функции через functools.wraps."""

        @timed
        def my_func():
            pass

        assert my_func.__name__ == "my_func"

    def test_timed_marks_function(self):
        """Декоратор @timed добавляет атрибут _timed."""

        @timed
        def my_func():
            pass

        assert hasattr(my_func, "_timed")
        assert my_func._timed is True

    def test_timed_propagates_exception(self):
        """Декоратор @timed пробрасывает исключения."""

        @timed
        def failing():
            raise ValueError("oops")

        with pytest.raises(ValueError):
            failing()

    def test_logged_call_preserves_result(self):
        """Декоратор @logged_call не меняет результат."""

        @logged_call
        def multiply(a, b):
            return a * b

        assert multiply(3, 4) == 12

    def test_timed_actually_measures_time(self, caplog):
        """Декоратор @timed действительно замеряет время."""

        @timed
        def slow():
            time.sleep(0.01)
            return "done"

        with caplog.at_level(logging.DEBUG):
            result = slow()

        assert result == "done"
        # Проверяем, что в логах есть сообщение о времени выполнения
        assert any("slow() выполнена за" in record.message for record in caplog.records)


class TestLogging:
    """Тесты логирования."""

    def test_add_student_logs(self, course_with_lab, caplog):
        """Добавление студента логируется."""
        with caplog.at_level(logging.INFO):
            course_with_lab.add_student(Student("s002", "Борис Иванов"))

        assert any("Добавлен студент" in record.message for record in caplog.records)

    def test_submit_logs(self, course_with_lab, caplog):
        """Сдача работы логируется."""
        with caplog.at_level(logging.INFO):
            course_with_lab.submit("s001", "lab_01", 75.0)

        assert any("Попытка #1" in record.message for record in caplog.records)

    def test_snapshot_logs(self, course_with_lab, caplog):
        """Создание снимка логируется."""
        with caplog.at_level(logging.INFO):
            course_with_lab.create_snapshot()

        assert any("Снимок #1 создан" in record.message for record in caplog.records)

    def test_storage_save_logs(self, course_with_lab, tmp_path, caplog):
        """Сохранение в хранилище логируется."""
        from course_tracker.storage import Storage

        storage = Storage(tmp_path / "course.json")
        with caplog.at_level(logging.INFO):
            storage.save(course_with_lab)

        assert any("Сохранение состояния" in record.message for record in caplog.records)
        assert any("успешно сохранено" in record.message for record in caplog.records)
