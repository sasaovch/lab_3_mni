# main.py
"""
Точка входа эксперимента.
Запускает LRU и ARC на 4 паттернах трафика,
выводит сравнительную таблицу результатов.
"""

from core.lru_cache import LRUCache
from core.arc_cache import ARCCache
from benchmark.workload import WorkloadGenerator
from monitor.metrics import MetricsCollector


# ── Параметры эксперимента ─────────────────────────────────────
MULTIPLIER = 100
CACHE_CAPACITY  = 100 * MULTIPLIER      # размер кэша (записей)
NUM_KEYS        = 1000 * MULTIPLIER     # размер датасета (ключей)
NUM_REQUESTS    = 10_000 * MULTIPLIER   # число запросов на сценарий
WINDOW_SIZE     = 1_000    # размер окна метрик
SEED            = 42


def run_experiment(cache, workload: list, name: str) -> dict:
    """
    Прогоняет список запросов через кэш, возвращает метрики.
    """
    collector = MetricsCollector(window_size=WINDOW_SIZE)
    cache.clear()

    for key in workload:
        # Пробуем получить значение из кэша
        value = cache.get(key)

        if value is None:
            # MISS — "загружаем" из источника и кладём в кэш
            cache.put(key, f"val_{key}")
            collector.record_miss()
        else:
            collector.record_hit()

    collector.print_summary(cache_name=name)

    stats = cache.get_stats()
    return {
        "name":       name,
        "hit_rate":   stats.hit_rate,
        "miss_rate":  stats.miss_rate,
        "hits":       stats.hits,
        "misses":     stats.misses,
        "evictions":  stats.evictions,
    }


def print_comparison_table(results: list[dict]) -> None:
    """Вывод итоговой сравнительной таблицы."""
    print("\n" + "═" * 70)
    print(f"  {'ИТОГОВАЯ СРАВНИТЕЛЬНАЯ ТАБЛИЦА':^66}")
    print("═" * 70)
    header = f"  {'Сценарий + Алгоритм':<30} {'Hit Rate':>10} {'Miss Rate':>10} {'Вытеснений':>12}"
    print(header)
    print("─" * 70)

    prev_scenario = ""
    for r in results:
        # Разбиваем название "Scenario | Algorithm"
        parts = r["name"].split(" | ")
        scenario  = parts[0] if len(parts) > 1 else ""
        algorithm = parts[1] if len(parts) > 1 else r["name"]

        if scenario != prev_scenario:
            if prev_scenario:
                print("─" * 70)
            print(f"  📌 {scenario}")
            prev_scenario = scenario

        line = (
            f"     {algorithm:<27}"
            f" {r['hit_rate']:>9.2f}%"
            f" {r['miss_rate']:>9.2f}%"
            f" {r['evictions']:>12}"
        )
        print(line)

    print("═" * 70)


def main():
    print("\n" + "█" * 70)
    print(f"  ЭКСПЕРИМЕНТ: LRU vs ARC")
    print(f"  Ёмкость кэша  : {CACHE_CAPACITY}")
    print(f"  Размер датасета: {NUM_KEYS} ключей")
    print(f"  Число запросов : {NUM_REQUESTS} на сценарий")
    print("█" * 70)

    # ── Инициализация ──────────────────────────────────────────────
    generator = WorkloadGenerator(num_keys=NUM_KEYS, seed=SEED)
    lru = LRUCache(capacity=CACHE_CAPACITY)
    arc = ARCCache(capacity=CACHE_CAPACITY)

    # ── Генерация трафика ──────────────────────────────────────────
    workloads = {
        "Zipf":       generator.zipf(NUM_REQUESTS),
        "Sequential": generator.sequential(NUM_REQUESTS),
        "Random":     generator.uniform_random(NUM_REQUESTS),
        "Mixed":      generator.mixed(NUM_REQUESTS),
    }

    # ── Запуск экспериментов ───────────────────────────────────────
    all_results = []
    for scenario_name, workload in workloads.items():
        print(f"\n{'▶'*3} Сценарий: {scenario_name} {'▶'*3}")
        for cache, algo_name in [(lru, "LRU"), (arc, "ARC")]:
            result = run_experiment(
                cache=cache,
                workload=workload,
                name=f"{scenario_name} | {algo_name}",
            )
            all_results.append(result)

    # ── Итоговая таблица ───────────────────────────────────────────
    print_comparison_table(all_results)

    # ── Вывод победителя по каждому сценарию ──────────────────────
    print("\n  🏆 ПОБЕДИТЕЛЬ ПО СЦЕНАРИЯМ (по Hit Rate):")
    print("─" * 50)
    scenarios = ["Zipf", "Sequential", "Random", "Mixed"]
    for sc in scenarios:
        sc_results = [r for r in all_results if r["name"].startswith(sc)]
        best = max(sc_results, key=lambda x: x["hit_rate"])
        print(f"  {sc:<12}: {best['name'].split(' | ')[1]}"
              f"  →  Hit Rate = {best['hit_rate']}%")
    print("─" * 50)


if __name__ == "__main__":
    main()