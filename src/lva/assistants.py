"""Assistants: things that watch a stream and answer questions about it.

The runner drives every assistant the same way:

1. ``start(recording)`` at the beginning of a stream;
2. ``observe(frame)`` for frames as they arrive, if the assistant sets ``observe_fps``;
3. ``ask(prompt, now, focus=...)`` whenever a question comes in. ``prompt`` is the full
   text for the model; ``focus`` is the bare question, without answer options or
   instructions, for assistants that search their memory with it.

An answer must depend only on what the stream has shown up to ``now``. Questions are
independent: answering one must not change the answer to a later one.

Stage 1 has the baselines. They bracket what a memory method has to beat:

* ``reread``  keeps the whole stream and, for each question, samples frames evenly from
  everything seen so far. Good coverage of the past, but it re-encodes its frames for
  every question and has to keep the whole video.
* ``recent``  samples the same way from only the last few seconds. Cheap and sharp on
  "what is happening now", blind to anything earlier.
* ``ring``    the live version of ``recent``: it is fed frames as they arrive and keeps
  the newest few in a fixed-size buffer. Memory use never grows.
* ``blind``   answers without any frame. A control for how much of a score comes from the
  wording of the questions alone.

Stage 2 adds the assistant the project is about:

* ``memory``  is fed frames as they arrive, like ``ring``. The newest few stay in a
  buffer. Each frame that leaves the buffer goes to a long-term memory of fixed size
  (:mod:`lva.memory`). A question gets the buffer plus the remembered frames that match
  it best, within the same frames-per-question budget as the baselines.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from PIL import Image

from lva.memory import KEEP_RULES, SELECT_RULES, FrameMemory
from lva.models.base import Generation, Model
from lva.models.embed import Embedder
from lva.video import Frame, Recording, uniform_times


@dataclass
class Answer:
    text: str
    frame_times: list[float]  # the moments of the stream the answer was based on
    generation: Generation
    extra: dict[str, Any] = field(default_factory=dict)  # assistant-specific facts to record


class Assistant(ABC):
    kind: str = "assistant"
    observe_fps: float | None = None  # set to be fed frames as the stream plays

    def start(self, recording: Recording) -> None:
        """A new stream begins. Forget everything about the previous one."""
        self.recording = recording

    def observe(self, frame: Frame) -> None:  # noqa: B027 - optional hook
        """A frame arrives. Called in time order, only when ``observe_fps`` is set."""

    @abstractmethod
    def ask(self, prompt: str, now: float, *, focus: str | None = None) -> Answer:
        """Answer a question asked at stream time ``now``."""

    @abstractmethod
    def describe(self) -> dict[str, Any]:
        """Settings that identify this assistant in a results file."""


class SamplingAssistant(Assistant):
    """Samples ``n_frames`` evenly from the stream so far, or from its last ``window_s`` seconds."""

    def __init__(
        self,
        model: Model,
        *,
        n_frames: int,
        window_s: float | None = None,
        mode: str = "endpoints",
        max_new_tokens: int = 16,
    ) -> None:
        if n_frames < 0:
            raise ValueError("n_frames cannot be negative")
        if window_s is not None and window_s <= 0:
            raise ValueError("window_s must be positive")
        self.model = model
        self.n_frames = n_frames
        self.window_s = window_s
        self.mode = mode
        self.max_new_tokens = max_new_tokens
        self.kind = "blind" if n_frames == 0 else ("reread" if window_s is None else "recent")

    def ask(self, prompt: str, now: float, *, focus: str | None = None) -> Answer:
        start = 0.0 if self.window_s is None else max(0.0, now - self.window_s)
        times = uniform_times(start, now, self.n_frames, self.mode)
        frames = self.recording.frames_at(times) if times else []
        generation = self.model.generate(frames, prompt, self.max_new_tokens)
        return Answer(generation.text, [frame.t for frame in frames], generation)

    def describe(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "n_frames": self.n_frames,
            "window_s": self.window_s,
            "sampling": self.mode,
            "max_new_tokens": self.max_new_tokens,
        }


class RingAssistant(Assistant):
    """Keeps the newest ``n_frames`` frames of a stream sampled at ``observe_fps``."""

    kind = "ring"

    def __init__(
        self, model: Model, *, n_frames: int, observe_fps: float = 1.0, max_new_tokens: int = 16
    ) -> None:
        if n_frames <= 0:
            raise ValueError("n_frames must be positive")
        if observe_fps <= 0:
            raise ValueError("observe_fps must be positive")
        self.model = model
        self.n_frames = n_frames
        self.observe_fps = observe_fps
        self.max_new_tokens = max_new_tokens
        self._buffer: deque[Frame] = deque(maxlen=n_frames)

    def start(self, recording: Recording) -> None:
        super().start(recording)
        self._buffer = deque(maxlen=self.n_frames)

    def observe(self, frame: Frame) -> None:
        self._buffer.append(frame)

    def ask(self, prompt: str, now: float, *, focus: str | None = None) -> Answer:
        frames = list(self._buffer)
        generation = self.model.generate(frames, prompt, self.max_new_tokens)
        return Answer(generation.text, [frame.t for frame in frames], generation)

    def describe(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "n_frames": self.n_frames,
            "observe_fps": self.observe_fps,
            "max_new_tokens": self.max_new_tokens,
        }


class MemoryAssistant(Assistant):
    """A buffer of the newest frames, plus a fixed-size memory of everything older.

    For a question it uses at most ``n_frames`` frames: the ``recent_frames`` newest ones,
    and the rest from memory, chosen by ``select`` (see :class:`lva.memory.FrameMemory`).
    With ``encode_once`` each frame is run through the model's vision encoder as it
    arrives and only the result is kept, so nothing is encoded again at question time.

    Pictures are kept at no more than ``keep_side`` pixels on the longer side (None keeps
    them as they arrive). A model looks at frames far smaller than a camera delivers, and
    a few hundred full-size frames would take gigabytes.
    """

    kind = "memory"

    def __init__(
        self,
        model: Model,
        embedder: Embedder,
        *,
        n_frames: int,
        recent_frames: int | None = None,
        capacity: int = 256,
        observe_fps: float = 1.0,
        keep: str = "distinct",
        select: str = "question",
        encode_once: bool = False,
        keep_side: int | None = 768,
        max_new_tokens: int = 16,
    ) -> None:
        if n_frames <= 0:
            raise ValueError("n_frames must be positive")
        if recent_frames is None:
            recent_frames = max(1, n_frames // 2)
        if not 0 <= recent_frames <= n_frames:
            raise ValueError("recent_frames must be between 0 and n_frames")
        if observe_fps <= 0:
            raise ValueError("observe_fps must be positive")
        if keep_side is not None and keep_side <= 0:
            raise ValueError("keep_side must be positive, or None to keep frames as they are")
        if keep not in KEEP_RULES or select not in SELECT_RULES:
            raise ValueError(
                f"keep must be one of {', '.join(KEEP_RULES)} and "
                f"select one of {', '.join(SELECT_RULES)}"
            )
        if encode_once and not (
            callable(getattr(model, "encode", None)) and getattr(model, "can_encode", True)
        ):
            raise ValueError("this model cannot encode frames ahead of the question")
        self.model = model
        self.embedder = embedder
        self.n_frames = n_frames
        self.recent_frames = recent_frames
        self.capacity = capacity
        self.observe_fps = observe_fps
        self.keep = keep
        self.select = select
        self.encode_once = encode_once
        self.keep_side = keep_side
        self.max_new_tokens = max_new_tokens
        self._recent: deque[tuple[Any, np.ndarray]] = deque()
        self._memory = FrameMemory(capacity, keep)

    def start(self, recording: Recording) -> None:
        super().start(recording)
        self._recent = deque()
        self._memory = FrameMemory(self.capacity, self.keep)

    def observe(self, frame: Frame) -> None:
        if self.keep_side and max(frame.image.size) > self.keep_side:
            smaller = frame.image.copy()
            smaller.thumbnail((self.keep_side, self.keep_side), Image.Resampling.BICUBIC)
            frame = Frame(t=frame.t, image=smaller)
        vector = self.embedder.embed_images([frame.image])[0]
        item = self.model.encode(frame) if self.encode_once else frame  # type: ignore[attr-defined]
        self._recent.append((item, vector))
        while len(self._recent) > self.recent_frames:
            old, old_vector = self._recent.popleft()
            self._memory.add(old, old.t, old_vector)

    def ask(self, prompt: str, now: float, *, focus: str | None = None) -> Answer:
        # Read before the model starts its own measurement for this answer: the peak since
        # the previous answer began, which covers that answer and all the watching since.
        gpu_peak_before = _gpu_peak_mb()
        recent = [item for item, _ in self._recent]
        wanted = self.n_frames - len(recent)
        query = None
        if wanted > 0 and len(self._memory) > wanted and self.select == "question":
            # Search with the bare question when the benchmark gives one.
            query = self.embedder.embed_text(focus or prompt)
        chosen = self._memory.select(wanted, how=self.select, query=query)
        frames = [moment.item for moment in chosen] + recent  # memory is older than the buffer
        generation = self.model.generate(frames, prompt, self.max_new_tokens)
        return Answer(
            generation.text,
            [frame.t for frame in frames],
            generation,
            extra={
                "from_memory": len(chosen),
                "from_buffer": len(recent),
                "remembered": len(self._memory),
                "offered": self._memory.offered,
                "held_mb": round(self.held_bytes() / 2**20, 3),
                "gpu_peak_before_mb": gpu_peak_before,
            },
        )

    def held_bytes(self) -> int:
        """Bytes of frames and vectors this assistant is holding on to right now."""
        items = [item for item, _ in self._recent] + [m.item for m in self._memory.moments]
        vectors = sum(int(vector.nbytes) for _, vector in self._recent)
        return sum(item_bytes(item) for item in items) + vectors + self._memory.vector_bytes

    def describe(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "n_frames": self.n_frames,
            "recent_frames": self.recent_frames,
            "capacity": self.capacity,
            "observe_fps": self.observe_fps,
            "keep": self.keep,
            "select": self.select,
            "encode_once": self.encode_once,
            "keep_side": self.keep_side,
            "max_new_tokens": self.max_new_tokens,
            "embedder": self.embedder.describe(),
        }


def _gpu_peak_mb() -> float | None:
    """Peak GPU memory in MB since it was last reset; None without PyTorch or a GPU."""
    torch = sys.modules.get("torch")  # never imported here: stage 1 runs without it
    if torch is None or not torch.cuda.is_available():
        return None
    return round(torch.cuda.max_memory_allocated() / 2**20, 1)


def item_bytes(item: Any) -> int:
    """Memory taken by one stored frame: its pixels, or its encoded form."""
    size = getattr(item, "nbytes", None)
    if size is not None:
        return int(size)
    image = item.image
    return int(image.width * image.height * len(image.getbands()))


ASSISTANTS = ("reread", "recent", "ring", "memory", "blind")


def build_assistant(
    kind: str,
    model: Model,
    *,
    n_frames: int = 16,
    window_s: float | None = None,
    observe_fps: float = 1.0,
    max_new_tokens: int = 16,
    embedder: Embedder | None = None,
    recent_frames: int | None = None,
    capacity: int = 256,
    keep: str = "distinct",
    select: str = "question",
    encode_once: bool = False,
    keep_side: int | None = 768,
) -> Assistant:
    """Make an assistant by name. The options after ``embedder`` are for ``memory`` only."""
    if kind == "reread":
        return SamplingAssistant(model, n_frames=n_frames, max_new_tokens=max_new_tokens)
    if kind == "recent":
        if window_s is None:
            raise ValueError("the 'recent' assistant needs a window in seconds")
        return SamplingAssistant(
            model, n_frames=n_frames, window_s=window_s, max_new_tokens=max_new_tokens
        )
    if kind == "ring":
        return RingAssistant(
            model, n_frames=n_frames, observe_fps=observe_fps, max_new_tokens=max_new_tokens
        )
    if kind == "memory":
        if embedder is None:
            raise ValueError("the 'memory' assistant needs an embedder")
        return MemoryAssistant(
            model,
            embedder,
            n_frames=n_frames,
            recent_frames=recent_frames,
            capacity=capacity,
            observe_fps=observe_fps,
            keep=keep,
            select=select,
            encode_once=encode_once,
            keep_side=keep_side,
            max_new_tokens=max_new_tokens,
        )
    if kind == "blind":
        return SamplingAssistant(model, n_frames=0, max_new_tokens=max_new_tokens)
    raise ValueError(f"unknown assistant {kind!r}; use one of {', '.join(ASSISTANTS)}")
