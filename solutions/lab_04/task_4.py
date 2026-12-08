"""
Объектная модель системы сдачи лабораторных работ.
Три класса: Submission, Student, Course.
Демонстрация композиции, dataclass, @property, специальных методов.
"""

from dataclasses import dataclass, field
from typing import Optional


# ============================================================
# Класс Submission (dataclass)
# ============================================================

@dataclass
class Submission:
    """Сдача лабораторной работы.

    Инварианты:
    - student_id и laboratory_id — непустые строки.
    - attempt — положительное целое.
    - score — число в диапазоне [0, 100].
    """
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        """Проверка инвариантов после инициализации."""
        if not self.student_id or not self.student_id.strip():
            raise ValueError("student_id не может быть пустым")
        if not self.laboratory_id or not self.laboratory_id.strip():
            raise ValueError("laboratory_id не может быть пустым")
        if self.attempt <= 0:
            raise ValueError(f"attempt должен быть положительным, получено {self.attempt}")
        if not (0 <= self.score <= 100):
            raise ValueError(f"score должен быть в [0, 100], получено {self.score}")

    def __eq__(self, other: object) -> bool:
        """Сравнение по содержимому."""
        if not isinstance(other, Submission):
            return NotImplemented
        return (self.student_id, self.laboratory_id, self.attempt,
                self.score, self.comment) == (other.student_id, other.laboratory_id,
                                              other.attempt, other.score, other.comment)

    def __lt__(self, other: "Submission") -> bool:
        """Сравнение для сортировки: сначала по attempt, потом по score."""
        if not isinstance(other, Submission):
            return NotImplemented
        if self.attempt != other.attempt:
            return self.attempt < other.attempt
        return self.score < other.score


# ============================================================
# Класс Student
# ============================================================

class Student:
    """Студент курса.

    Инварианты:
    - student_id — непустая строка валидного формата.
    - name — непустая строка.
    - submissions — внутренний список, недоступный для изменения снаружи.
    """

    def __init__(self, student_id: str, name: str) -> None:
        if not self.is_valid_id(student_id):
            raise ValueError(f"Некорректный student_id: {student_id!r}")
        if not name or not name.strip():
            raise ValueError("Имя студента не может быть пустым")

        self._student_id = student_id
        self._name = name
        self._submissions: list[Submission] = []

    # --- Альтернативный конструктор ---

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> "Student":
        """Создаёт студента из полной строки имени.

        Пример: Student.from_full_name("s001", "Анна Смирнова")
        """
        return cls(student_id, full_name.strip())

    # --- Статический метод проверки ---

    @staticmethod
    def is_valid_id(student_id: str) -> bool:
        """Проверяет корректность идентификатора студента.

        Правила: непустая строка, начинается с буквы, содержит только буквы и цифры.
        """
        if not student_id or not student_id.strip():
            return False
        if not student_id[0].isalpha():
            return False
        return all(c.isalnum() for c in student_id)

    # --- Свойства ---

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def submissions(self) -> tuple[Submission, ...]:
        """Возвращает кортеж работ — неизменяемое представление.

        Защита инварианта: снаружи нельзя изменить внутренний список.
        """
        return tuple(self._submissions)

    @property
    def average_score(self) -> Optional[float]:
        """Средний балл по всем работам. None, если работ нет."""
        if not self._submissions:
            return None
        total = 0.0
        for s in self._submissions:
            total += s.score
        return total / len(self._submissions)

    # --- Методы ---

    def add_submission(self, submission: Submission) -> None:
        """Добавляет работу. Проверяет, что работа принадлежит этому студенту."""
        if submission.student_id != self._student_id:
            raise ValueError(
                f"Работа принадлежит студенту {submission.student_id!r}, "
                f"а не {self._student_id!r}"
            )
        self._submissions.append(submission)

    def best_score(self, laboratory_id: str) -> Optional[float]:
        """Лучший балл по конкретной лабораторной. None, если работ нет."""
        best: Optional[float] = None
        for s in self._submissions:
            if s.laboratory_id == laboratory_id:
                if best is None or s.score > best:
                    best = s.score
        return best

    def sorted_submissions(self) -> list[Submission]:
        """Возвращает отсортированный список работ (по attempt, затем по score).

        Исходный порядок не изменяется.
        """
        return sorted(self._submissions)

    # --- Специальные методы ---

    def __len__(self) -> int:
        """Количество попыток сдачи."""
        return len(self._submissions)

    def __iter__(self):
        """Обход работ студента."""
        return iter(self._submissions)

    def __str__(self) -> str:
        """Человекочитаемое представление."""
        avg = self.average_score
        avg_str = f"{avg:.2f}" if avg is not None else "нет данных"
        return f"Студент {self._name} ({self._student_id}): {len(self._submissions)} работ, ср. балл {avg_str}"

    def __repr__(self) -> str:
        """Однозначное представление для отладки."""
        return f"Student({self._student_id!r}, {self._name!r})"


# ============================================================
# Класс Course
# ============================================================

