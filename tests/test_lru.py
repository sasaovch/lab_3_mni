import pytest
from core.lru_cache import LRUCache


class TestLRUCorrectness:

    def test_basic_put_get(self):
        cache = LRUCache(capacity=3)
        cache.put("x", 100)
        assert cache.get("x") == 100

    def test_miss_returns_none(self):
        cache = LRUCache(capacity=3)
        assert cache.get("missing") is None

    def test_eviction_lru_order(self):
        cache = LRUCache(capacity=3)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)
        cache.get("a")           # 'a' становится самым свежим
        cache.put("d", 4)        # вытесняет 'b'
        assert cache.get("b") is None
        assert cache.get("a") == 1
        assert cache.get("c") == 3
        assert cache.get("d") == 4

    def test_update_existing_key(self):
        cache = LRUCache(capacity=2)
        cache.put("k", 1)
        cache.put("k", 99)
        assert cache.get("k") == 99
        assert len(cache) == 1

    def test_capacity_one(self):
        cache = LRUCache(capacity=1)
        cache.put("a", 1)
        cache.put("b", 2)        # вытесняет 'a'
        assert cache.get("a") is None
        assert cache.get("b") == 2

    def test_remove(self):
        cache = LRUCache(capacity=3)
        cache.put("a", 1)
        assert cache.remove("a") is True
        assert cache.get("a") is None
        assert cache.remove("a") is False

    def test_contains(self):
        cache = LRUCache(capacity=3)
        cache.put("a", 1)
        assert "a" in cache
        assert "b" not in cache

    def test_hit_rate_statistics(self):
        cache = LRUCache(capacity=5)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.get("a")           # hit
        cache.get("a")           # hit
        cache.get("z")           # miss
        assert cache.stats.hits == 2
        assert cache.stats.misses == 1
        assert cache.stats.hit_rate == pytest.approx(66.67, abs=0.1)

    def test_clear(self):
        cache = LRUCache(capacity=3)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.clear()
        assert len(cache) == 0
        assert cache.get("a") is None

    def test_invalid_capacity(self):
        with pytest.raises(ValueError):
            LRUCache(capacity=0)
        with pytest.raises(ValueError):
            LRUCache(capacity=-5)