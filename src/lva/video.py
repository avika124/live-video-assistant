"""Frame-accurate, causal access to a video file.

Time is measured in seconds from the first frame of the stream, so the first frame is
always at ``t = 0`` whatever start offset the container stores.

Two classes matter to the rest of the project:

* :class:`VideoReader` decodes frames by time ("the frame on screen at second 12.4").
* :class:`Recording` wraps a reader with a clock. It hands out frames up to the current
  time and refuses anything later, so an assistant cannot look at the future even by
  mistake. The runner owns the clock.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import av
from PIL import Image

# Two times closer than this are treated as the same instant. Frame timestamps are exact
# rationals in the file; this only absorbs float rounding of requested times.
EPS = 1e-6


@dataclass(frozen=True)
class Frame:
    """One decoded frame: its time in seconds from the start of the stream, and the picture."""

    t: float
    image: Image.Image


class FutureFrameError(RuntimeError):
    """Something asked for a frame the stream has not reached yet."""


class VideoReader:
    """Random and sequential access to the frames of one video file.

    ``max_side`` downsizes every returned picture so its longer side is at most that many
    pixels (aspect ratio kept). ``seek_gap`` is how far ahead, in seconds, a request may be
    before the reader seeks instead of decoding every frame in between.
    """

    def __init__(
        self, path: str | Path, *, max_side: int | None = None, seek_gap: float = 1.0
    ) -> None:
        self.path = Path(path)
        self._max_side = max_side
        self._seek_gap = seek_gap
        self._container = av.open(str(self.path))
        if not self._container.streams.video:
            self._container.close()
            raise ValueError(f"{self.path} has no video stream")
        self._stream = self._container.streams.video[0]
        self._stream.codec_context.thread_type = "AUTO"
        self._time_base = self._stream.time_base
        rate = self._stream.average_rate
        self._frame_step = float(1 / rate) if rate else None

        self._frames: Iterator[Any] | None = None
        self._prev: tuple[float, Any] | None = None  # last frame at or before the cursor
        self._next: tuple[float, Any] | None = None  # one frame of lookahead
        self._eof = False
        self._at_start = False  # the current decode run began at the first frame
        self._last_time: float | None = None

        # Time zero is the first frame, so learn its timestamp before anything else.
        self._origin_pts = 0
        self._restart()
        assert self._frames is not None
        first = next(self._frames, None)
        if first is None:
            self._container.close()
            raise ValueError(f"{self.path} has no decodable video frame")
        self._origin_pts = first.pts if first.pts is not None else 0
        self._next = (0.0, first)
        self._last_time = 0.0

    # -- housekeeping ---------------------------------------------------------------

    def close(self) -> None:
        self._frames = None
        self._prev = self._next = None
        self._container.close()

    def __enter__(self) -> VideoReader:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @property
    def duration(self) -> float | None:
        """Length of the stream in seconds, from the file's metadata; None when unknown."""
        if self._stream.duration is not None:
            return float(self._stream.duration * self._time_base)
        if self._container.duration is not None:
            return self._container.duration / av.time_base
        return None

    @property
    def info(self) -> dict[str, Any]:
        """Basic facts about the file, for logs."""
        ctx = self._stream.codec_context
        return {
            "duration_s": self.duration,
            "fps": float(self._stream.average_rate) if self._stream.average_rate else None,
            "width": ctx.width,
            "height": ctx.height,
            "codec": ctx.name,
        }

    # -- decoding -------------------------------------------------------------------

    def _restart(self) -> None:
        """Start decoding again from the very first frame."""
        self._container.seek(0, backward=True, any_frame=False)
        self._begin_run(at_start=True)

    def _seek(self, t: float) -> None:
        """Start decoding from the keyframe at or before time ``t``."""
        if t <= 0:
            self._restart()
            return
        offset = self._origin_pts + int(t / self._time_base)
        self._container.seek(offset, stream=self._stream, backward=True, any_frame=False)
        self._begin_run(at_start=False)

    def _begin_run(self, *, at_start: bool) -> None:
        self._frames = self._container.decode(self._stream)
        self._prev = self._next = None
        self._eof = False
        self._at_start = at_start
        self._last_time = None

    def _time_of(self, frame: Any) -> float:
        if frame.pts is not None:
            t = float((frame.pts - self._origin_pts) * self._time_base)
        elif self._last_time is not None and self._frame_step is not None:
            # A frame without a timestamp: assume it follows the previous one.
            t = self._last_time + self._frame_step
        else:
            raise ValueError(f"{self.path}: a frame has no timestamp; re-mux the file first")
        self._last_time = t
        return t

    def _advance_to(self, t: float) -> None:
        """Consume frames until the lookahead frame is later than ``t``."""
        assert self._frames is not None
        while True:
            if self._next is None:
                if self._eof:
                    return
                frame = next(self._frames, None)
                if frame is None:
                    self._eof = True
                    return
                self._next = (self._time_of(frame), frame)
            if self._next[0] <= t + EPS:
                self._prev, self._next = self._next, None
            else:
                return

    def _locate(self, t: float) -> tuple[float, Any] | None:
        """The (time, raw frame) pair for the last frame at or before ``t``."""
        if t < -EPS:
            return None
        if self._frames is None or (self._prev is not None and t < self._prev[0] - EPS):
            self._seek(t)
        else:
            position = self._next[0] if self._next else (self._prev[0] if self._prev else 0.0)
            if t - position > self._seek_gap:
                self._seek(t)
        self._advance_to(t)
        # A seek can land after the target in files with sparse or odd keyframes. Step
        # back further each time until the run starts at or before the target.
        back = 1.0
        while self._prev is None and not self._at_start:
            self._seek(t - back)
            self._advance_to(t)
            back *= 2
        return self._prev

    def _to_frame(self, located: tuple[float, Any]) -> Frame:
        t, raw = located
        image = raw.to_image()
        rotation = int(getattr(raw, "rotation", 0) or 0) % 360
        if rotation:
            # Phones store portrait video sideways plus a rotation flag; apply the flag so
            # the picture is upright, as a player shows it.
            image = image.rotate(rotation, expand=True)
        if self._max_side and max(image.size) > self._max_side:
            image.thumbnail((self._max_side, self._max_side), Image.Resampling.BICUBIC)
        return Frame(t=t, image=image)

    def frame_at_or_before(self, t: float) -> Frame | None:
        """The last frame whose time is at or before ``t``; None if ``t`` is negative."""
        located = self._locate(t)
        return self._to_frame(located) if located else None

    def frames_at(self, times: Sequence[float]) -> list[Frame]:
        """The distinct frames on screen at the given times, in time order.

        Each time maps to the last frame at or before it, never a later one. Several times
        that fall on the same frame give that frame once.
        """
        frames: list[Frame] = []
        seen: set[float] = set()
        for t in sorted(times):
            located = self._locate(t)
            if located is None or located[0] in seen:
                continue
            seen.add(located[0])
            frames.append(self._to_frame(located))
        return frames

    def stream(self, fps: float, *, end: float | None = None) -> Iterator[Frame]:
        """The frames a camera sampling ``fps`` times a second would deliver, in order.

        Tick ``k`` is at ``k / fps`` seconds and gives the frame on screen at that moment.
        A frame is delivered once even when several ticks fall on it. The stream stops at
        ``end`` seconds, or at the end of the file.

        Do not mix this with :meth:`frames_at` on the same reader; open a second reader.
        """
        if fps <= 0:
            raise ValueError("fps must be positive")
        saved_gap, self._seek_gap = self._seek_gap, float("inf")
        try:
            self._restart()
            last_t: float | None = None
            tick = 0
            while True:
                t = tick / fps
                if end is not None and t > end + EPS:
                    return
                located = self._locate(t)
                if located is not None and located[0] != last_t:
                    last_t = located[0]
                    yield self._to_frame(located)
                if self._eof and self._next is None:
                    return
                tick += 1
        finally:
            self._seek_gap = saved_gap


