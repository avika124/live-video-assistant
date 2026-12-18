"""A long-term memory of a video stream that never grows past a fixed size.

Frames are offered in the order they arrive, each with a vector that describes its content
(see :mod:`lva.models.embed`). The memory keeps at most ``capacity`` of them. When it is
full, one of two rules decides what is forgotten:

* ``distinct``  find the two neighbouring frames that look most alike and forget one of
  them. Long stretches where nothing changes shrink to a frame or two, and moments that
  look different from what surrounds them survive.
* ``even``      keep every n-th frame and double n whenever the memory fills up, so the
  frames kept are evenly spread over the whole stream. This needs no vectors; it is the
  comparison that shows whether looking at content is worth it.

A forgotten frame is not lost without trace: the neighbour that stays records the stretch
of stream it now stands for.

At question time :meth:`FrameMemory.select` hands back a few of the kept frames, either
the ones whose vectors are closest to the question's vector, or an even spread.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

KEEP_RULES = ("distinct", "even")
SELECT_RULES = ("question", "even")


@dataclass
class Moment:
    """One remembered frame and the stretch of the stream it stands for."""

    item: Any  # the frame, in whatever form the model takes it
    t: float  # when the frame was on screen
    start: float  # the stretch it stands for runs from here ...
    end: float  # ... to here
    count: int = 1  # how many offered frames it stands for


class FrameMemory:
    def __init__(self, capacity: int, keep: str = "distinct") -> None:
        if capacity < 2:
            raise ValueError("a memory needs room for at least 2 frames")
        if keep not in KEEP_RULES:
            raise ValueError(f"unknown rule {keep!r}; use one of {', '.join(KEEP_RULES)}")
        self.capacity = capacity
        self.keep = keep
        self.offered = 0  # frames offered so far
        self._moments: list[Moment] = []
        self._vectors: np.ndarray | None = None  # row i describes moment i
        self._stride = 1  # rule "even": one of every ``_stride`` offered frames is kept

    def __len__(self) -> int:
        return len(self._moments)

    @property
    def moments(self) -> list[Moment]:
        """What is remembered, oldest first."""
        return list(self._moments)

    @property
    def vector_bytes(self) -> int:
        return 0 if self._vectors is None else int(self._vectors.nbytes)

    # -- writing --------------------------------------------------------------------

    def add(self, item: Any, t: float, vector: np.ndarray) -> None:
        """Offer the next frame of the stream. Frames must come in time order."""
        if self._moments and t <= self._moments[-1].end:
            raise ValueError("frames must be offered in time order")
        index = self.offered
        self.offered += 1
        if self.keep == "even" and index % self._stride:
            # Not one of the frames this rule keeps: the newest kept frame stands for it.
            self._moments[-1].end = t
            self._moments[-1].count += 1
            return
        vector = np.asarray(vector, dtype=np.float32).reshape(-1)
        if self._vectors is None:
            self._vectors = np.zeros((self.capacity + 1, vector.shape[0]), dtype=np.float32)
        if vector.shape[0] != self._vectors.shape[1]:
            raise ValueError("every frame's vector must have the same length")
        self._vectors[len(self._moments)] = vector
        self._moments.append(Moment(item=item, t=t, start=t, end=t))
        if len(self._moments) > self.capacity:
            if self.keep == "even":
                self._thin()
            else:
                self._forget_most_alike()

    def _thin(self) -> None:
        """Rule ``even``: keep every other frame, and from now on half as many new ones."""
        assert self._vectors is not None
        count = len(self._moments)
        kept = self._moments[::2]
        for stays, goes in zip(kept, self._moments[1::2], strict=False):
            stays.end = goes.end
            stays.count += goes.count
        self._vectors[: len(kept)] = self._vectors[:count:2].copy()
        self._moments = kept
        self._stride *= 2

    def _forget_most_alike(self) -> None:
        """Rule ``distinct``: of the two most alike neighbours, forget the more redundant."""
        assert self._vectors is not None
        count = len(self._moments)
        vectors = self._vectors[:count]
        alike = np.einsum("ij,ij->i", vectors[:-1], vectors[1:])  # alike[i]: moment i and i + 1
        first = int(np.argmax(alike))
        second = first + 1
        # Each of the pair has one more neighbour. The one that also resembles that other
        # neighbour more adds less, so it goes. The first and the newest frame have no
        # other neighbour and always stay.
        before = float(alike[first - 1]) if first > 0 else -np.inf
        after = float(alike[second]) if second < count - 1 else -np.inf
        goes, stays = (first, second) if before > after else (second, first)
        kept, dropped = self._moments[stays], self._moments[goes]
        kept.start = min(kept.start, dropped.start)
        kept.end = max(kept.end, dropped.end)
        kept.count += dropped.count
        del self._moments[goes]
        vectors[goes : count - 1] = vectors[goes + 1 : count].copy()

    # -- reading --------------------------------------------------------------------

    def select(
        self, k: int, *, how: str = "question", query: np.ndarray | None = None
    ) -> list[Moment]:
        """Up to ``k`` remembered moments, oldest first.

        ``question`` takes the moments whose vectors are closest to ``query``; ``even``
        takes moments evenly spread over what is remembered, the newest included.
        """
        if how not in SELECT_RULES:
            raise ValueError(f"unknown rule {how!r}; use one of {', '.join(SELECT_RULES)}")
        count = len(self._moments)
        if k <= 0 or count == 0:
            return []
        if k >= count:
            return list(self._moments)
        if how == "even":
            if k == 1:
                return [self._moments[-1]]
            # The spacing is wider than one moment, so no position is picked twice.
            picks = sorted({round(i * (count - 1) / (k - 1)) for i in range(k)})
        else:
            if query is None:
                raise ValueError("selecting by question needs the question's vector")
            assert self._vectors is not None
            scores = self._vectors[:count] @ np.asarray(query, dtype=np.float32).reshape(-1)
            # Stable sort: among equally close moments the older one wins, every time.
            picks = sorted(int(i) for i in np.argsort(-scores, kind="stable")[:k])
        return [self._moments[i] for i in picks]
