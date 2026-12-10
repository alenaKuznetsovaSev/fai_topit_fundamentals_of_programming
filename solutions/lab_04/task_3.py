"""
Генераторы и ленивый конвейер обработки данных.
Демонстрация того, как данные "текут" по цепочке без материализации.
"""

from collections import deque


# ============================================================
# Три генератора для конвейера
# ============================================================

def read_measurements(lines):
    """Преобразует непустые строки в вещественные числа.

    Пустые строки и строки из пробелов пропускаются.
    Некорректные строки (не числа) тоже пропускаются.
    """
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        try:
            yield float(cleaned)
        except ValueError:
            # Пропускаем некорректные строки
            continue


def filter_range(values, minimum: float, maximum: float):
    """Пропускает только значения из закрытого диапазона [minimum, maximum]."""
    if minimum > maximum:
        raise ValueError("minimum не может быть больше maximum")

    for v in values:
        if minimum <= v <= maximum:
            yield v


def moving_average(values, window_size: int):
    """Выдает скользящее среднее для заданного размера окна.

    Окно хранит только минимально необходимое количество последних элементов
    (через deque с maxlen).
    """
    if window_size <= 0:
        raise ValueError("Размер окна должен быть положительным")

    window = deque(maxlen=window_size)
    total = 0.0

    for v in values:
        # Если окно заполнено, вычитаем элемент, который "уходит"
        if len(window) == window_size:
            total -= window[0]

        window.append(v)
        total += v

        # Выдаём среднее, только когда окно полностью заполнено
        if len(window) == window_size:
            yield total / window_size


# ============================================================
# Демонстрация конвейера
# ============================================================

