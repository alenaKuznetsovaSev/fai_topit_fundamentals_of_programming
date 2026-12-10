"""
Протокол итерации: iterable vs iterator, iter(), next(), StopIteration.
Демонстрация того, как на самом деле работает цикл for.
"""

# ============================================================
# Часть 1. Исследование протокола итерации
# ============================================================
print("=== Часть 1. Протокол итерации ===\n")

values = [10, 20, 30]
iterator = iter(values)

print(f"iterator is values: {iterator is values}")
# False — список это iterable, а iterator — отдельный объект

print(f"iter(iterator) is iterator: {iter(iterator) is iterator}")
# True — итератор возвращает сам себя при вызове iter()

print(f"next(iterator): {next(iterator)}")  # 10
print(f"next(iterator): {next(iterator)}")  # 20
print(f"next(iterator): {next(iterator)}")  # 30

# Четвёртый вызов — исчерпание итератора
try:
    print(f"next(iterator): {next(iterator)}")  # StopIteration!
except StopIteration as e:
    print(f"Поймано исключение: {type(e).__name__}")
    print("Итератор исчерпан — больше данных нет.")

# Закомментируем строку, чтобы файл завершался без ошибки
# print(next(iterator))

# ============================================================
# Часть 2. Функция consume() — ручная реализация
# ============================================================
print("\n=== Часть 2. Функция consume() ===\n")


def consume(iterable) -> list:
    """Собирает элементы iterable, вручную используя iter() и next().

    Не использует for, list(iterable) и готовые функции накопления.
    Завершение итерации обрабатывается через StopIteration.
    """
    it = iter(iterable)
    result = []
    while True:
        try:
            item = next(it)
            result.append(item)
        except StopIteration:
            break
    return result


# Проверки на разных типах
print("consume([1, 2, 3]):", consume([1, 2, 3]))
print("consume((10, 20, 30)):", consume((10, 20, 30)))
print("consume('hello'):", consume("hello"))
print("consume(range(5)):", consume(range(5)))

# Проверка на частично использованном итераторе
print("\n--- Частично использованный итератор ---")
it = iter([1, 2, 3, 4, 5])
print(f"next(it) = {next(it)}")  # 1
print(f"next(it) = {next(it)}")  # 2
print(f"consume(it) = {consume(it)}")  # [3, 4, 5] — остаток!

# ============================================================
# Часть 3. Повторный обход: список vs итератор
# ============================================================
print("\n=== Часть 3. Повторный обход ===\n")

# Список — можно обходить много раз
values = [10, 20, 30]
print("Первый обход списка:")
for v in values:
    print(f"  {v}")
print("Второй обход списка:")
for v in values:
    print(f"  {v}")
print("Список можно обходить сколько угодно раз — он каждый раз создаёт новый итератор.")

# Итератор — одноразовый
print("\nПервый обход итератора:")
it = iter(values)
for v in it:
    print(f"  {v}")
print("Второй обход того же итератора:")
for v in it:
    print(f"  {v}")
print("(пусто — итератор исчерпан после первого обхода)")

# ============================================================
# Практическое расширение: my_enumerate и my_zip
# ============================================================
print("\n=== Практическое расширение ===\n")


def my_enumerate(iterable, start=0):
    """Упрощённый аналог enumerate(). Работает с любыми iterable."""
    it = iter(iterable)
    index = start
    while True:
        try:
            item = next(it)
            yield index, item
            index += 1
        except StopIteration:
            return


def my_zip(first, second):
    """Упрощённый аналог zip(). Завершается по окончании самого короткого источника."""
    it1 = iter(first)
    it2 = iter(second)
    while True:
        try:
            a = next(it1)
            b = next(it2)
            yield a, b
        except StopIteration:
            return


# Проверки my_enumerate
print("my_enumerate(['a', 'b', 'c']):")
for idx, val in my_enumerate(["a", "b", "c"]):
    print(f"  {idx}: {val}")

print("\nmy_enumerate('hello', start=10):")
for idx, val in my_enumerate("hello", start=10):
    print(f"  {idx}: {val}")

print("\nmy_enumerate(range(3), start=-5):")
for idx, val in my_enumerate(range(3), start=-5):
    print(f"  {idx}: {val}")

# Проверки my_zip
print("\nmy_zip([1, 2, 3], ['a', 'b', 'c']):")
for pair in my_zip([1, 2, 3], ["a", "b", "c"]):
    print(f"  {pair}")

print("\nmy_zip([1, 2, 3, 4, 5], ['x', 'y']):")
for pair in my_zip([1, 2, 3, 4, 5], ["x", "y"]):
    print(f"  {pair}")
print("(остановились на самом коротком — 'x', 'y')")

# Проверка на строках и генераторах
print("\nmy_zip('abc', (x*10 for x in range(2))):")
for pair in my_zip("abc", (x * 10 for x in range(2))):
    print(f"  {pair}")