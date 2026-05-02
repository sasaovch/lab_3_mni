import random
import numpy as np
from typing import List


class WorkloadGenerator:

    def __init__(self, num_keys: int = 1000, seed: int = 42):
        self.num_keys = num_keys
        self.seed = seed
        random.seed(seed)
        np.random.seed(seed)

    def zipf(self, num_requests: int, alpha: float = 1.1) -> List[int]:
        raw = np.random.zipf(alpha, num_requests)
        return [int(x % self.num_keys) for x in raw]

    def sequential(self, num_requests: int) -> List[int]:
        cycle = list(range(self.num_keys))
        result = []
        while len(result) < num_requests:
            result.extend(cycle)
        return result[:num_requests]

    def uniform_random(self, num_requests: int) -> List[int]:
        return [random.randint(0, self.num_keys - 1)
                for _ in range(num_requests)]

    def mixed(
        self,
        num_requests: int,
        zipf_ratio: float = 0.6,
        seq_ratio: float = 0.2,
        rand_ratio: float = 0.2,
    ) -> List[int]:
        assert abs(zipf_ratio + seq_ratio + rand_ratio - 1.0) < 1e-6, \
            "Сумма долей должна равняться 1.0"

        n_zipf = int(num_requests * zipf_ratio)
        n_seq  = int(num_requests * seq_ratio)
        n_rand = num_requests - n_zipf - n_seq

        combined = (
            self.zipf(n_zipf) +
            self.sequential(n_seq) +
            self.uniform_random(n_rand)
        )
        random.shuffle(combined)
        return combined