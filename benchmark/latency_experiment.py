import time
from typing import Dict, List

from core.lru_cache import LRUCache
from core.arc_cache import ARCCache
from benchmark.workload import WorkloadGenerator
from monitor.latency_tracker import LatencyTracker, LatencyReport
from monitor.metrics import MetricsCollector


# ── Параметры эксперимента ─────────────────────────────────────

CACHE_CAPACITY = 200
NUM_KEYS       = 2_000
NUM_REQUESTS   = 20_000
WINDOW_SIZE    = 2_000
SEED           = 42

def run_with_latency(
    cache,
    workload: List[int],
    cache_name: str,
) -> Dict:
    tracker   = LatencyTracker(cache_name=cache_name)
    collector = MetricsCollector(window_size=WINDOW_SIZE)
    cache.clear()

    total_start = time.perf_counter_ns()

    for key in workload:

        # ── Замер GET ────────────────────────────────────────
        t = tracker.start()
        value = cache.get(key)
        get_ms = tracker.stop(OP_GET, t)

        if value is not None:
            # HIT
            collector.record_hit(get_time_ms=get_ms)
            tracker._record(OP_HIT, get_ms)

        else:
            # MISS → загружаем из «источника» и кладём в кэш
            t2 = tracker.start()
            cache.put(key, f"val_{key}")
            put_ms = tracker.stop(OP_PUT, t2)

            collector.record_miss(get_time_ms=get_ms, put_time_ms=put_ms)
            tracker._record(OP_MISS, get_ms)

    total_elapsed_ms = (time.perf_counter_ns() - total_start) / 1_000_000
    throughput = round(len(workload) / (total_elapsed_ms / 1000))

    report = tracker.get_report()

    return {
        "name":             cache_name,
        "hit_rate":         cache.stats.hit_rate,
        "miss_rate":        cache.stats.miss_rate,
        "evictions":        cache.stats.evictions,
        "throughput":       throughput,
        "total_ms":         round(total_elapsed_ms, 2),
        "latency_report":   report,
        "collector":        collector,
    }


OP_GET  = "get"
OP_PUT  = "put"
OP_HIT  = "hit"
OP_MISS = "miss"


def print_latency_comparison(
    lru_result: Dict,
    arc_result: Dict,
    scenario: str,
) -> None:
    width = 72
    lru_rep: LatencyReport = lru_result["latency_report"]
    arc_rep: LatencyReport = arc_result["latency_report"]

    print(f"\n{'█' * width}")
    print(f"  Сценарий: {scenario}")
    print(f"{'█' * width}")

    print(f"\n  {'Метрика':<28} {'LRU':>12} {'ARC':>12}  {'Лучше':>8}")
    print(f"  {'─' * 62}")

    def row(label, lru_val, arc_val, unit="", higher_is_better=True):
        if isinstance(lru_val, float):
            lv = f"{lru_val:.4f}{unit}"
            av = f"{arc_val:.4f}{unit}"
        else:
            lv = f"{lru_val}{unit}"
            av = f"{arc_val}{unit}"

        if higher_is_better:
            winner = "ARC ✅" if arc_val > lru_val else (
                     "LRU ✅" if lru_val > arc_val else "  = ")
        else:
            winner = "ARC ✅" if arc_val < lru_val else (
                     "LRU ✅" if lru_val < arc_val else "  = ")
        print(f"  {label:<28} {lv:>12} {av:>12}  {winner:>8}")

    row("Hit Rate",         lru_result["hit_rate"],  arc_result["hit_rate"],  "%")
    row("Miss Rate",        lru_result["miss_rate"], arc_result["miss_rate"], "%",
        higher_is_better=False)
    row("Evictions",        lru_result["evictions"], arc_result["evictions"],
        higher_is_better=False)
    row("Throughput",       lru_result["throughput"],arc_result["throughput"]," ops/s")

    lru_g = lru_rep.get(OP_GET)
    arc_g = arc_rep.get(OP_GET)

    print(f"\n  {'─' * 62}")
    print(f"  {'  ЗАДЕРЖКА GET (мс)':<28}")
    print(f"  {'─' * 62}")

    if lru_g and arc_g:
        row("  avg GET",     lru_g.avg_ms,   arc_g.avg_ms,   " мс",
            higher_is_better=False)
        row("  min GET",     lru_g.min_ms,   arc_g.min_ms,   " мс",
            higher_is_better=False)
        row("  max GET",     lru_g.max_ms,   arc_g.max_ms,   " мс",
            higher_is_better=False)
        row("  P50 GET",     lru_g.p50_ms,   arc_g.p50_ms,   " мс",
            higher_is_better=False)
        row("  P95 GET",     lru_g.p95_ms,   arc_g.p95_ms,   " мс",
            higher_is_better=False)
        row("  P99 GET",     lru_g.p99_ms,   arc_g.p99_ms,   " мс",
            higher_is_better=False)
        row("  σ GET",       lru_g.stdev_ms, arc_g.stdev_ms, " мс",
            higher_is_better=False)

    lru_p = lru_rep.get(OP_PUT)
    arc_p = arc_rep.get(OP_PUT)

    print(f"\n  {'─' * 62}")
    print(f"  {'  ЗАДЕРЖКА PUT (мс)':<28}")
    print(f"  {'─' * 62}")

    if lru_p and arc_p:
        row("  avg PUT",     lru_p.avg_ms,   arc_p.avg_ms,   " мс",
            higher_is_better=False)
        row("  min PUT",     lru_p.min_ms,   arc_p.min_ms,   " мс",
            higher_is_better=False)
        row("  max PUT",     lru_p.max_ms,   arc_p.max_ms,   " мс",
            higher_is_better=False)
        row("  P95 PUT",     lru_p.p95_ms,   arc_p.p95_ms,   " мс",
            higher_is_better=False)
        row("  P99 PUT",     lru_p.p99_ms,   arc_p.p99_ms,   " мс",
            higher_is_better=False)
        row("  σ PUT",       lru_p.stdev_ms, arc_p.stdev_ms, " мс",
            higher_is_better=False)

    print(f"  {'─' * 62}")


