from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_requests: int = 0

    @property
    def hit_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return round(self.hits / self.total_requests * 100, 2)

    @property
    def miss_rate(self) -> float:
        return round(100.0 - self.hit_rate, 2)

    def reset(self):
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.total_requests = 0

    def __str__(self) -> str:
        return (
            f"  Всего запросов : {self.total_requests}\n"
            f"  Попаданий (Hit): {self.hits}\n"
            f"  Промахов (Miss): {self.misses}\n"
            f"  Вытеснений     : {self.evictions}\n"
            f"  Hit Rate       : {self.hit_rate}%\n"
            f"  Miss Rate      : {self.miss_rate}%"
        )


class BaseCache(ABC):
    def __init__(self, capacity: int, name: str = "Cache"):
        if capacity <= 0:
            raise ValueError("Ёмкость кэша должна быть > 0")
        self.capacity = capacity
        self.name = name
        self.stats = CacheStats()

    @abstractmethod
    def get(self, key: Any) -> Optional[Any]:
        pass

    @abstractmethod
    def put(self, key: Any, value: Any) -> None:
        pass

    @abstractmethod
    def remove(self, key: Any) -> bool:
        pass

    @abstractmethod
    def clear(self) -> None:
        pass

    @abstractmethod
    def __len__(self) -> int:
        pass

    @abstractmethod
    def __contains__(self, key: Any) -> bool:
        pass

    def get_stats(self) -> CacheStats:
        return self.stats

    def print_stats(self) -> None:
        print(f"\n{'='*40}")
        print(f" Статистика: {self.name}")
        print(f"{'='*40}")
        print(self.stats)
        print(f"{'='*40}\n")