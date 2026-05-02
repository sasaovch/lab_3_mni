import time
import statistics
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import List, Dict, Optional


# ── Типы операций ──────────────────────────────────────────────

OP_GET  = "get"
OP_PUT  = "put"
OP_HIT  = "hit"
OP_MISS = "miss"


@dataclass
class LatencyStats:
    def __str__(self) -> str:
        return (
            f"  [{self.operation.upper():>4}]  "
            f"count={self.count:>7}  "
            f"avg={self.avg_ms:>8.4f} мс  "
            f"min={self.min_ms:>8.4f} мс  "
            f"max={self.max_ms:>8.4f} мс  "
            f"P50={self.p50_ms:>8.4f} мс  "
            f"P95={self.p95_ms:>8.4f} мс  "
            f"P99={self.p99_ms:>8.4f} мс  "
            f"σ={self.stdev_ms:>8.4f} мс"
        )


@dataclass
class LatencyReport:
    cache_name:  str
    stats:       Dict[str, LatencyStats] = field(default_factory=dict)

    def get(self, operation: str) -> Optional[LatencyStats]:
        return self.stats.get(operation)

    def print(self) -> None:
        width = 100
        print(f"\n{'═' * width}")
        print(f"  Отчёт по задержке: {self.cache_name}")
        print(f"{'═' * width}")
        for op_stats in self.stats.values():
            print(op_stats)
        print(f"{'═' * width}")


class LatencyTracker:
    def __init__(self, cache_name: str = "Cache"):
        self.cache_name = cache_name
        # Сырые замеры: operation → [время в мс, ...]
        self._raw: Dict[str, List[float]] = {}

    @contextmanager
    def measure(self, operation: str):
        t_start = time.perf_counter_ns()
        yield
        t_end = time.perf_counter_ns()
        elapsed_ms = (t_end - t_start) / 1_000_000  # нс → мс
        self._record(operation, elapsed_ms)

    def start(self) -> int:
        return time.perf_counter_ns()

    def stop(self, operation: str, t_start_ns: int) -> float:
        elapsed_ms = (time.perf_counter_ns() - t_start_ns) / 1_000_000
        self._record(operation, elapsed_ms)
        return elapsed_ms


    def get_report(self) -> LatencyReport:
        report = LatencyReport(cache_name=self.cache_name)

        for operation, samples in self._raw.items():
            if not samples:
                continue

            sorted_s = sorted(samples)
            n        = len(sorted_s)
            total    = sum(sorted_s)

            stats = LatencyStats(
                operation = operation,
                count     = n,
                total_ms  = round(total, 4),
                min_ms    = round(sorted_s[0], 4),
                max_ms    = round(sorted_s[-1], 4),
                avg_ms    = round(total / n, 4),
                p50_ms    = round(self._percentile(sorted_s, 50), 4),
                p95_ms    = round(self._percentile(sorted_s, 95), 4),
                p99_ms    = round(self._percentile(sorted_s, 99), 4),
                stdev_ms  = round(
                    statistics.stdev(sorted_s) if n > 1 else 0.0, 4
                ),
            )
            report.stats[operation] = stats

        return report

    def get_raw(self, operation: str) -> List[float]:
        return self._raw.get(operation, [])

    def reset(self) -> None:
        self._raw.clear()

    def _record(self, operation: str, elapsed_ms: float) -> None:
        if operation not in self._raw:
            self._raw[operation] = []
        self._raw[operation].append(elapsed_ms)

    @staticmethod
    def _percentile(sorted_data: List[float], p: int) -> float:
        if not sorted_data:
            return 0.0
        n   = len(sorted_data)
        idx = (p / 100) * (n - 1)
        lo  = int(idx)
        hi  = min(lo + 1, n - 1)
        frac = idx - lo
        return sorted_data[lo] * (1 - frac) + sorted_data[hi] * frac