def print_window_latency_table(result: Dict) -> None:
    collector: MetricsCollector = result["collector"]
    snapshots = collector.get_snapshots()
    if not snapshots:
        return

    print(f"\n  Задержка по окнам — {result['name']}")
    print(f"  {'Окно':>5} | {'Hit Rate':>9} | "
          f"{'avg GET':>10} | {'P95 GET':>10} | {'P99 GET':>10}")
    print(f"  {'─'*58}")
    for s in snapshots:
        print(
            f"  {s.window_index:>5} | "
            f"{s.hit_rate:>8.2f}% | "
            f"{s.avg_get_ms:>9.4f}м | "
            f"{s.p95_get_ms:>9.4f}м | "
            f"{s.p99_get_ms:>9.4f}м"
        )
    print(f"  {'─'*58}")


def print_final_summary(all_results: List[Dict]) -> None:
    width = 100
    print(f"\n\n{'═' * width}")
    print(f"  {'ИТОГОВАЯ СВОДНАЯ ТАБЛИЦА':^96}")
    print(f"{'═' * width}")
    print(
        f"  {'Сценарий':<14}"
        f"{'Алгоритм':<10}"
        f"{'Hit Rate':>10}"
        f"{'Throughput':>13}"
        f"{'avg GET':>12}"
        f"{'P95 GET':>12}"
        f"{'P99 GET':>12}"
        f"{'σ GET':>10}"
    )
    print(f"  {'─' * 95}")

    prev_scenario = ""
    for r in all_results:
        parts    = r["name"].split(" | ")
        scenario = parts[0] if len(parts) > 1 else ""
        algo     = parts[1] if len(parts) > 1 else r["name"]
        rep      = r["latency_report"]
        g        = rep.get(OP_GET)

        if scenario != prev_scenario and prev_scenario:
            print(f"  {'·' * 95}")
        prev_scenario = scenario

        print(
            f"  {scenario:<14}"
            f"{algo:<10}"
            f"{r['hit_rate']:>9.2f}%"
            f"{r['throughput']:>12} /s"
            f"{g.avg_ms:>11.4f}м"
            f"{g.p95_ms:>11.4f}м"
            f"{g.p99_ms:>11.4f}м"
            f"{g.stdev_ms:>9.4f}м"
            if g else
            f"  {scenario:<14}{algo:<10}"
            f"{r['hit_rate']:>9.2f}%  —  нет данных"
        )
    print(f"{'═' * width}")

def main():
    print("\n" + "█" * 72)
    print("  ЭКСПЕРИМЕНТ: Сравнение LRU vs ARC с метриками задержки")
    print(f"  Ёмкость кэша   : {CACHE_CAPACITY}")
    print(f"  Ключей в датасете: {NUM_KEYS}")
    print(f"  Запросов/сценарий: {NUM_REQUESTS}")
    print("█" * 72)

    gen = WorkloadGenerator(num_keys=NUM_KEYS, seed=SEED)

    workloads = {
        "Zipf":       gen.zipf(NUM_REQUESTS),
        "Sequential": gen.sequential(NUM_REQUESTS),
        "Random":     gen.uniform_random(NUM_REQUESTS),
        "Mixed":      gen.mixed(NUM_REQUESTS),
    }

    all_results = []

    for scenario, workload in workloads.items():
        lru = LRUCache(capacity=CACHE_CAPACITY)
        arc = ARCCache(capacity=CACHE_CAPACITY)

        lru_result = run_with_latency(lru, workload, f"{scenario} | LRU")
        arc_result = run_with_latency(arc, workload, f"{scenario} | ARC")

        # Детальный вывод для каждого сценария
        print_latency_comparison(lru_result, arc_result, scenario)

        # Таблица по окнам
        print_window_latency_table(lru_result)
        print_window_latency_table(arc_result)

        # Полные latency-отчёты
        lru_result["latency_report"].print()
        arc_result["latency_report"].print()

        all_results.extend([lru_result, arc_result])

    print_final_summary(all_results)


if __name__ == "__main__":
    main()