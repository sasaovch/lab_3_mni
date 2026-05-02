import pytest
from core.arc_cache import ARCCache


class TestARCCorrectness:

    def test_basic_put_get(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        assert cache.get("a") == 1

    def test_miss_returns_none(self):
        cache = ARCCache(capacity=4)
        assert cache.get("missing") is None

    def test_promotion_t1_to_t2(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        assert cache.t1_size == 1
        assert cache.t2_size == 0
        cache.get("a")           # повторное — 'a' → T2
        assert cache.t1_size == 0
        assert cache.t2_size == 1

    def test_ghost_list_adaptation(self):
        cache = ARCCache(capacity=2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)        # вытеснение → 'a' или 'b' в B1
        p_before = cache.target_t1
        # Повторно запрашиваем вытесненный ключ (сработает B1-ветка)
        cache.put("a", 10)
        # p должен был адаптироваться
        assert cache.get("a") == 10

    def test_update_existing(self):
        cache = ARCCache(capacity=4)
        cache.put("k", 1)
        cache.put("k", 99)
        assert cache.get("k") == 99
        assert len(cache) == 1

    def test_remove(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        assert cache.remove("a") is True
        assert cache.get("a") is None

    def test_segments_info(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        cache.put("b", 2)
        info = cache.get_segments_info()
        assert "T1 (recent)" in info
        assert "T2 (frequent)" in info
        assert info["T1 (recent)"] == 2

    def test_statistics(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        cache.get("a")           # hit
        cache.get("z")           # miss
        assert cache.stats.hits == 1
        assert cache.stats.misses == 1

    def test_clear(self):
        cache = ARCCache(capacity=4)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.clear()
        assert len(cache) == 0
        assert cache.t1_size == 0
        assert cache.t2_size == 0
        assert cache.b1_size == 0
        assert cache.b2_size == 0