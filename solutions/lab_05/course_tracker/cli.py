"""Консольный интерфейс приложения CourseTracker.

CLI отвечает только за:
- ввод/вывод,
- разбор команд,
- вызов сервисного слоя.

Вся бизнес-логика находится в course.py и storage.py.
"""

import shlex
import sys
from datetime import datetime
from pathlib import Path

from .course import Course
from .exceptions import (
    CourseTrackerError,
    ValidationError,
    NotFoundError,
    DuplicateError,
    BusinessLogicError,
)
from .models import Student, Laboratory, SubmissionStatus
from .storage import Storage

# Путь к файлу состояния по умолчанию
DEFAULT_STORAGE_PATH = Path("data/course.json")


# ============================================================
# Разбор команд
# ============================================================

def parse_command(line: str) -> list[str]:
    """Разбирает строку команды через shlex.split().

    Поддерживает кавычки для аргументов с пробелами.
    Пустая строка возвращает пустой список.
    """
    line = line.strip()
    if not line:
        return []
    try:
        return shlex.split(line)
    except ValueError as e:
        raise ValidationError(f"Ошибка разбора команды: {e}")


# ============================================================
# Обработчики команд
# ============================================================

def cmd_help(course: Course, args: list[str]) -> None:
    """Выводит справку по командам."""
    print("\nДоступные команды:")
    print("  help                                    — показать справку")
    print("  exit                                    — сохранить и выйти")
    print()
    print("  Студенты:")
    print("    student add <id> <\"имя\"> [группа]     — добавить студента")
    print("    student list                          — список студентов")
    print("    student show <id>                     — информация о студенте")
    print("    student search <подстрока>            — поиск по имени")
    print("    student deactivate <id>               — деактивировать")
    print("    student activate <id>                 — активировать")
    print()
    print("  Лабораторные работы:")
    print("    lab add <id> <\"название\"> <макс_балл> [дедлайн] [теги]")
    print("    lab list                              — список работ")
    print("    lab show <id>                         — информация о работе")
    print("    lab search <подстрока>                — поиск по названию/тегам")
    print()
    print("  Попытки сдачи:")
    print("    submit <студент> <работа> <балл> [\"комментарий\"]")
    print("    submission accept <студент> <работа> <номер> [\"комментарий\"]")
    print("    submission reject <студент> <работа> <номер> [\"комментарий\"]")
    print("    history <студент>                     — история попыток")
    print()
    print("  Отчёты:")
    print("    report student <id>                   — отчёт по студенту")
    print("    report group                          — отчёт по группе")
    print("    report lab <id>                       — отчёт по работе")
    print("    report missing                        — несданные работы")
    print("    top [N]                               — топ студентов")
    print()
    print("  Импорт/экспорт:")
    print("    import students <файл.csv>            — импорт студентов")
    print("    import submissions <файл.csv>         — импорт попыток")
    print("    export json <файл>                    — экспорт в JSON")
    print("    export csv <файл>                     — экспорт в CSV")
    print("    save                                  — сохранить состояние")
    print()
    print("  История:")
    print("    snapshot create                       — создать снимок")
    print("    snapshot restore                      — восстановить снимок")
    print("    undo                                  — отменить последнее")
    print()
    print("  Прочее:")
    print("    memory                                — информация о памяти")
    print()


def cmd_exit(course: Course, args: list[str], storage: Storage) -> bool:
    """Сохраняет состояние и возвращает True для выхода из цикла."""
    try:
        storage.save(course)
        print("Состояние сохранено. Работа завершена.")
    except Exception as e:
        print(f"⚠️  Ошибка сохранения: {e}")
        print("Всё равно завершаю работу.")
    return True


# ---------- Студенты ----------

