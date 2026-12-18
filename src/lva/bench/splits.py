"""Fixed splits of a benchmark, by video.

A video belongs to a split according to the SHA-256 hash of its path, so the split is the
same on every machine and needs no stored list:

* ``mini``  about 4% of videos. Only for checking that a run works end to end.
* ``dev``   about 20% of videos, and it contains ``mini``. Settings are chosen here.
* ``test``  the other 80%. Reported numbers come from here.
* ``all``   everything, for comparison with numbers published on the whole benchmark.

Splitting by video, not by question, keeps every question about a video on the same side.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Sequence
from typing import TypeVar

from lva.bench.ovo import Query

SPLITS = ("mini", "dev", "test", "all")
_DEV_MODULUS = 5
_MINI_MODULUS = 25  # a multiple of the dev modulus, so mini is inside dev

Q = TypeVar("Q", bound=Query)


def bucket(video: str, modulus: int) -> int:
    return int(hashlib.sha256(video.encode("utf-8")).hexdigest(), 16) % modulus


def in_split(video: str, split: str) -> bool:
    if split == "all":
        return True
    if split == "mini":
        return bucket(video, _MINI_MODULUS) == 0
    if split == "dev":
        return bucket(video, _DEV_MODULUS) == 0
    if split == "test":
        return bucket(video, _DEV_MODULUS) != 0
    raise ValueError(f"unknown split {split!r}; use one of {', '.join(SPLITS)}")


def select(queries: Iterable[Q], split: str, tasks: Sequence[str] | None = None) -> list[Q]:
    """The queries of a split, optionally limited to some tasks."""
    return [
        query
        for query in queries
        if in_split(query.video, split) and (not tasks or query.task in tasks)
    ]
