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
        assert empty_course[-1].student_id == "Борис"
    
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