def cmd_student(course: Course, args: list[str]) -> None:
    """Обработчик команд для студентов."""
    if not args:
        print("Использование: student <add|list|show|search|deactivate|activate> [...]")
        return

    subcommand = args[0]
    rest = args[1:]

    match subcommand:
        case "add":
            if len(rest) < 2:
                print("Использование: student add <id> <\"имя\"> [группа]")
                return
            student_id = rest[0]
            full_name = rest[1]
            group = rest[2] if len(rest) > 2 else ""
            course.create_snapshot()
            student = Student(student_id, full_name, group)
            course.add_student(student)
            print(f"✓ Студент {student_id} добавлен.")

        case "list":
            students = course.list_students()
            if not students:
                print("Студентов нет.")
                return
            print(f"\n{'ID':<10} {'Имя':<25} {'Группа':<10} {'Статус':<12}")
            print("-" * 60)
            for s in students:
                status = "активен" if s.is_active else "деактив."
                print(f"{s.student_id:<10} {s.full_name:<25} {s.group or '—':<10} {status:<12}")

        case "show":
            if not rest:
                print("Использование: student show <id>")
                return
            student_id = rest[0]
            student = course.get_student(student_id)
            print(f"\nСтудент: {student.full_name}")
            print(f"  ID: {student.student_id}")
            print(f"  Группа: {student.group or '—'}")
            print(f"  Статус: {'активен' if student.is_active else 'деактивирован'}")
            print(f"  Зарегистрирован: {student.registered_at:%Y-%m-%d %H:%M}")
            avg = course.student_average(student_id)
            if avg is not None:
                print(f"  Средний балл: {avg:.2f}")
            submissions = course.get_student_submissions(student_id)
            print(f"  Попыток сдачи: {len(submissions)}")

        case "search":
            if not rest:
                print("Использование: student search <подстрока>")
                return
            query = " ".join(rest)
            results = course.search_students(query)
            if not results:
                print(f"Студенты по запросу '{query}' не найдены.")
                return
            print(f"\nНайдено студентов: {len(results)}")
            for s in results:
                print(f"  {s.student_id}: {s.full_name} ({s.group or '—'})")

        case "deactivate":
            if not rest:
                print("Использование: student deactivate <id>")
                return
            course.create_snapshot()
            student = course.get_student(rest[0])
            student.deactivate()
            print(f"✓ Студент {rest[0]} деактивирован.")

        case "activate":
            if not rest:
                print("Использование: student activate <id>")
                return
            course.create_snapshot()
            student = course.get_student(rest[0])
            student.activate()
            print(f"✓ Студент {rest[0]} активирован.")

        case _:
            print(f"Неизвестная подкоманда: {subcommand}")


# ---------- Лабораторные работы ----------

def cmd_lab(course: Course, args: list[str]) -> None:
    """Обработчик команд для лабораторных работ."""
    if not args:
        print("Использование: lab <add|list|show|search> [...]")
        return

    subcommand = args[0]
    rest = args[1:]

    match subcommand:
        case "add":
            if len(rest) < 3:
                print("Использование: lab add <id> <\"название\"> <макс_балл> [дедлайн] [теги]")
                return
            lab_id = rest[0]
            title = rest[1]
            try:
                max_score = float(rest[2])
            except ValueError:
                print(f"Ошибка: некорректный максимальный балл '{rest[2]}'")
                return

            deadline = None
            if len(rest) > 3 and rest[3] != "":
                try:
                    deadline = datetime.strptime(rest[3], "%Y-%m-%d")
                except ValueError:
                    print(f"Ошибка: некорректная дата '{rest[3]}'. Формат: YYYY-MM-DD")
                    return

            tags = set()
            if len(rest) > 4:
                tags = {t.strip() for t in rest[4].split(",") if t.strip()}

            course.create_snapshot()
            lab = Laboratory(lab_id, title, max_score, deadline=deadline, tags=tags)
            course.add_laboratory(lab)
            print(f"✓ Лабораторная работа {lab_id} добавлена.")

        case "list":
            labs = course.list_laboratories()
            if not labs:
                print("Лабораторных работ нет.")
                return
            print(f"\n{'ID':<12} {'Название':<30} {'Макс':<8} {'Дедлайн':<12} {'Теги'}")
            print("-" * 80)
            for lab in labs:
                deadline_str = lab.deadline.strftime("%Y-%m-%d") if lab.deadline else "—"
                tags_str = ", ".join(sorted(lab.tags)) if lab.tags else "—"
                print(f"{lab.lab_id:<12} {lab.title:<30} {lab.max_score:<8.0f} {deadline_str:<12} {tags_str}")

        case "show":
            if not rest:
                print("Использование: lab show <id>")
                return
            lab = course.get_laboratory(rest[0])
            print(f"\nЛабораторная работа: {lab.title}")
            print(f"  ID: {lab.lab_id}")
            print(f"  Максимальный балл: {lab.max_score}")
            print(f"  Описание: {lab.description or '—'}")
            if lab.deadline:
                print(f"  Дедлайн: {lab.deadline:%Y-%m-%d}")
            if lab.tags:
                print(f"  Теги: {', '.join(sorted(lab.tags))}")

        case "search":
            if not rest:
                print("Использование: lab search <подстрока>")
                return
            query = " ".join(rest)
            results = course.search_laboratories(query)
            if not results:
                print(f"Работы по запросу '{query}' не найдены.")
                return
            print(f"\nНайдено работ: {len(results)}")
            for lab in results:
                print(f"  {lab.lab_id}: {lab.title} (макс. {lab.max_score})")

        case _:
            print(f"Неизвестная подкоманда: {subcommand}")


