"""
Собственный итератор StepRange.
Демонстрация разделения iterable (обход много раз) и iterator (одноразовый обход).
"""


# ============================================================
# Класс итератора (хранит состояние обхода)
# ============================================================

class StepRangeIterator:
    """Итератор для StepRange. Хранит текущее состояние обхода.

    Одноразовый: после исчерпания данных повторный next() вызывает StopIteration.
    """

    def __init__(self, start: int, stop: int, step: int):
        self._current = start
        self._stop = stop
        self._step = step

    def __iter__(self) -> "StepRangeIterator":
        """Итератор возвращает сам себя."""
        return self

    def __next__(self) -> int:
        """Возвращает следующее значение или возбуждает StopIteration."""
        # Проверяем, не вышли ли за границы
        if self._step > 0:
            if self._current >= self._stop:
                raise StopIteration
        else:  # step < 0
            if self._current <= self._stop:
                raise StopIteration

        # Запоминаем текущее значение и сдвигаемся
        result = self._current
        self._current += self._step
        return result


# ============================================================
# Класс iterable (создаёт новые итераторы)
# ============================================================

class StepRange:
    """Последовательность целых чисел с произвольным шагом.

    Аналог встроенного range(), но с поддержкой произвольного шага.
    Объект можно обходить много раз — каждый раз создаётся новый итератор.
    """

    def __init__(self, start: int, stop: int, step: int = 1):
        if step == 0:
            raise ValueError("Шаг не может быть равен нулю")

        self._start = start
        self._stop = stop
        self._step = step

    def __iter__(self) -> StepRangeIterator:
        """Создаёт новый итератор для каждого обхода."""
        return StepRangeIterator(self._start, self._stop, self._step)

    def __len__(self) -> int:
        """Возвращает количество элементов в диапазоне."""
        if self._step > 0 and self._start >= self._stop:
            return 0
        if self._step < 0 and self._start <= self._stop:
            return 0

        # Формула: ceil((stop - start) / step)
        # Для целых чисел: (stop - start + step - 1) // step (если step > 0)
        if self._step > 0:
            return (self._stop - self._start + self._step - 1) // self._step
        else:
            return (self._start - self._stop - self._step - 1) // (-self._step)

    def __contains__(self, item: int) -> bool:
        """Проверяет принадлежность элемента диапазону.

        Работает за O(1) через математическую проверку, без перебора.
        """
        # Проверяем, что item в правильном направлении
        if self._step > 0:
            if item < self._start or item >= self._stop:
                return False
        else:  # step < 0
            if item > self._start or item <= self._stop:
                return False

        # Проверяем, что item достижим за целое число шагов
        return (item - self._start) % self._step == 0

    def __repr__(self) -> str:
        """Однозначное строковое представление для отладки."""
        return f"StepRange({self._start}, {self._stop}, {self._step})"


# ============================================================
# Демонстрация
# ============================================================

if __name__ == "__main__":
    print("=== Базовые случаи ===\n")

    # Случай 1: обычный диапазон с шагом 1
    r1 = StepRange(0, 5, 1)
    print(f"list(StepRange(0, 5, 1)) = {list(r1)}")

    # Случай 2: обратный диапазон с отрицательным шагом
    r2 = StepRange(5, 0, -1)
    print(f"list(StepRange(5, 0, -1)) = {list(r2)}")

    # Случай 3: пустой диапазон (start == stop)
    r3 = StepRange(0, 0, 1)
    print(f"list(StepRange(0, 0, 1)) = {list(r3)}")

    # Случай 4: невозможная комбинация (положительный шаг, но start >= stop)
    r4 = StepRange(0, 5, -1)
    print(f"list(StepRange(0, 5, -1)) = {list(r4)}")

    # Случай 5: большой шаг
    r5 = StepRange(2, 11, 3)
    print(f"list(StepRange(2, 11, 3)) = {list(r5)}")

    print("\n=== Множественный обход ===\n")

    # Один объект можно обходить много раз
    numbers = StepRange(0, 10, 2)
    print(f"Первый обход: {list(numbers)}")
    print(f"Второй обход: {list(numbers)}")
    print(f"Третий обход: {list(numbers)}")
    print("Каждый раз создаётся новый итератор — объект не исчерпывается.")

    print("\n=== Независимые итераторы ===\n")

    # Два итератора одного объекта не влияют друг на друга
    r = StepRange(0, 5, 1)
    it1 = iter(r)
    it2 = iter(r)

    print("Пошаговое продвижение двух независимых итераторов:")
    print(f"  next(it1) = {next(it1)}")  # 0
    print(f"  next(it2) = {next(it2)}")  # 0 — it2 начал с начала!
    print(f"  next(it1) = {next(it1)}")  # 1
    print(f"  next(it1) = {next(it1)}")  # 2
    print(f"  next(it2) = {next(it2)}")  # 1 — it2 идёт своим темпом

    print("\nСостояние итераторов после шагов:")
    print(f"  it1._current = {it1._current} (следующий выдаст 3)")
    print(f"  it2._current = {it2._current} (следующий выдаст 2)")

    print("\n=== Методы __len__, __contains__, __repr__ ===\n")

    r = StepRange(10, 50, 5)
    print(f"repr: {r!r}")
    print(f"len: {len(r)}")
    print(f"10 in r: {10 in r}")
    print(f"15 in r: {15 in r}")
    print(f"12 in r: {12 in r}")  # не кратно шагу
    print(f"50 in r: {50 in r}")  # за пределами (stop не включается)
    print(f"100 in r: {100 in r}")  # за пределами

    print("\n=== Сравнение производительности __contains__ ===\n")

    import time

    big_range = StepRange(0, 10_000_000, 3)

    # Проверка через __contains__ (O(1))
    start = time.perf_counter()
    result_contains = 9_999_999 in big_range
    time_contains = time.perf_counter() - start

    # Проверка через перебор (O(n))
    start = time.perf_counter()
    result_loop = False
    for x in big_range:
        if x == 9_999_999:
            result_loop = True
            break
    time_loop = time.perf_counter() - start

    print(f"Через __contains__: {result_contains}, время: {time_contains:.6f} с")
    print(f"Через перебор:      {result_loop}, время: {time_loop:.6f} с")
    print(f"Ускорение: {time_loop / time_contains:.0f}x")