"""Сохранение и загрузка состояния курса в JSON.

Реализует атомарное сохранение через временный файл + os.replace(),
что гарантирует целостность данных даже при сбое во время записи.
"""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from .course import Course
from .models import Student, Laboratory, Submission, SubmissionStatus


class Storage:
    """Сохранение и загрузка состояния курса.

    Атомарное сохранение реализуется через запись во временный файл
    в той же директории, что и целевой, с последующим os.replace().
    Если запись не удалась — старый файл остаётся нетронутым.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        return self._path

    def save(self, course: Course) -> None:
        """Атомарное сохранение состояния курса в JSON."""
        data = self._serialize(course)

        # Создаём директорию, если её нет
        self._path.parent.mkdir(parents=True, exist_ok=True)

        # Атомарная запись: временный файл в той же директории + replace
        fd, tmp_path = tempfile.mkstemp(
            dir=self._path.parent,
            suffix=".tmp",
            prefix=".course_",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            # Атомарная замена: либо полностью новый файл, либо старый
            os.replace(tmp_path, self._path)
        except Exception:
            # При ошибке — удаляем временный файл
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def load(self) -> Course:
        """Загрузка состояния курса из JSON."""
        with open(self._path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return self._deserialize(data)

    def exists(self) -> bool:
        """Существует ли файл состояния."""
        return self._path.exists()

    # ============================================================
    # Сериализация
    # ============================================================

    def _serialize(self, course: Course) -> dict:
        """Сериализация курса в словарь для JSON."""
        return {
            "course_id": course.course_id,
            "students": [
                self._student_to_dict(s) for s in course._students.values()
            ],
            "laboratories": [
                self._lab_to_dict(l) for l in course._laboratories.values()
            ],
            "submissions": [
                self._submission_to_dict(s) for s in course._submissions
            ],
        }

    def _student_to_dict(self, student: Student) -> dict:
        return {
            "student_id": student.student_id,
            "full_name": student.full_name,
            "group": student.group,
            "registered_at": student.registered_at.isoformat(),
            "is_active": student.is_active,
        }

    def _lab_to_dict(self, lab: Laboratory) -> dict:
        return {
            "lab_id": lab.lab_id,
            "title": lab.title,
            "max_score": lab.max_score,
            "description": lab.description,
            "deadline": lab.deadline.isoformat() if lab.deadline else None,
            "tags": sorted(lab.tags),
        }

    def _submission_to_dict(self, sub: Submission) -> dict:
        return {
            "student_id": sub.student_id,
            "lab_id": sub.lab_id,
            "attempt": sub.attempt,
            "score": sub.score,
            "max_score": sub.max_score,
            "status": sub.status.value,
            "comment": sub.comment,
            "submitted_at": sub.submitted_at.isoformat(),
        }

    # ============================================================
    # Десериализация
    # ============================================================

    def _deserialize(self, data: dict) -> Course:
        """Десериализация курса из словаря."""
        course = Course(data["course_id"])

        for s_data in data.get("students", []):
            student = Student(
                student_id=s_data["student_id"],
                full_name=s_data["full_name"],
                group=s_data.get("group", ""),
            )
            student.registered_at = datetime.fromisoformat(
                s_data["registered_at"]
            )
            student.is_active = s_data.get("is_active", True)
            course.add_student(student)

        for l_data in data.get("laboratories", []):
            lab = Laboratory(
                lab_id=l_data["lab_id"],
                title=l_data["title"],
                max_score=l_data["max_score"],
                description=l_data.get("description", ""),
                tags=set(l_data.get("tags", [])),
            )
            if l_data.get("deadline"):
                lab.deadline = datetime.fromisoformat(l_data["deadline"])
            course.add_laboratory(lab)

        for s_data in data.get("submissions", []):
            submission = Submission(
                student_id=s_data["student_id"],
                lab_id=s_data["lab_id"],
                attempt=s_data["attempt"],
                score=s_data["score"],
                max_score=s_data["max_score"],
                status=SubmissionStatus(s_data["status"]),
                comment=s_data.get("comment", ""),
            )
            submission.submitted_at = datetime.fromisoformat(
                s_data["submitted_at"]
            )
            course._submissions.append(submission)

        return course