# ---------- Попытки сдачи ----------

def cmd_submit(course: Course, args: list[str]) -> None:
    """Регистрация попытки сдачи."""
    if len(args) < 3:
        print("Использование: submit <студент> <работа> <балл> [\"комментарий\"]")
        return

    student_id = args[0]
    lab_id = args[1]
    try:
        score = float(args[2])
    except ValueError:
        print(f"Ошибка: некорректный балл '{args[2]}'")
        return
    comment = " ".join(args[3:]) if len(args) > 3 else ""

    course.create_snapshot()
    submission = course.submit(student_id, lab_id, score, comment)
    print(f"✓ Сохранена попытка № {submission.attempt} ({score}/{submission.max_score}).")


def cmd_submission(course: Course, args: list[str]) -> None:
    """Обработка accept/reject."""
    if len(args) < 4:
        print("Использование: submission <accept|reject> <студент> <работа> <номер> [\"комментарий\"]")
        return

    action = args[0]
    student_id = args[1]
    lab_id = args[2]
    try:
        attempt = int(args[3])
    except ValueError:
        print(f"Ошибка: некорректный номер попытки '{args[3]}'")
        return
    comment = " ".join(args[4:]) if len(args) > 4 else ""

    course.create_snapshot()
    if action == "accept":
        course.accept_submission(student_id, lab_id, attempt, comment)
        print(f"✓ Попытка #{attempt} принята.")
    elif action == "reject":
        course.reject_submission(student_id, lab_id, attempt, comment)
        print(f"✓ Попытка #{attempt} отклонена.")
    else:
        print(f"Неизвестное действие: {action}")


def cmd_history(course: Course, args: list[str]) -> None:
    """История попыток студента."""
    if not args:
        print("Использование: history <студент>")
        return
    student_id = args[0]
    submissions = course.get_student_submissions(student_id)
    if not submissions:
        print(f"У студента {student_id} нет попыток сдачи.")
        return
    print(f"\nИстория попыток студента {student_id}:")
    print(f"{'№':<4} {'Работа':<12} {'Балл':<12} {'Статус':<12} {'Комментарий'}")
    print("-" * 60)
    for s in submissions:
        print(f"{s.attempt:<4} {s.lab_id:<12} {s.score}/{s.max_score:<8} {s.status.value:<12} {s.comment or '—'}")


# ---------- Отчёты ----------

