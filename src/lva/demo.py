"""Ask questions about any video file, and see which frames each answer was based on.

The benchmark runner asks fixed questions and scores them. This module is for trying an
assistant on a video of your own: the stream is played once, each question is asked at
its moment, and the frames an answer used can be saved as one picture (a contact sheet).
The same rule holds as in the runner: an answer never sees past its question's moment.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from lva.assistants import Assistant
from lva.runner import _Feed
from lva.video import Recording, VideoReader


@dataclass
class Asked:
    """One question, its answer, and what the answer cost."""

    at: float  # the moment of the stream the question was asked at, in seconds
    question: str
    answer: str
    frame_times: list[float]
    answer_delay_s: float  # without the time spent reading frames from the file
    observe_s: float  # time spent on frames arriving since the previous question
    observed_frames: int
    extra: dict[str, Any] = field(default_factory=dict)


def parse_time(text: str) -> float:
    """Seconds from "95", "95.5", "1:35" or "0:01:35"."""
    parts = text.strip().split(":")
    if not 1 <= len(parts) <= 3 or not all(parts):
        raise ValueError(f"cannot read {text!r} as a time; use seconds or minutes:seconds")
    try:
        seconds = float(parts[-1])
        minutes = int(parts[-2]) if len(parts) > 1 else 0
        hours = int(parts[-3]) if len(parts) > 2 else 0
    except ValueError:
        raise ValueError(
            f"cannot read {text!r} as a time; use seconds or minutes:seconds"
        ) from None
    if seconds < 0 or minutes < 0 or hours < 0:
        raise ValueError("a time cannot be negative")
    return hours * 3600 + minutes * 60 + seconds


def clock(seconds: float) -> str:
    """ "01:35" for 95 seconds."""
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


def ask_video(
    path: str | Path,
    questions: Sequence[tuple[float, str]],
    assistant: Assistant,
    *,
    max_side: int | None = None,
) -> list[Asked]:
    """Play the video once and ask each ``(time, question)`` at its moment, in time order.

    A time past the end of the video is moved to the end.
    """
    path = Path(path)
    asked: list[Asked] = []
    with VideoReader(path, max_side=max_side) as reader:
        duration = reader.duration
        recording = Recording(reader)
        assistant.start(recording)
        feed = _Feed(path, assistant, recording, max_side) if assistant.observe_fps else None
        try:
            for at, question in sorted(questions, key=lambda pair: pair[0]):
                if at < 0:
                    raise ValueError("a question cannot be asked before the stream starts")
                moment = min(at, duration) if duration is not None else at
                observe_s, observed = feed.until(moment) if feed else (0.0, 0)
                recording.advance(moment)
                decode_before = recording.decode_seconds
                began = time.perf_counter()
                answer = assistant.ask(question, moment, focus=question)
                wall = time.perf_counter() - began
                asked.append(
                    Asked(
                        at=moment,
                        question=question,
                        answer=answer.text,
                        frame_times=list(answer.frame_times),
                        answer_delay_s=wall - (recording.decode_seconds - decode_before),
                        observe_s=observe_s,
                        observed_frames=observed,
                        extra=dict(answer.extra),
                    )
                )
        finally:
            if feed:
                feed.close()
    return asked


def contact_sheet(
    path: str | Path,
    times: Sequence[float],
    *,
    newest: int | None = None,
    columns: int = 4,
    cell_width: int = 320,
) -> Image.Image:
    """One picture showing the frames at ``times``, each labelled with its time.

    With ``newest`` given, the last that many frames are labelled as the newest ones and
    the others as taken from memory.
    """
    if not times:
        raise ValueError("no frames to show")
    with VideoReader(path, max_side=cell_width) as reader:
        frames = reader.frames_at(list(times))
    label_height = 22
    cell_height = max(frame.image.height for frame in frames) + label_height
    columns = max(1, min(columns, len(frames)))
    rows = -(-len(frames) // columns)
    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), "white")
    draw = ImageDraw.Draw(sheet)
    for index, frame in enumerate(frames):
        left, top = (index % columns) * cell_width, (index // columns) * cell_height
        sheet.paste(frame.image, (left, top + label_height))
        if newest is None:
            label, colour = clock(frame.t), "#333333"
        elif index >= len(frames) - newest:
            label, colour = f"{clock(frame.t)}  newest", "#1f3a5f"
        else:
            label, colour = f"{clock(frame.t)}  from memory", "#7a4b00"
        draw.rectangle([left, top, left + cell_width - 1, top + label_height - 1], fill=colour)
        draw.text((left + 6, top + 5), label, fill="white")
    return sheet
