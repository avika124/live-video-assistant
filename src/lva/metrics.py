"""Small statistics helpers. Pure Python, no dependencies."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Mapping, Sequence
from typing import TypeVar

T = TypeVar("T")


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a proportion (95% by default). Treats trials as independent."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return (max(0.0, centre - half), min(1.0, centre + half))


def percentile(values: Sequence[float], q: float) -> float:
    """The q-th percentile (0-100) with linear interpolation between ranks."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = (len(ordered) - 1) * q / 100
    low, high = math.floor(rank), math.ceil(rank)
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def cluster_bootstrap(
    clusters: Mapping[str, Sequence[T]],
    statistic: Callable[[list[T]], float | None],
    *,
    resamples: int = 2000,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float] | None:
    """Percentile bootstrap interval for ``statistic``, resampling whole clusters.

    Questions about the same video are not independent, so videos are drawn with
    replacement and everything belonging to a drawn video comes along. Resamples where the
    statistic is undefined (it returns None) are skipped; when fewer than a tenth of them
    are left there is no interval, because it would mostly show which resamples survived.
    """
    keys = sorted(clusters)
    if not keys:
        return None
    rng = random.Random(seed)
    estimates: list[float] = []
    for _ in range(resamples):
        sample: list[T] = []
        for _ in keys:
            sample.extend(clusters[keys[rng.randrange(len(keys))]])
        value = statistic(sample)
        if value is not None:
            estimates.append(value)
    if not estimates or len(estimates) < resamples / 10:
        return None
    tail = (1 - level) / 2 * 100
    return (percentile(estimates, tail), percentile(estimates, 100 - tail))


def mcnemar_exact(only_first: int, only_second: int) -> float:
    """Two-sided exact McNemar p-value for paired right/wrong outcomes.

    ``only_first`` counts questions the first method got right and the second got wrong;
    ``only_second`` the reverse. Under no difference each such question is a fair coin.
    """
    n = only_first + only_second
    if n == 0:
        return 1.0
    k = min(only_first, only_second)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)