def cmd_report(course: Course, args: list[str]) -> None:
    """Обработчик отчётов."""
    if not args:
        print("Использование: report <student|group|lab|missing>")
        return

    subcommand = args[0]
    rest = args[1:]

    match subcommand:
        case "student":
            if not rest:
                print("Использование: report student <id>")
                return
            student_id = rest[0]
            student = course.get_student(student_id)
            submissions = course.get_student_submissions(student_id)
            avg = course.student_average(student_id)
            missing = course.missing_laboratories(student_id)

            print(f"\n{'=' * 60}")
            print(f"Отчёт по студенту: {student.full_name} ({student_id})")
            print(f"{'=' * 60}")
            print(f"Группа: {student.group or '—'}")
            print(f"Статус: {'активен' if student.is_active else 'деактивирован'}")
            print(f"Всего попыток: {len(submissions)}")
            if avg is not None:
                print(f"Средний балл: {avg:.2f}")
            else:
                print("Средний балл: нет данных")

            if missing:
                print(f"\nНесданные работы ({len(missing)}):")
                for lab in missing:
                    print(f"  • {lab.lab_id}: {lab.title}")
            else:
                print("\n✓ Все работы сданы!")

        case "group":
            students = list(course)
            if not students:
                print("Студентов нет.")
                return
            print(f"\n{'=' * 60}")
            print(f"Отчёт по группе (курс {course.course_id})")
            print(f"{'=' * 60}")
            print(f"Всего студентов: {len(students)}")
            active = sum(1 for s in students if s.is_active)
            print(f"Активных: {active}")

            # Подсчёт по категориям
            categories = {"отличный": 0, "хороший": 0, "удовлетворительный": 0, "недостаточный": 0, "нет данных": 0}
            for s in students:
                if not s.is_active:
                    continue
                avg = course.student_average(s.student_id)
                if avg is None:
                    categories["нет данных"] += 1
                elif avg >= 90:
                    categories["отличный"] += 1
                elif avg >= 75:
                    categories["хороший"] += 1
                elif avg >= 60:
                    categories["удовлетворительный"] += 1
                else:
                    categories["недостаточный"] += 1

            print("\nРаспределение по категориям:")
            for cat, count in categories.items():
                if count > 0:
                    print(f"  {cat}: {count}")

        case "lab":
            if not rest:
                print("Использование: report lab <id>")
                return
            lab = course.get_laboratory(rest[0])
            submissions = list(course.iter_submissions_for_lab(lab.lab_id))
            print(f"\n{'=' * 60}")
            print(f"Отчёт по работе: {lab.title} ({lab.lab_id})")
            print(f"{'=' * 60}")
            print(f"Максимальный балл: {lab.max_score}")
            print(f"Всего попыток: {len(submissions)}")
            if submissions:
                scores = [s.score for s in submissions]
                avg = sum(scores) / len(scores)
                print(f"Средний балл по всем попыткам: {avg:.2f}")
                accepted = sum(1 for s in submissions if s.is_accepted)
                print(f"Принятых попыток: {accepted}")

        case "missing":
            print(f"\n{'=' * 60}")
            print("Несданные работы по студентам")
            print(f"{'=' * 60}")
            for student in course.list_students():
                if not student.is_active:
                    continue
                missing = course.missing_laboratories(student.student_id)
                if missing:
                    print(f"\n{student.full_name} ({student.student_id}):")
                    for lab in missing:
                        print(f"  • {lab.lab_id}: {lab.title}")

        case _:
            print(f"Неизвестная подкоманда: {subcommand}")


def cmd_top(course: Course, args: list[str]) -> None:
    """Топ студентов."""
    limit = 3
    if args:
        try:
            limit = int(args[0])
        except ValueError:
            print(f"Ошибка: некорректное число '{args[0]}'")
            return

    top = course.top_students(limit)
    if not top:
        print("Нет студентов с результатами.")
        return

    print(f"\n{'=' * 60}")
    print(f"Топ-{limit} студентов по среднему баллу")
    print(f"{'=' * 60}")
    for i, (student, avg) in enumerate(top, 1):
        print(f"  {i}. {student.full_name} ({student.student_id}): {avg:.2f}")


# ---------- Импорт/экспорт ----------

def cmd_import(course: Course, args: list[str]) -> None:
    """Импорт из CSV."""
    if len(args) < 2:
        print("Использование: import <students|submissions> <файл.csv>")
        return

    kind = args[0]
    filepath = Path(args[1])

    if not filepath.exists():
        print(f"Файл {filepath} не найден.")
        return

    course.create_snapshot()
    accepted = 0
    rejected = 0

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            print("Файл пуст.")
            return

        # Пропускаем заголовок, если есть
        start_idx = 1 if lines[0].strip().lower().startswith(("id", "student", "лаб")) else 0

        for line_num, line in enumerate(lines[start_idx:], start=start_idx + 1):
            line = line.strip()
            if not line:
                continue
            try:
                parts = line.split(",")
                if kind == "students":
                    if len(parts) < 2:
                        raise ValueError("Недостаточно полей")
                    student_id = parts[0].strip()
                    full_name = parts[1].strip()
                    group = parts[2].strip() if len(parts) > 2 else ""
                    student = Student(student_id, full_name, group)
                    course.add_student(student)
                    accepted += 1
                elif kind == "submissions":
                    if len(parts) < 4:
                        raise ValueError("Недостаточно полей")
                    student_id = parts[0].strip()
                    lab_id = parts[1].strip()
                    score = float(parts[2].strip())
                    comment = parts[3].strip() if len(parts) > 3 else ""
                    course.submit(student_id, lab_id, score, comment)
                    accepted += 1
                else:
                    print(f"Неизвестный тип импорта: {kind}")
                    return
            except (CourseTrackerError, ValueError) as e:
                rejected += 1
                print(f"  ⚠️  Строка {line_num}: {e}")
    except Exception as e:
        print(f"Ошибка чтения файла: {e}")
        course.restore_snapshot()
        return

    print(f"\n✓ Импорт завершён. Принято: {accepted}, отклонено: {rejected}")


