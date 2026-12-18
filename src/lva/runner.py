"""Plays video streams to an assistant and records what it answers and what it costs.

For every video the runner starts the stream, feeds frames to assistants that want them,
and at each question's moment moves the clock there and asks. The assistant reaches the
video only through a :class:`~lva.video.Recording`, which refuses anything later than the
clock, so no answer can use the future.

Results go to a JSON-lines file: one header line with every setting, then one line per
question, written as it is answered. A run that stops can be started again with the same
command and continues where it left off.

A question that fails (the model runs out of memory, a video cannot be read) is recorded
with its error and counts as wrong; the run goes on. Starting the same command again asks
the failed questions once more, so a results file never keeps a failure that was fixed.

How the timings are defined:

* ``ask_wall_s``      wall-clock time of the assistant's ``ask`` call.
* ``decode_s``        the part of it spent reading frames out of the video file. A live
  system gets frames from a camera, so this is a cost of the simulation.
* ``answer_delay_s``  ``ask_wall_s - decode_s``: what a user would wait after asking.
* ``observe_s``       time the assistant spent on frames arriving since the last question
  (zero for assistants that only work when asked).
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import defaultdict
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lva import __version__
from lva.assistants import Answer, Assistant
from lva.bench import ovo
from lva.bench.ovo import Query
from lva.metrics import percentile
from lva.video import EPS, Frame, FutureFrameError, Recording, VideoReader

Record = dict[str, Any]


class ResultsMismatch(RuntimeError):
    """The results file was written with different settings than this run."""


class RunAborted(RuntimeError):
    """Every question so far has failed, on more than one video: the set-up is wrong."""


@dataclass
class RunSummary:
    asked: int  # questions answered in this call
    skipped: int  # questions already in the results file
    errors: int
    path: Path


def fingerprint(settings: dict[str, Any]) -> str:
    """A short hash of every setting that can change a run's results."""
    canonical = json.dumps(settings, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def read_results(path: str | Path) -> tuple[dict[str, Any] | None, list[Record]]:
    """The header and the result records of a results file.

    A last line cut short by an interrupted run is ignored.
    """
    header: dict[str, Any] | None = None
    records: list[Record] = []
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    for number, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            if number == len(lines) - 1:
                break
            raise ValueError(f"{path}: line {number + 1} is not valid JSON") from None
        if entry.get("type") == "header":
            header = entry
        elif entry.get("type") == "result":
            records.append(entry)
    return header, records


def _flatten(value: Any, prefix: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(value, dict):
        for key in value:
            yield from _flatten(value[key], f"{prefix}{key}.")
    else:
        yield prefix.rstrip("."), value


def settings_differences(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Human-readable list of the settings that differ between a results file and a run."""
    before = dict(_flatten(old))
    now = dict(_flatten(json.loads(json.dumps(new))))  # compare what a file would hold
    return [
        f"{key}: {before.get(key)!r} in the file, {now.get(key)!r} now"
        for key in sorted(set(before) | set(now))
        if before.get(key) != now.get(key)
    ]


def _resume(
    out_path: Path, settings: dict[str, Any], expected: str
) -> tuple[dict[str, Any] | None, list[Record]]:
    """Read an existing results file and get it ready to be continued.

    Returns its header and the answers worth keeping. A half-written last line and the
    records of failed questions are removed from the file; those questions are asked again.
    """
    if not out_path.exists() or not out_path.stat().st_size:
        return None, []
    header, records = read_results(out_path)
    if header is None:
        raise ResultsMismatch(f"{out_path} is not a results file. Use another --out file.")
    if header.get("fingerprint") != expected:
        changed = settings_differences(header.get("settings", {}), settings)
        detail = "; ".join(changed[:4]) + ("; ..." if len(changed) > 4 else "")
        raise ResultsMismatch(
            f"{out_path} was written with different settings ({detail}). "
            "Use another --out file, or delete it to start again."
        )
    kept = [record for record in records if not record.get("error")]
    if len(kept) != len(records) or not out_path.read_bytes().endswith(b"\n"):
        temporary = out_path.with_name(out_path.name + ".tmp")
        with open(temporary, "w", encoding="utf-8") as handle:
            for line in (header, *kept):
                handle.write(json.dumps(line) + "\n")
        temporary.replace(out_path)
    return header, kept


def _free_gpu_memory() -> None:
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass


def _round(value: float | None, digits: int = 4) -> float | None:
    return None if value is None else round(value, digits)


def _brief(failure: BaseException) -> str:
    return f"{type(failure).__name__}: {str(failure)[:300]}"


def run(
    queries: Sequence[Query],
    assistant: Assistant,
    video_root: str | Path,
    out_path: str | Path,
    *,
    settings: dict[str, Any],
    environment: dict[str, Any] | None = None,
    rounding: str = "ceil",
    max_side: int | None = None,
    log: Callable[[str], None] = print,
    log_every: int = 20,
) -> RunSummary:
    """Ask every query and append the outcomes to ``out_path``.

    ``settings`` is stored in the header and hashed: a results file can only be continued
    by a run with identical settings.
    """
    video_root, out_path = Path(video_root), Path(out_path)
    settings = {"lva_version": __version__, **settings, "assistant": assistant.describe()}
    model = getattr(assistant, "model", None)
    if model is not None:
        settings.setdefault("model", model.describe())
    header, kept = _resume(out_path, settings, fingerprint(settings))
    done = {record["qid"] for record in kept}
    todo = [query for query in queries if query.qid not in done]

    missing = sorted({q.video for q in todo if not (video_root / q.video).is_file()})
    if missing:
        raise FileNotFoundError(
            f"{len(missing)} of the videos needed are not under {video_root} "
            f"(first: {missing[0]}). Download them first."
        )

    by_video: dict[str, list[Query]] = defaultdict(list)
    for query in todo:
        by_video[query.video].append(query)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    progress = _Progress(len(todo), log, log_every)
    with open(out_path, "a", encoding="utf-8") as out:
        if header is None:
            first_line = {
                "type": "header",
                "fingerprint": fingerprint(settings),
                "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "n_queries": len(queries),
                "settings": settings,
                "environment": environment or {},
            }
            out.write(json.dumps(first_line) + "\n")
            out.flush()
        if todo:
            warm_up = getattr(model, "warm_up", None)
            if callable(warm_up):
                warm_up()
        for video in sorted(by_video):
            path = video_root / video
            for record in _play(path, by_video[video], assistant, rounding, max_side):
                out.write(json.dumps(record) + "\n")
                out.flush()
                progress.add(record)
    return RunSummary(
        asked=progress.asked, skipped=len(done), errors=progress.errors, path=out_path
    )


def _play(
    path: Path,
    queries: Sequence[Query],
    assistant: Assistant,
    rounding: str,
    max_side: int | None,
) -> Iterator[Record]:
    """Play one video to the assistant and yield a record for each of its questions."""
    try:
        reader = VideoReader(path, max_side=max_side)
    except Exception as failure:
        # A file that cannot be read fails its own questions, not the whole run.
        problem = f"cannot open the video ({_brief(failure)})"
        for query in sorted(queries, key=lambda q: (q.ask_time, q.qid)):
            visible = ovo.visible_until(query.ask_time, None, rounding)
            yield _record(query, visible, None, problem, 0.0, 0.0, 0.0, 0)
        return
    with reader:
        duration = reader.duration
        recording = Recording(reader)
        assistant.start(recording)
        feed = _Feed(path, assistant, recording, max_side) if assistant.observe_fps else None
        try:
            ordered = sorted(
                queries,
                key=lambda q: (ovo.visible_until(q.ask_time, duration, rounding), q.qid),
            )
            for query in ordered:
                visible = ovo.visible_until(query.ask_time, duration, rounding)
                answer: Answer | None = None
                error: str | None = None
                observe_s, observed = 0.0, 0
                decode_before = recording.decode_seconds
                began: float | None = None
                try:
                    if feed:
                        observe_s, observed = feed.until(visible)
                    recording.advance(visible)
                    began = time.perf_counter()
                    answer = assistant.ask(query.prompt, visible, focus=query.focus or None)
                except FutureFrameError:
                    raise  # a bug in the assistant, never a result
                except Exception as failure:
                    error = _brief(failure)
                    _free_gpu_memory()
                wall = time.perf_counter() - began if began is not None else 0.0
                decode_s = recording.decode_seconds - decode_before
                yield _record(query, visible, answer, error, wall, decode_s, observe_s, observed)
        finally:
            if feed:
                feed.close()


class _Feed:
    """Pushes a stream's frames to an assistant, up to a given moment, and times the work.

    The clock of the recording moves with each frame, so while a frame is being observed
    "now" is that frame's time. If reading the stream or observing a frame fails, the
    assistant has missed part of the stream: every later question on it fails too.
    """

    def __init__(
        self, path: Path, assistant: Assistant, recording: Recording, max_side: int | None
    ) -> None:
        assert assistant.observe_fps
        self._path = path
        self._assistant = assistant
        self._recording = recording
        self._max_side = max_side
        self._reader: VideoReader | None = None
        self._frames: Iterator[Frame] | None = None
        self._held: Frame | None = None
        self._broken: str | None = None

    def until(self, limit: float) -> tuple[float, int]:
        """Deliver every frame at or before ``limit``; return (seconds spent, frames delivered)."""
        if self._broken:
            raise RuntimeError(f"the stream broke earlier ({self._broken})")
        try:
            return self._deliver(limit)
        except Exception as failure:
            self._broken = _brief(failure)
            raise

    def _deliver(self, limit: float) -> tuple[float, int]:
        if self._frames is None:
            assert self._assistant.observe_fps
            self._reader = VideoReader(self._path, max_side=self._max_side)
            self._frames = self._reader.stream(self._assistant.observe_fps)
        spent, count = 0.0, 0
        while True:
            frame = self._held if self._held is not None else next(self._frames, None)
            self._held = None
            if frame is None:
                return spent, count
            if frame.t > limit + EPS:
                self._held = frame
                return spent, count
            self._recording.advance(frame.t)
            began = time.perf_counter()
            self._assistant.observe(frame)
            spent += time.perf_counter() - began
            count += 1

    def close(self) -> None:
        close = getattr(self._frames, "close", None)
        if callable(close):
            close()
        if self._reader is not None:
            self._reader.close()


class _Progress:
    """Running totals of a run, the progress lines, and the rule for giving up early."""

    def __init__(self, total: int, log: Callable[[str], None], log_every: int) -> None:
        self.total = total
        self.asked = 0
        self.errors = 0
        self._log = log
        self._log_every = log_every
        self._right = {"official": 0, "strict": 0}
        self._delays: list[float] = []
        self._failed_videos: set[str] = set()
        self._started = time.perf_counter()

    def add(self, record: Record) -> None:
        self.asked += 1
        self._right["official"] += record["official"]
        self._right["strict"] += record["strict"]
        if record["error"]:
            self.errors += 1
            self._failed_videos.add(record["video"])
            # Nothing has worked, on more than one video: the set-up is wrong, not a file.
            if self.errors == self.asked >= 5 and len(self._failed_videos) >= 2:
                raise RunAborted(
                    f"the first {self.errors} questions all failed; last error: "
                    f"{record['error']}. Fix the cause and run the same command again: "
                    "failed questions are asked again."
                )
        else:
            self._delays.append(record["answer_delay_s"])
        if self.asked % self._log_every == 0 or self.asked == self.total:
            elapsed = time.perf_counter() - self._started
            left = (self.total - self.asked) * elapsed / self.asked
            middle = f"{percentile(self._delays, 50):.2f}s" if self._delays else "n/a"
            self._log(
                f"[{self.asked:>5}/{self.total}] "
                f"official {100 * self._right['official'] / self.asked:5.1f}%  "
                f"strict {100 * self._right['strict'] / self.asked:5.1f}%  "
                f"median delay {middle}  errors {self.errors}  "
                f"about {left / 60:.0f} min left"
            )


def _record(
    query: Query,
    visible: float,
    answer: Answer | None,
    error: str | None,
    wall: float,
    decode_s: float,
    observe_s: float,
    observed: int,
) -> Record:
    response = answer.text if answer else None
    generation = answer.generation if answer else None
    peak = generation.gpu_peak_bytes if generation else None
    return {
        "type": "result",
        "qid": query.qid,
        "item_id": query.item_id,
        "task": query.task,
        "video": query.video,
        "ask_time": query.ask_time,
        "visible_until": visible,
        "response": response,
        "gold": query.gold,
        "official": ovo.score_official(query.task, query.gold, response),
        "strict": ovo.score_strict(query.task, query.gold, response, query.options),
        "n_frames": len(answer.frame_times) if answer else 0,
        "frame_times": [round(t, 3) for t in answer.frame_times] if answer else [],
        "ask_wall_s": _round(wall),
        "decode_s": _round(decode_s),
        "answer_delay_s": _round(wall - decode_s),
        "model_s": _round(generation.seconds) if generation else None,
        "prompt_tokens": generation.prompt_tokens if generation else None,
        "completion_tokens": generation.completion_tokens if generation else None,
        "visual_tokens": generation.visual_tokens if generation else None,
        "gpu_peak_mb": round(peak / 2**20, 1) if peak is not None else None,
        "observe_s": _round(observe_s),
        "observed_frames": observed,
        "extra": answer.extra if answer else {},
        "error": error,
    }