if __name__ == "__main__":
    print("=== Демонстрация конвейера ===\n")

    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]
    print(f"Исходные строки: {raw_lines}")

    # Строим конвейер: строки → числа → фильтрация → скользящее среднее
    numbers = read_measurements(raw_lines)
    filtered = filter_range(numbers, 10.0, 15.0)
    averaged = moving_average(filtered, 2)

    # Получаем первые два значения через next()
    print("\nПервые два значения конвейера (через next()):")
    print(f"  1-е: {next(averaged)}")
    print(f"  2-е: {next(averaged)}")

    # Собираем оставшиеся в список
    remaining = list(averaged)
    print(f"\nОставшиеся значения: {remaining}")

    # Пытаемся обойти исчерпанный генератор
    print("\nПопытка обойти исчерпанный генератор:")
    exhausted_count = 0
    for _ in averaged:
        exhausted_count += 1
    print(f"  Получено элементов: {exhausted_count} (генератор исчерпан)")

    # Создаём новый конвейер
    print("\nНовый конвейер (с теми же исходными данными):")
    pipeline = moving_average(
        filter_range(
            read_measurements(raw_lines),
            10.0, 15.0
        ),
        2
    )
    for v in pipeline:
        print(f"  {v}")

    # ============================================================
    # Включения и генераторные выражения
    # ============================================================

    print("\n=== Включения и генераторные выражения ===\n")

    # Список квадратов четных чисел от 1 до 20
    squares_list = [x ** 2 for x in range(1, 21) if x % 2 == 0]
    print(f"Список квадратов чётных чисел от 1 до 20:")
    print(f"  {squares_list}")

    # Множество длин непустых строк
    strings = ["hello", "", "python", "  ", "world", "a"]
    lengths_set = {len(s) for s in strings if s.strip()}
    print(f"\nМножество длин непустых строк из {strings}:")
    print(f"  {lengths_set}")

    # Словарь число: квадрат для чисел от 1 до 10
    squares_dict = {x: x ** 2 for x in range(1, 11)}
    print(f"\nСловарь число: квадрат (1-10):")
    print(f"  {squares_dict}")

    # Генераторное выражение для суммы квадратов большого диапазона
    sum_of_squares = sum(x ** 2 for x in range(1, 1_000_001))
    print(f"\nСумма квадратов от 1 до 1 000 000:")
    print(f"  {sum_of_squares}")
    print("  (генераторное выражение не создаёт список в памяти)")

    # ============================================================
    # Практическое расширение: take, drop, batch
    # ============================================================

    print("\n=== Практическое расширение ===\n")


    def take(n, iterable):
        """Выдаёт первые n элементов iterable."""
        if n < 0:
            raise ValueError("n не может быть отрицательным")
        count = 0
        for item in iterable:
            if count >= n:
                return
            yield item
            count += 1


    def drop(n, iterable):
        """Пропускает первые n элементов, выдаёт остальные."""
        if n < 0:
            raise ValueError("n не может быть отрицательным")
        count = 0
        for item in iterable:
            if count < n:
                count += 1
                continue
            yield item


    def batch(iterable, size):
        """Выдаёт элементы пакетами заданного размера."""
        if size <= 0:
            raise ValueError("Размер пакета должен быть положительным")
        current_batch = []
        for item in iterable:
            current_batch.append(item)
            if len(current_batch) == size:
                yield tuple(current_batch)
                current_batch = []
        if current_batch:
            yield tuple(current_batch)


    # Демонстрация take, drop, batch с конвейером
    numbers = range(1, 21)

    print("take(5, range(1, 21)):")
    print(f"  {list(take(5, numbers))}")

    print("\ndrop(15, range(1, 21)):")
    print(f"  {list(drop(15, numbers))}")

    print("\nbatch(range(1, 11), 3):")
    for b in batch(range(1, 11), 3):
        print(f"  {b}")

    # Комбинируем с конвейером измерений
    print("\nКонвейер: строки → числа → фильтр → среднее → take(3):")
    pipeline = take(
        3,
        moving_average(
            filter_range(
                read_measurements(raw_lines),
                10.0, 15.0
            ),
            2
        )
    )
    for v in pipeline:
        print(f"  {v}")

    print("\nКонвейер: batch по 2 из скользящего среднего:")
    pipeline = batch(
        moving_average(
            filter_range(
                read_measurements(raw_lines),
                10.0, 15.0
            ),
            2
        ),
        2
    )
    for b in pipeline:
        print(f"  {b}")

    # ============================================================
    # Сравнение памяти через tracemalloc
    # ============================================================

    print("\n=== Сравнение памяти через tracemalloc ===\n")

    import tracemalloc

    N = 100_000

    # Сценарий A: ленивый конвейер
    tracemalloc.start()


    def lazy_pipeline():
        data = range(N)
        filtered = filter_range(data, 1000, 99000)
        averaged = moving_average(filtered, 3)
        return list(take(100, averaged))


    result_lazy = lazy_pipeline()
    current_lazy, peak_lazy = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Сценарий B: материализованный на каждом этапе
    tracemalloc.start()


    def eager_pipeline():
        data = list(range(N))
        filtered = [v for v in data if 1000 <= v <= 99000]
        averaged = []
        for i in range(len(filtered) - 2):
            averaged.append((filtered[i] + filtered[i + 1] + filtered[i + 2]) / 3)
        return averaged[:100]


    result_eager = eager_pipeline()
    current_eager, peak_eager = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Ленивый конвейер:")
    print(f"  Пиковая память: {peak_lazy / 1024:.2f} КБ")
    print(f"  Результат (первые 5): {result_lazy[:5]}")

    print(f"\nМатериализованный конвейер:")
    print(f"  Пиковая память: {peak_eager / 1024:.2f} КБ")
    print(f"  Результат (первые 5): {result_eager[:5]}")

    print(f"\nОтношение пиковой памяти (eager / lazy): {peak_eager / peak_lazy:.2f}x")
    print("Ленивый конвейер использует в разы меньше памяти, потому что")
    print("данные обрабатываются по одному элементу, а не хранятся целиком.")