def cmd_export(course: Course, args: list[str]) -> None:
    """Экспорт в JSON или CSV."""
    if len(args) < 2:
        print("Использование: export <json|csv> <файл>")
        return

    fmt = args[0]
    filepath = Path(args[1])
    filepath.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "json":
        storage = Storage(filepath)
        storage.save(course)
        print(f"✓ Данные экспортированы в {filepath}")
    elif fmt == "csv":
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("student_id,lab_id,attempt,score,max_score,status,comment\n")
            for sub in course.iter_submissions():
                comment = sub.comment.replace(",", ";")
                f.write(
                    f"{sub.student_id},{sub.lab_id},{sub.attempt},{sub.score},{sub.max_score},{sub.status.value},{comment}\n")
        print(f"✓ Попытки экспортированы в {filepath}")
    else:
        print(f"Неизвестный формат: {fmt}")


def cmd_save(course: Course, storage: Storage) -> None:
    """Сохранение состояния."""
    try:
        storage.save(course)
        print(f"✓ Состояние сохранено в {storage.path}")
    except Exception as e:
        print(f"⚠️  Ошибка сохранения: {e}")


# ---------- Снимки ----------

def cmd_snapshot(course: Course, args: list[str]) -> None:
    """Управление снимками."""
    if not args:
        print("Использование: snapshot <create|restore>")
        return

    match args[0]:
        case "create":
            course.create_snapshot()
            print(f"✓ Снимок создан. Всего снимков: {course.snapshots_count}")
        case "restore":
            try:
                course.restore_snapshot()
                print(f"✓ Снимок восстановлен. Осталось снимков: {course.snapshots_count}")
            except BusinessLogicError as e:
                print(f"⚠️  {e}")
        case _:
            print(f"Неизвестная подкоманда: {args[0]}")


def cmd_undo(course: Course) -> None:
    """Отмена последнего изменения."""
    try:
        course.undo()
        print(f"✓ Последнее изменение отменено. Осталось снимков: {course.snapshots_count}")
    except BusinessLogicError as e:
        print(f"⚠️  {e}")


# ---------- Память ----------

def cmd_memory(course: Course, args: list[str]) -> None:
    """Информация о потреблении памяти.

    Подкоманды:
    - memory          — базовая информация
    - memory profile  — расширенный анализ со сравнением подходов
    """
    import sys
    import tracemalloc

    mode = args[0] if args else "basic"

    if mode == "profile":
        _memory_profile(course)
    else:
        _memory_basic(course)


def _memory_basic(course: Course) -> None:
    """Базовый анализ памяти."""
    import sys

    n_students = len(course._students)
    n_labs = len(course._laboratories)
    n_submissions = len(course._submissions)

    print(f"\n{'=' * 60}")
    print("Анализ потребления памяти")
    print(f"{'=' * 60}")
    print(f"Студенты: {n_students}")
    print(f"Лабораторные работы: {n_labs}")
    print(f"Попытки сдачи: {n_submissions}")

    print(f"\nРазмер внешних коллекций:")
    print(f"  _students (dict):      {sys.getsizeof(course._students)} байт")
    print(f"  _laboratories (dict):  {sys.getsizeof(course._laboratories)} байт")
    print(f"  _submissions (list):   {sys.getsizeof(course._submissions)} байт")


