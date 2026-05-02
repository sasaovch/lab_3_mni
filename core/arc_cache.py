from typing import Any, Optional, Dict
from collections import OrderedDict
from core.base_cache import BaseCache


class ARCCache(BaseCache):
    def __init__(self, capacity: int):
        super().__init__(capacity, name="ARC Cache")

        # ── Реальные данные ──────────────────────────────────────
        # T1: недавно добавленные (виденные 1 раз)
        self._t1: OrderedDict[Any, Any] = OrderedDict()
        # T2: часто используемые (виденные 2+ раза)
        self._t2: OrderedDict[Any, Any] = OrderedDict()

        # ── Призрачные списки (только ключи, без значений) ───────
        # B1: ключи недавно вытесненных из T1
        self._b1: OrderedDict[Any, None] = OrderedDict()
        # B2: ключи недавно вытесненных из T2
        self._b2: OrderedDict[Any, None] = OrderedDict()

        # p: целевой размер T1 (адаптивный параметр)
        self._p: int = 0

    def get(self, key: Any) -> Optional[Any]:
        self.stats.total_requests += 1

        if key in self._t1:
            value = self._t1.pop(key)
            self._t2[key] = value            # повышаем в T2
            self.stats.hits += 1
            return value

        if key in self._t2:
            self._t2.move_to_end(key)        # самый свежий в T2
            self.stats.hits += 1
            return self._t2[key]

        # ── MISS ──
        self.stats.misses += 1
        return None

    def put(self, key: Any, value: Any) -> None:
        if key in self._t1:
            self._t1[key] = value
            return

        if key in self._t2:
            self._t2[key] = value
            self._t2.move_to_end(key)
            return

        if key in self._b1:
            delta = max(1, len(self._b2) // max(len(self._b1), 1))
            self._p = min(self._p + delta, self.capacity)
            self._replace(key)
            self._b1.pop(key)
            self._t2[key] = value            # сразу в T2
            return

        # ── Ключ найден в B2 (призрак T2) ──
        if key in self._b2:
            # Адаптация: B2 больше B1 → ценнее частые данные
            delta = max(1, len(self._b1) // max(len(self._b2), 1))
            self._p = max(self._p - delta, 0)
            self._replace(key)
            self._b2.pop(key)
            self._t2[key] = value            # сразу в T2
            return

        total_size = len(self._t1) + len(self._b1)

        if total_size >= self.capacity:
            if len(self._t1) < self.capacity:
                if self._b1:
                    self._b1.popitem(last=False)
                self._replace(key)
            else:
                evicted_key, _ = self._t1.popitem(last=False)
                self.stats.evictions += 1
        else:
            total_all = (len(self._t1) + len(self._t2) +
                         len(self._b1) + len(self._b2))
            if total_all >= self.capacity:
                if total_all >= 2 * self.capacity and self._b2:
                    self._b2.popitem(last=False)
                self._replace(key)

        self._t1[key] = value                # новый ключ → T1

    def remove(self, key: Any) -> bool:
        if key in self._t1:
            self._t1.pop(key)
            return True
        if key in self._t2:
            self._t2.pop(key)
            return True
        return False

    def clear(self) -> None:
        self._t1.clear()
        self._t2.clear()
        self._b1.clear()
        self._b2.clear()
        self._p = 0
        self.stats.reset()

    @property
    def t1_size(self) -> int:
        return len(self._t1)

    @property
    def t2_size(self) -> int:
        return len(self._t2)

    @property
    def b1_size(self) -> int:
        return len(self._b1)

    @property
    def b2_size(self) -> int:
        return len(self._b2)

    @property
    def target_t1(self) -> int:
        return self._p

    def get_segments_info(self) -> dict:
        return {
            "T1 (recent)":    self.t1_size,
            "T2 (frequent)":  self.t2_size,
            "B1 (ghost T1)":  self.b1_size,
            "B2 (ghost T2)":  self.b2_size,
            "p (target T1)":  self._p,
            "total_data":     len(self),
        }

    def __len__(self) -> int:
        return len(self._t1) + len(self._t2)

    def __contains__(self, key: Any) -> bool:
        return key in self._t1 or key in self._t2

    def __repr__(self) -> str:
        return (
            f"ARCCache(capacity={self.capacity}, "
            f"T1={self.t1_size}, T2={self.t2_size}, "
            f"B1={self.b1_size}, B2={self.b2_size}, p={self._p})"
        )

    def _replace(self, incoming_key: Any) -> None:
        in_b2 = incoming_key in self._b2

        if self._t1 and (len(self._t1) > self._p or in_b2):
            evicted_key, _ = self._t1.popitem(last=False)
            self._b1[evicted_key] = None
        elif self._t2:
            evicted_key, _ = self._t2.popitem(last=False)
            self._b2[evicted_key] = None
        elif self._t1:
            evicted_key, _ = self._t1.popitem(last=False)
            self._b1[evicted_key] = None

        self.stats.evictions += 1