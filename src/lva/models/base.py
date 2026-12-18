"""What every vision-language model adapter looks like to the rest of the project."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from lva.video import Frame


@dataclass
class Generation:
    """One model answer and what it cost."""

    text: str
    seconds: float  # everything the model did for this answer: preprocessing and generation
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    visual_tokens: int | None = None
    gpu_peak_bytes: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EncodedFrame:
    """A frame after a model's vision encoder: what the model needs in place of the picture.

    Only the model that made it can read ``features``. Encoding a frame once, when it
    arrives, means a question about it later costs no vision work.
    """

    t: float
    features: Any
    nbytes: int  # memory the features take


class Model(Protocol):
    """Answers a text prompt about a sequence of timestamped frames (possibly none).

    A model may also offer ``encode(frame) -> EncodedFrame``; its ``generate`` then
    accepts encoded frames in place of frames.
    """

    def generate(
        self, frames: Sequence[Frame], prompt: str, max_new_tokens: int = 16
    ) -> Generation: ...

    def describe(self) -> dict[str, Any]:
        """Settings that identify this model in a results file. Never contains secrets."""
        ...