def _memory_profile(course: Course) -> None:
    """Расширенный анализ: сравнение списка и генератора."""
    import tracemalloc

    print(f"\n{'=' * 60}")
    print("Профилирование памяти: список vs генератор")
    print(f"{'=' * 60}")

    # Сценарий A: материализация в список
    tracemalloc.start()
    report_list = [
        f"{s.student_id}: {course.student_average(s.student_id) or 0:.2f}"
        for s in course._students.values()
    ]
    current_a, peak_a = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del report_list

    # Сценарий B: генераторное выражение
    tracemalloc.start()

    def gen_report():
        for s in course._students.values():
            yield f"{s.student_id}: {course.student_average(s.student_id) or 0:.2f}"

    gen = gen_report()
    list(gen)  # материализуем для честного сравнения
    current_b, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Сценарий C: итерация без материализации
    tracemalloc.start()
    count = 0
    for line in gen_report():
        count += 1
    current_c, peak_c = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\nСценарий A (список):")
    print(f"  Текущая память: {current_a / 1024:.2f} КБ")
    print(f"  Пиковая память: {peak_a / 1024:.2f} КБ")

    print(f"\nСценарий B (генератор → список):")
    print(f"  Текущая память: {current_b / 1024:.2f} КБ")
    print(f"  Пиковая память: {peak_b / 1024:.2f} КБ")

    print(f"\nСценарий C (чистая итерация генератора):")
    print(f"  Текущая память: {current_c / 1024:.2f} КБ")
    print(f"  Пиковая память: {peak_c / 1024:.2f} КБ")
    print(f"  Обработано строк: {count}")

    if peak_b > 0:
        ratio = peak_a / peak_b
        print(f"\nОтношение пиковой памяти (A / B): {ratio:.2f}x")
        print("Список потребляет больше памяти, потому что хранит все элементы сразу.")
        print("Генератор выдаёт значения по одному, не накапливая их.")

# ============================================================
# Главный цикл
# ============================================================

def handle_command(
        course: Course,
        parts: list[str],
        storage: Storage,
) -> bool:
    """Обрабатывает команду. Возвращает True, если нужно выйти."""
    if not parts:
        return False

    command = parts[0]
    args = parts[1:]

    try:
        match command:
            case "help":
                cmd_help(course, args)
            case "exit":
                return cmd_exit(course, args, storage)
            case "student":
                cmd_student(course, args)
            case "lab":
                cmd_lab(course, args)
            case "submit":
                cmd_submit(course, args)
            case "submission":
                cmd_submission(course, args)
            case "history":
                cmd_history(course, args)
            case "report":
                cmd_report(course, args)
            case "top":
                cmd_top(course, args)
            case "import":
                cmd_import(course, args)
            case "export":
                cmd_export(course, args)
            case "save":
                cmd_save(course, storage)
            case "snapshot":
                cmd_snapshot(course, args)
            case "undo":
                cmd_undo(course)
            case "memory":
                cmd_memory(course, args)
            case _:
                print(f"Неизвестная команда: {command}. Введите help для справки.")
    except CourseTrackerError as e:
        print(f"⚠️  Ошибка: {e}")
    except Exception as e:
        print(f"⚠️  Непредвиденная ошибка: {e}")

    return False


def main_loop(storage_path: Path = DEFAULT_STORAGE_PATH) -> None:
    """Главный интерактивный цикл приложения."""
    storage = Storage(storage_path)

    # Загружаем состояние или создаём новый курс
    if storage.exists():
        try:
            course = storage.load()
            print(f"Состояние загружено из {storage.path}")
        except Exception as e:
            print(f"⚠️  Не удалось загрузить состояние: {e}")
            print("Создаю новый курс.")
            course = Course("PYTHON-101")
    else:
        course = Course("PYTHON-101")

    print(f"\nCourseTracker 1.0 (курс {course.course_id})")
    print("Введите help для просмотра команд.\n")

    while True:
        try:
            line = input("course-tracker> ")
        except (EOFError, KeyboardInterrupt):
            print("\n")
            cmd_exit(course, [], storage)
            break

        try:
            parts = parse_command(line)
        except ValidationError as e:
            print(f"⚠️  {e}")
            continue

        if handle_command(course, parts, storage):
            break