class Recording:
    """Everything a live system has seen so far: the stream from its start up to ``now``.

    An assistant reads frames through this object. Asking for a moment later than ``now``
    raises :class:`FutureFrameError`. Only the runner moves the clock.
    """

    def __init__(self, reader: VideoReader) -> None:
        self._reader = reader
        self._now = 0.0
        self.decode_seconds = 0.0  # time spent reading frames from the file

    @property
    def now(self) -> float:
        return self._now

    def advance(self, now: float) -> None:
        """Move the clock forward. Called by the runner, never by an assistant."""
        if now < self._now - EPS:
            raise ValueError("the clock cannot go backwards")
        self._now = now

    def frames_at(self, times: Sequence[float]) -> list[Frame]:
        """Distinct frames on screen at the given times; every time must be at or before now."""
        late = [t for t in times if t > self._now + EPS]
        if late:
            raise FutureFrameError(
                f"asked for t={max(late):.3f}s but the stream is only at {self._now:.3f}s"
            )
        started = time.perf_counter()
        frames = self._reader.frames_at(times)
        self.decode_seconds += time.perf_counter() - started
        return frames


def uniform_times(start: float, end: float, n: int, mode: str = "endpoints") -> list[float]:
    """``n`` evenly spaced times in ``[start, end]``.

    ``endpoints`` includes both ends (the last time is ``end``, the current moment), which
    is how the benchmark's own baselines sample. ``midpoints`` takes the middle of each of
    ``n`` equal segments.
    """
    if n <= 0:
        return []
    if end < start:
        raise ValueError("end is before start")
    span = end - start
    if mode == "endpoints":
        if n == 1:
            return [end]
        return [start + span * i / (n - 1) for i in range(n)]
    if mode == "midpoints":
        return [start + span * (i + 0.5) / n for i in range(n)]
    raise ValueError(f"unknown sampling mode {mode!r}")
