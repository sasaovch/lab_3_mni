import time
from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class WindowSnapshot:
    window_index:   int
    hits:           int
    misses:         int
    evictions:      int
    elapsed_ms:     float
    # ── Latency (мс) ──────────────────────────────────────────
    avg_get_ms:     float = 0.0   # среднее время GET
    avg_put_ms:     float = 0.0   # среднее время PUT
    p95_get_ms:     float = 0.0   # P95 GET
    p99_get_ms:     float = 0.0   # P99 GET

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return round(self.hits / total * 100, 2) if total else 0.0

    @property
    def miss_rate(self) -> float:
        return round(100.0 - self.hit_rate, 2)

    def __str__(self) -> str:
        return (
            f"Window #{self.window_index:>3} | "
            f"HR={self.hit_rate:>6.2f}% | "
            f"Hits={self.hits:>5} | "
            f"Misses={self.misses:>5} | "
            f"avgGET={self.avg_get_ms:.4f}ms | "
            f"P95={self.p95_get_ms:.4f}ms | "
            f"P99={self.p99_get_ms:.4f}ms"
        )


class MetricsCollector:

    def __init__(self, window_size: int = 1000):
        self.window_size     = window_size
        self._snapshots:     List[WindowSnapshot] = []
        self._window_hits    = 0
        self._window_misses  = 0
        self._window_evictions = 0
        self._window_start   = time.perf_counter()
        self._request_count  = 0
        self._window_index   = 0
        # Latency-буферы текущего окна
        self._get_times:     List[float] = []
        self._put_times:     List[float] = []

    def record_hit(self, get_time_ms: float = 0.0) -> None:
        self._window_hits += 1
        if get_time_ms > 0:
            self._get_times.append(get_time_ms)
        self._tick()

    def record_miss(
        self,
        get_time_ms: float = 0.0,
        put_time_ms: float = 0.0,
    ) -> None:
        self._window_misses += 1
        if get_time_ms > 0:
            self._get_times.append(get_time_ms)
        if put_time_ms > 0:
            self._put_times.append(put_time_ms)
        self._tick()

    def record_eviction(self) -> None:
        self._window_evictions += 1

    def get_snapshots(self) -> List[WindowSnapshot]:
        return self._snapshots

    def get_hit_rates(self) -> List[float]:
        return [s.hit_rate for s in self._snapshots]

    def get_avg_get_latencies(self) -> List[float]:
        return [s.avg_get_ms for s in self._snapshots]

    def get_p99_get_latencies(self) -> List[float]:
        return [s.p99_get_ms for s in self._snapshots]

    def print_summary(self, cache_name: str = "") -> None:
        if not self._snapshots:
            print("  Нет данных для вывода.")
            return
        rates = self.get_hit_rates()
        avg_lats = [s.avg_get_ms for s in self._snapshots if s.avg_get_ms]
        p99_lats = [s.p99_get_ms for s in self._snapshots if s.p99_get_ms]

        print(f"\n  {'─'*45}")
        print(f"  Метрики по окнам [{cache_name}]")
        print(f"  {'─'*45}")
        print(f"  Кол-во окон    : {len(self._snapshots)}")
        print(f"  Размер окна    : {self.window_size} запросов")
        print(f"  Средний HR     : {round(sum(rates)/len(rates), 2)}%")
        print(f"  Макс. HR       : {max(rates)}%")
        print(f"  Мин. HR        : {min(rates)}%")
        if avg_lats:
            print(f"  Avg GET latency: {round(sum(avg_lats)/len(avg_lats),4)} мс")
            print(f"  Макс P99 GET   : {round(max(p99_lats),4)} мс")
        print(f"  {'─'*45}")

    def _tick(self) -> None:
        self._request_count += 1
        if self._request_count % self.window_size == 0:
            self._flush_window()

    def _flush_window(self) -> None:
        elapsed = (time.perf_counter() - self._window_start) * 1000

        # Вычисляем latency-метрики окна
        avg_get = p95_get = p99_get = avg_put = 0.0
        if self._get_times:
            s = sorted(self._get_times)
            avg_get = sum(s) / len(s)
            p95_get = self._percentile(s, 95)
            p99_get = self._percentile(s, 99)
        if self._put_times:
            avg_put = sum(self._put_times) / len(self._put_times)

        snapshot = WindowSnapshot(
            window_index   = self._window_index,
            hits           = self._window_hits,
            misses         = self._window_misses,
            evictions      = self._window_evictions,
            elapsed_ms     = round(elapsed, 2),
            avg_get_ms     = round(avg_get, 4),
            avg_put_ms     = round(avg_put, 4),
            p95_get_ms     = round(p95_get, 4),
            p99_get_ms     = round(p99_get, 4),
        )
        self._snapshots.append(snapshot)

        self._window_hits      = 0
        self._window_misses    = 0
        self._window_evictions = 0
        self._get_times        = []
        self._put_times        = []
        self._window_start     = time.perf_counter()
        self._window_index    += 1

    @staticmethod
    def _percentile(sorted_data: List[float], p: int) -> float:
        if not sorted_data:
            return 0.0
        n    = len(sorted_data)
        idx  = (p / 100) * (n - 1)
        lo   = int(idx)
        hi   = min(lo + 1, n - 1)
        frac = idx - lo
        return sorted_data[lo] * (1 - frac) + sorted_data[hi] * frac