from typing import Any, Optional, Dict
from core.base_cache import BaseCache


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: Any = None, value: Any = None):
        self.key = key
        self.value = value
        self.prev: Optional["_Node"] = None
        self.next: Optional["_Node"] = None

    def __repr__(self) -> str:
        return f"Node(key={self.key}, value={self.value})"


class LRUCache(BaseCache):
    def __init__(self, capacity: int):
        super().__init__(capacity, name="LRU Cache")
        # Хэш-таблица: ключ → узел списка
        self._map: Dict[Any, _Node] = {}
        # Sentinel-узлы (голова и хвост не хранят данных)
        self._head = _Node()   # ← самые свежие
        self._tail = _Node()   # ← кандидаты на вытеснение
        self._head.next = self._tail
        self._tail.prev = self._head

    def get(self, key: Any) -> Optional[Any]:
        self.stats.total_requests += 1

        if key not in self._map:
            self.stats.misses += 1
            return None

        node = self._map[key]
        self._move_to_head(node)      # обновляем "давность" использования
        self.stats.hits += 1
        return node.value

    def put(self, key: Any, value: Any) -> None:
        if key in self._map:
            node = self._map[key]
            node.value = value
            self._move_to_head(node)
            return

        if len(self._map) >= self.capacity:
            self._evict_tail()

        new_node = _Node(key, value)
        self._map[key] = new_node
        self._insert_at_head(new_node)

    def remove(self, key: Any) -> bool:
        if key not in self._map:
            return False
        node = self._map.pop(key)
        self._unlink(node)
        return True

    def clear(self) -> None:
        self._map.clear()
        self._head.next = self._tail
        self._tail.prev = self._head
        self.stats.reset()

    def peek(self, key: Any) -> Optional[Any]:
        node = self._map.get(key)
        return node.value if node else None

    def keys_from_newest(self) -> list:
        result = []
        node = self._head.next
        while node is not self._tail:
            result.append(node.key)
            node = node.next
        return result

    def __len__(self) -> int:
        return len(self._map)

    def __contains__(self, key: Any) -> bool:
        return key in self._map

    def __repr__(self) -> str:
        keys = self.keys_from_newest()
        return f"LRUCache(capacity={self.capacity}, size={len(self)}, order={keys})"

    def _insert_at_head(self, node: _Node) -> None:
        node.next = self._head.next
        node.prev = self._head
        self._head.next.prev = node
        self._head.next = node

    def _unlink(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _move_to_head(self, node: _Node) -> None:
        self._unlink(node)
        self._insert_at_head(node)

    def _evict_tail(self) -> None:
        lru_node = self._tail.prev
        if lru_node is self._head:
            return                           # кэш пуст
        self._unlink(lru_node)
        del self._map[lru_node.key]
        self.stats.evictions += 1