class Course:
    """Учебный курс. Хранит студентов по идентификатору.

    Инварианты:
    - Каждый student_id уникален в рамках курса.
    """

    def __init__(self, course_id: str) -> None:
        if not course_id or not course_id.strip():
            raise ValueError("course_id не может быть пустым")
        self._course_id = course_id
        self._students: dict[str, Student] = {}

    # --- Методы ---

    def add_student(self, student: Student) -> None:
        """Регистрирует студента в курсе."""
        if student.student_id in self._students:
            raise ValueError(f"Студент {student.student_id!r} уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Optional[Student]:
        """Возвращает студента по id или None."""
        return self._students.get(student_id)

    def submit(self, submission: Submission) -> None:
        """Добавляет работу студенту. Студент должен быть зарегистрирован."""
        student = self.get_student(submission.student_id)
        if student is None:
            raise ValueError(
                f"Студент {submission.student_id!r} не зарегистрирован в курсе"
            )
        student.add_submission(submission)

    def top_students(self, limit: int = 3) -> list[Student]:
        """Возвращает топ студентов по среднему баллу.

        Студенты без работ не учитываются.
        """
        with_scores = [
            s for s in self._students.values()
            if s.average_score is not None
        ]
        # Сортируем по убыванию среднего балла
        with_scores.sort(key=lambda s: s.average_score, reverse=True)
        return with_scores[:limit]

    # --- Специальные методы ---

    def __contains__(self, student_id: str) -> bool:
        """Проверка: зарегистрирован ли студент в курсе."""
        return student_id in self._students

    def __len__(self) -> int:
        """Число зарегистрированных студентов."""
        return len(self._students)

    def __iter__(self):
        """Обход студентов курса."""
        return iter(self._students.values())

    def __str__(self) -> str:
        return f"Курс {self._course_id}: {len(self._students)} студентов"

    def __repr__(self) -> str:
        return f"Course({self._course_id!r})"


# ============================================================
# Демонстрационный сценарий
# ============================================================

if __name__ == "__main__":
    print("=== Создание курса и студентов ===\n")

    course = Course("PYTHON-101")
    print(repr(course))

    # Создание студентов разными способами
    anna = Student("s001", "Анна Смирнова")
    boris = Student.from_full_name("s002", "Борис Иванов")
    daria = Student.from_full_name("s003", "Дарья Петрова")

    course.add_student(anna)
    course.add_student(boris)
    course.add_student(daria)
    print(course)

    print("\n=== Сдача работ ===\n")

    # Анна сдала lab_01 дважды
    course.submit(Submission("s001", "lab_01", 1, 75.0, "Первая попытка"))
    course.submit(Submission("s001", "lab_01", 2, 92.0, "Учла замечания"))
    course.submit(Submission("s001", "lab_02", 1, 88.0))

    # Борис сдал только lab_01
    course.submit(Submission("s002", "lab_01", 1, 60.0))

    # Дарья — отличница
    course.submit(Submission("s003", "lab_01", 1, 98.0))
    course.submit(Submission("s003", "lab_02", 1, 100.0))

    print("Студенты после сдачи:")
    for student in course:
        print(f"  {student}")

    print("\n=== Проверка свойств и методов ===\n")

    print(f"anna.submissions: {anna.submissions}")
    print(f"anna.average_score: {anna.average_score:.2f}")
    print(f"anna.best_score('lab_01'): {anna.best_score('lab_01')}")
    print(f"anna.best_score('lab_99'): {anna.best_score('lab_99')}")
    print(f"len(anna): {len(anna)}")

    print("\n=== Проверка защиты инварианта ===\n")

    try:
        anna.submissions.append(Submission("s001", "lab_99", 1, 50.0))
    except AttributeError as e:
        print(f"✓ Попытка изменить submissions снаружи провалилась: {e}")

    print("\n=== Сортировка работ ===\n")

    print("Отсортированные работы Анны (по attempt, затем по score):")
    for s in anna.sorted_submissions():
        print(f"  {s.laboratory_id}, attempt={s.attempt}, score={s.score}")
    print("Исходный порядок не изменён:")
    for s in anna.submissions:
        print(f"  {s.laboratory_id}, attempt={s.attempt}, score={s.score}")

    print("\n=== Топ студентов ===\n")

    top = course.top_students(limit=2)
    print("Топ-2 студентов по среднему баллу:")
    for i, student in enumerate(top, 1):
        print(f"  {i}. {student.name}: {student.average_score:.2f}")

    print("\n=== Оператор in и проверка валидности id ===\n")

    print(f"'s001' in course: {'s001' in course}")
    print(f"'s999' in course: {'s999' in course}")
    print(f"Student.is_valid_id('s001'): {Student.is_valid_id('s001')}")
    print(f"Student.is_valid_id('1abc'): {Student.is_valid_id('1abc')}")
    print(f"Student.is_valid_id(''): {Student.is_valid_id('')}")

    print("\n=== Проверка инвариантов Submission ===\n")

    try:
        Submission("s001", "lab_01", 0, 50.0)
    except ValueError as e:
        print(f"✓ attempt=0 отклонён: {e}")

    try:
        Submission("s001", "lab_01", 1, 150.0)
    except ValueError as e:
        print(f"✓ score=150 отклонён: {e}")

    try:
        Submission("", "lab_01", 1, 50.0)
    except ValueError as e:
        print(f"✓ пустой student_id отклонён: {e}")

    print("\n=== Сравнение Submission ===\n")

    s1 = Submission("s001", "lab_01", 1, 75.0)
    s2 = Submission("s001", "lab_01", 1, 75.0)
    s3 = Submission("s001", "lab_01", 2, 90.0)
    print(f"s1 == s2: {s1 == s2}")
    print(f"s1 == s3: {s1 == s3}")
    print(f"s1 < s3 (по attempt): {s1 < s3}")